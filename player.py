#!/usr/bin/env python
#
# An efficient transcription editor for AT2.
# A video player with a text area, allowing you to
#  comfortably pause/resume/seek without leaving focus.
# It was made to improve productivity.

import argparse
from typing import override
import traceback
import functools
import re
import string

from PySide6 import QtCore
from PySide6.QtCore import QUrl, QTimer, Qt, QObject, QEvent
from PySide6.QtGui import QTextCursor, QKeySequence, QCloseEvent, QMouseEvent, QShortcut, QIcon
from PySide6.QtWidgets import QMainWindow, QApplication, QMessageBox, QStyle, QLabel
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput, QVideoFrame
from PySide6.QtMultimediaWidgets import QVideoWidget

from tcbtextedit import TcbTextEdit

from ui_player import Ui_MainWindow

class MovieWindow(QVideoWidget):
  def __init__(self, video_path: str):
    QVideoWidget.__init__(self)
    self.resize(640, 360)
    self.setWindowTitle('Video output')

    self.__ao = QAudioOutput(self)
    self.__mp = QMediaPlayer(self, audioOutput=self.__ao, videoOutput=self, source=QUrl.fromLocalFile(video_path))

    self.__last_frame: QVideoFrame | None = None
    self.__mp.videoSink().videoFrameChanged.connect(self.__on_frame)
    self.__mp.play()

    self.__quit_key = QShortcut(QKeySequence(Qt.Key.Key_Q), self)
    self.__quit_key.activated.connect(self.__do_quit)

  @override
  def closeEvent(self, event: QCloseEvent):
    self.__mp.stop()
    QVideoWidget.closeEvent(self, event)

  @override
  def mousePressEvent(self, event: QMouseEvent):
    if event.button() == Qt.MouseButton.RightButton:
      event.accept()
      self.at2_toggle_play()
      return
    QVideoWidget.mousePressEvent(self, event)

  @QtCore.Slot(QVideoFrame)
  def __on_frame(self, frame: QVideoFrame):
    if frame.isValid():
      if self.__last_frame is None:
        self.__mp.pause()
      self.__last_frame = frame
      return

    if self.__last_frame is not None:
      self.__mp.videoSink().setVideoFrame(self.__last_frame)

  @QtCore.Slot()
  def __do_quit(self):
    self.close()

  def at2_get_mp(self) -> QMediaPlayer:
    return self.__mp

  def at2_toggle_play(self):
    if self.__mp.isPlaying():
      self.__mp.pause()
    else:
      self.__mp.play()

def format_ts(ts: int) -> str:
  tmp, ms = divmod(ts, 1000)
  tmp, secs = divmod(tmp, 60)
  hrs, mins = divmod(tmp, 60)
  return f'{hrs:02}:{mins:02}:{secs:02}.{ms:03}'

class TextAreaControl(QObject):
  def __init__(self, parent: QObject, tcb: TcbTextEdit):
    QObject.__init__(self, parent)

    tcb.installEventFilter(self)
    self.__tcb = tcb

  @override
  def eventFilter(self, obj: QObject, event: QEvent) -> bool:
    if obj is self.__tcb:
      match event.type():
        case QEvent.Type.ShortcutOverride | QEvent.Type.KeyPress:
          match event:
            case QKeySequence.StandardKey.Cut:
              return True

      return False

    return QObject.eventFilter(self, obj, event)

_PATTERN_TS = re.compile(r'(\d{2}):(\d{2}):(\d{2}).(\d{3})')

def parse_ts(s: str) -> int:
  m = _PATTERN_TS.fullmatch(s)
  hrs, mins, secs, ms = map(int, m.groups())
  return ms + (secs + (mins + hrs * 60) * 60) * 1000

class MainWindow(QMainWindow):
  def __init__(self, file_path: str, mov: MovieWindow):
    QMainWindow.__init__(self)
    self.__ui = Ui_MainWindow()
    self.__ui.setupUi(self)

    self.setWindowTitle(f'[*] {file_path}')

    self.__ui.actionSave.setIcon(self.style().standardPixmap(QStyle.StandardPixmap.SP_DialogSaveButton))
    self.__ui.actionSave.setShortcut(QKeySequence.StandardKey.Save)
    self.__ui.actionSave.triggered.connect(self.__do_save)

    self.__ui.actionQuit.setShortcut(QKeySequence.StandardKey.Quit)
    self.__ui.actionQuit.triggered.connect(self.__do_quit)

    try:
      with open(file_path, 'r') as f:
        txt = f.read()
    except OSError as e:
      QMessageBox.warning(self, None, f'Open failed: {e.strerror}')
      raise

    self.__ui.plainTextEdit.setPlainText(txt)
    self.__ui.plainTextEdit.moveCursor(QTextCursor.MoveOperation.End)
    print('text file loaded')

    self.__file_path = file_path

    self.__ui.plainTextEdit.modificationChanged.connect(self.__on_modified)
    self.__ui.plainTextEdit.textChanged.connect(self.__on_text_changed)
    self.__ui.plainTextEdit.selectionChanged.connect(self.__on_selection_changed)
    self.__ui.plainTextEdit.cursorPositionChanged.connect(self.__on_cursor_moved)
    self.__update_cut_menu()

    self.__lbl_unsaved = QLabel('UNSAVED')
    self.__lbl_unsaved.setVisible(False)
    self.__ui.statusbar.addWidget(self.__lbl_unsaved)

    self.__ui.statusbar.messageChanged.connect(self.__handle_status_bar_msg)

    self.__mov = mov

    self.__update_play_pause_menu(False)
    self.__ui.actionPlayPause.triggered.connect(self.__do_play_pause)
    self.__mov.at2_get_mp().playingChanged.connect(self.__handle_play_state_change)
    self.__mov.at2_get_mp().durationChanged.connect(self.__handle_duration_change)
    self.__mov.at2_get_mp().positionChanged.connect(self.__handle_playback_progress)
    self.__mov.at2_get_mp().mediaStatusChanged.connect(self.__on_media_status)
    self.__ui.horizontalSlider.sliderPressed.connect(self.__on_start_drag)
    self.__ui.horizontalSlider.sliderReleased.connect(self.__on_stop_drag)
    self.__ui.horizontalSlider.sliderMoved.connect(self.__on_drag)
    self.__ui.horizontalSlider.valueChanged.connect(self.__on_tick)
    self.__drag_timer = QTimer(self, interval=500)
    self.__drag_timer.timeout.connect(self.__drag_timer_fired)
    self.__resume_after_drag = False

    self.__mov.at2_get_mp().errorOccurred.connect(self.__on_media_error)

    for a, b, n in ((self.__ui.actionBackward_1s, self.__ui.actionForward_1s, 1 * 1000),
                    (self.__ui.actionBackward_5s, self.__ui.actionForward_5s, 5 * 1000),
                    (self.__ui.actionBackward_1min, self.__ui.actionForward_1min, 60 * 1000)):
      a.setIcon(self.style().standardPixmap(QStyle.StandardPixmap.SP_MediaSeekBackward))
      a.triggered.connect(functools.partial(self.__seek_backward, n))
      b.setIcon(self.style().standardPixmap(QStyle.StandardPixmap.SP_MediaSeekForward))
      b.triggered.connect(functools.partial(self.__seek_forward, n))

    self.__ui.actionCut.setShortcut(QKeySequence.StandardKey.Cut)
    self.__ui.actionCut.triggered.connect(self.__do_cut)
    self.__ctrls = TextAreaControl(self, self.__ui.plainTextEdit)

    self.__ui.actionInsertTime.triggered.connect(self.__do_mark)
    self.__check_tok()

    self.__td_pattern = re.compile(r'\[td (\d{2}:\d{2}:\d{2}.\d{3})\]')
    self.__check_text_ts()
    self.__ui.actionSeekTextTime.triggered.connect(self.__do_seek_text_ts)

  @override
  def closeEvent(self, event: QCloseEvent):
    if not self.isWindowModified():
      print('quitting player window')
      self.__mov.close()
      QMainWindow.closeEvent(self, event)
      return

    print('attempted to quit with unsaved changes!')

    btn = QMessageBox.question(self, None, 'You will LOSE your UNSAVED MODIFICATION, do you want to quit?', defaultButton=QMessageBox.StandardButton.No)
    if btn == QMessageBox.StandardButton.Yes:
      print('quit with unsaved changes')
      self.__mov.close()
      event.accept()
    else:
      print('user canceled quit')
      self.__ui.statusbar.showMessage('Canceled quit', timeout=2000)
      event.ignore()

  def __update_cut_menu(self):
    if self.__ui.plainTextEdit.textCursor().hasSelection():
      self.__ui.actionCut.setEnabled(True)
      return

    if self.__ui.plainTextEdit.textCursor().atEnd() and self.__ui.plainTextEdit.textCursor().block().text() == '':
      self.__ui.actionCut.setEnabled(False)
      return

    self.__ui.actionCut.setEnabled(True)

  def __check_text_ts(self):
    l = self.__ui.plainTextEdit.textCursor().block().text()
    for pat in (self.__td_pattern,):
      if pat.fullmatch(l) is None:
        continue
      self.__ui.actionSeekTextTime.setEnabled(True)
      return
    self.__ui.actionSeekTextTime.setEnabled(False)

  @QtCore.Slot()
  def __do_seek_text_ts(self):
    l = self.__ui.plainTextEdit.textCursor().block().text()

    for pat in (self.__td_pattern,):
      if (m := pat.fullmatch(l)) is None:
        continue

      ts = parse_ts(m.group(1))
      if ts > self.__mov.at2_get_mp().duration():
        QMessageBox.warning(self, None, 'Invalid text timestamp')
        return
      if ts == self.__mov.at2_get_mp().position():
        print('already at jump target')
        return
      self.__mov.at2_get_mp().setPosition(ts)
      self.__ui.statusbar.showMessage('Seeked to text timestamp', timeout=2000)

  @QtCore.Slot()
  def __check_tok(self):
    cur = self.__ui.plainTextEdit.textCursor()
    if not cur.hasSelection():
      l = cur.block().text()
      if len(l) > 4 and l[0] == '[' and l[-1] == ']' and l.count('[') == 1 and l.count(']') == 1 and all(c in string.ascii_lowercase for c in l[1:3]):
        pos = cur.positionInBlock()
        if pos > 3 and pos < len(l):
          allowed = (' ', '[', ']')
          if l[pos - 1] in allowed and l[pos] in allowed:
            self.__ui.actionInsertTime.setEnabled(True)
            return

    self.__ui.actionInsertTime.setEnabled(False)

  @QtCore.Slot()
  def __on_text_changed(self):
    self.__update_cut_menu()
    self.__check_text_ts()
    self.__check_tok()

  @QtCore.Slot()
  def __on_cursor_moved(self):
    self.__update_cut_menu()
    self.__check_text_ts()
    self.__check_tok()

  @QtCore.Slot()
  def __on_selection_changed(self):
    self.__update_cut_menu()
    self.__check_tok()

  @QtCore.Slot()
  def __do_mark(self):
    self.__ui.plainTextEdit.insertPlainText(format_ts(self.__mov.at2_get_mp().position()))
    self.__ui.statusbar.showMessage('Inserted current playback timestamp as text', timeout=2000)

  @QtCore.Slot()
  def __do_cut(self):
    if self.__ui.plainTextEdit.textCursor().hasSelection():
      self.__ui.plainTextEdit.cut()
      self.__ui.statusbar.showMessage('Cut selection', timeout=2000)
    else:
      if self.__ui.plainTextEdit.textCursor().block().text() == '':
        self.__ui.plainTextEdit.textCursor().deleteChar()
        self.__ui.statusbar.showMessage('Removed empty line', timeout=2000)
      else:
        self.__ui.plainTextEdit.at2_cut_line()
        self.__ui.statusbar.showMessage('Cut text line', timeout=2000)

  @QtCore.Slot(str)
  def __handle_status_bar_msg(self, msg: str):
    if self.isWindowModified() or self.__lbl_unsaved.isVisible():
      self.__lbl_unsaved.setVisible(msg == '')

  @QtCore.Slot()
  def __do_quit(self):
    self.close()

  @QtCore.Slot()
  def __do_save(self):
    content = self.__ui.plainTextEdit.toPlainText()

    if len(content) > 0 and content[-1] != '\n':
      print('attempted to save without newline at EOF')
      btn = QMessageBox.question(self, None, 'Missing newline at end of file. Continue saving?', defaultButton=QMessageBox.StandardButton.No)
      if btn == QMessageBox.StandardButton.No:
        print('canceled saving')
        self.__ui.statusbar.showMessage('Canceled saving', timeout=2000)
        return
      print('contining to save without newline at EOF')

    try:
      with open(self.__file_path, 'w') as f:
        f.write(content)
    except OSError as e:
      QMessageBox.warning(self, None, f'Save failed: {e.strerror}')
      traceback.print_exc()
    else:
      self.__ui.plainTextEdit.document().setModified(False)
      self.__ui.statusbar.showMessage('Saved document', timeout=2000)
      print('saved text file')

  @QtCore.Slot(bool)
  def __on_modified(self, changed: bool):
    self.__ui.actionSave.setEnabled(changed)
    self.setWindowModified(changed)
    self.__lbl_unsaved.setVisible(changed and self.__ui.statusbar.currentMessage() == '')

  @QtCore.Slot()
  def __do_play_pause(self):
    self.__mov.at2_toggle_play()
    self.__ui.statusbar.showMessage('Resumed playback' if self.__mov.at2_get_mp().isPlaying() else 'Paused playback', timeout=2000)

  def __update_playback_indicator(self):
    x = self.__ui.horizontalSlider.sliderPosition() if self.__ui.horizontalSlider.isSliderDown() else self.__mov.at2_get_mp().position()
    d = self.__mov.at2_get_mp().duration()
    self.__ui.labelPlaybackIndicator.setText(f'{"▶️" if self.__mov.at2_get_mp().isPlaying() else "⏸️"} {format_ts(x)} / {format_ts(d)} ({x * 100 // d}%)')

  def __update_play_pause_menu(self, playing: bool):
    if playing:
      self.__ui.actionPlayPause.setText('&Pause')
      self.__ui.actionPlayPause.setIcon(self.style().standardPixmap(QStyle.StandardPixmap.SP_MediaPause))
    else:
      self.__ui.actionPlayPause.setText('&Play')
      self.__ui.actionPlayPause.setIcon(self.style().standardPixmap(QStyle.StandardPixmap.SP_MediaPlay))

  @QtCore.Slot(bool)
  def __handle_play_state_change(self, playing: bool):
    self.__update_playback_indicator()
    self.__update_play_pause_menu(playing)

  def __update_seek_menu(self):
    for m in (self.__ui.actionBackward_1s, self.__ui.actionBackward_5s, self.__ui.actionBackward_1min):
      m.setEnabled(self.__mov.at2_get_mp().position() > 0)
    for m in (self.__ui.actionForward_1s, self.__ui.actionForward_5s, self.__ui.actionForward_1min):
      m.setEnabled(self.__mov.at2_get_mp().position() < self.__mov.at2_get_mp().duration())

  def __chk_play_allowed(self):
    self.__ui.actionPlayPause.setEnabled(self.__mov.at2_get_mp().position() != self.__mov.at2_get_mp().duration())

  @QtCore.Slot(int)
  def __handle_duration_change(self, duration: int):
    self.__ui.horizontalSlider.setMaximum(duration)
    self.__update_playback_indicator()
    self.__update_seek_menu()
    self.__chk_play_allowed()

  @QtCore.Slot(QMediaPlayer.MediaStatus)
  def __on_media_status(self, status: QMediaPlayer.MediaStatus):
    match status:
      case QMediaPlayer.MediaStatus.LoadedMedia:
        print('video loaded')
        self.__ui.statusbar.showMessage('Ready', timeout=2000)
        self.__mov.at2_get_mp().mediaStatusChanged.disconnect(self.__on_media_status)

  @QtCore.Slot(int)
  def __handle_playback_progress(self, position: int):
    if not self.__ui.horizontalSlider.isSliderDown():
      self.__update_playback_indicator()
      self.__ui.horizontalSlider.setValue(position)

    self.__update_seek_menu()
    self.__chk_play_allowed()

  @QtCore.Slot()
  def __on_drag(self):
    self.__update_playback_indicator()

  @QtCore.Slot()
  def __on_start_drag(self):
    if self.__mov.at2_get_mp().isPlaying():
      self.__resume_after_drag = True
      self.__mov.at2_get_mp().pause()
    else:
      self.__resume_after_drag = False
    self.__drag_timer.start()

  def __seek_to_slider(self):
    self.__mov.at2_get_mp().setPosition(self.__ui.horizontalSlider.sliderPosition())

  @QtCore.Slot()
  def __drag_timer_fired(self):
    self.__seek_to_slider()

  @QtCore.Slot()
  def __on_stop_drag(self):
    self.__drag_timer.stop()
    self.__seek_to_slider()
    self.__ui.statusbar.showMessage(f'Seeked to {format_ts(self.__ui.horizontalSlider.sliderPosition())}', timeout=2000)
    if self.__resume_after_drag:
      self.__mov.at2_get_mp().play()

  @QtCore.Slot()
  def __on_tick(self):
    # XXX: connecting actionTriggered(int) is better than this hack
    new_pos = self.__ui.horizontalSlider.value()
    if new_pos != self.__mov.at2_get_mp().position():
      self.__seek_to_slider()
      self.__ui.statusbar.showMessage(f'Seeked to {format_ts(new_pos)}', timeout=2000)

  def __seek_backward(self, n: int):
    self.__mov.at2_get_mp().setPosition(max(0, self.__mov.at2_get_mp().position() - n))
    self.__ui.statusbar.showMessage(f'Seeked backward for {n // 1000}s', timeout=2000)

  def __seek_forward(self, n: int):
    self.__mov.at2_get_mp().setPosition(min(self.__mov.at2_get_mp().duration(), self.__mov.at2_get_mp().position() + n))
    self.__ui.statusbar.showMessage(f'Seeked forward for {n // 1000}s', timeout=2000)

  @QtCore.Slot(QMediaPlayer.Error, str)
  def __on_media_error(self, error: QMediaPlayer, errorString: str):
    QMessageBox.warning(self, None, f'Media error: {errorString}')

def main():
  ap = argparse.ArgumentParser()
  ap.add_argument('VIDEO_FILE')
  ap.add_argument('TEXT_FILE')
  args = ap.parse_args()

  app = QApplication()
  app.setApplicationDisplayName('AT2 Transcription Tool')
  app.setWindowIcon(QIcon(':/at2/icon.png'))

  mov = MovieWindow(args.VIDEO_FILE)
  mov.show()

  wind = MainWindow(args.TEXT_FILE, mov)
  wind.show()

  app.exec()

main()
