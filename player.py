#!/usr/bin/env python
import argparse
from typing import override
import traceback

from PySide6 import QtCore
from PySide6.QtGui import QTextCursor, QFont, QKeySequence, QCloseEvent, QIcon
from PySide6.QtWidgets import QMainWindow, QApplication, QMessageBox, QStyle, QLabel

from ui_player import Ui_MainWindow

class MainWindow(QMainWindow):
  def __init__(self, file_path: str):
    QMainWindow.__init__(self)
    self.__ui = Ui_MainWindow()
    self.__ui.setupUi(self)

    self.setWindowTitle(f'[*] {file_path}')

    self.__ui.actionSave.setIcon(self.style().standardPixmap(QStyle.StandardPixmap.SP_DialogSaveButton))
    self.__ui.actionSave.setShortcut(QKeySequence.StandardKey.Save)
    self.__ui.actionSave.triggered.connect(self.__do_save)

    self.__ui.actionQuit.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.ApplicationExit))
    self.__ui.actionQuit.setShortcut(QKeySequence.StandardKey.Quit)
    self.__ui.actionQuit.triggered.connect(self.__do_quit)

    fnt = QFont()
    fnt.setFamily('Noto Serif CJK JP')
    fnt.setPointSize(25)
    self.__ui.plainTextEdit.setFont(fnt)

    try:
      with open(file_path, 'r') as f:
        txt = f.read()
    except OSError as e:
      QMessageBox.warning(self, None, f'Open failed: {e.strerror}')
      raise

    self.__ui.plainTextEdit.setPlainText(txt)

    cur = self.__ui.plainTextEdit.textCursor()
    cur.movePosition(QTextCursor.MoveOperation.End)
    self.__ui.plainTextEdit.setTextCursor(cur)

    self.__file_path = file_path

    self.__ui.plainTextEdit.textChanged.connect(self.__on_text_changed)

    self.__lbl_unsaved = QLabel('UNSAVED')
    self.__lbl_unsaved.setVisible(False)
    self.__ui.statusbar.addWidget(self.__lbl_unsaved)

    self.__ui.statusbar.messageChanged.connect(self.__handle_status_bar_msg)

  @override
  def closeEvent(self, event: QCloseEvent):
    if not self.isWindowModified():
      print('quitting player window')
      QMainWindow.closeEvent(self, event)
      return

    print('attempted to quit with unsaved changes!')

    btn = QMessageBox.question(self, None, 'You will LOSE your UNSAVED MODIFICATION, do you want to quit?', defaultButton=QMessageBox.StandardButton.No)
    if btn == QMessageBox.StandardButton.Yes:
      print('quit with unsaved changes')
      event.accept()
    else:
      print('user canceled quit')
      self.__ui.statusbar.showMessage('Canceled quit', timeout=2000)
      event.ignore()

  @QtCore.Slot(str)
  def __handle_status_bar_msg(self, msg: str):
    if self.isWindowModified() or self.__lbl_unsaved.isVisible():
      self.__lbl_unsaved.setVisible(msg == '')

  @QtCore.Slot()
  def __do_quit(self):
    self.close()

  @QtCore.Slot()
  def __do_save(self):
    try:
      with open(self.__file_path, 'w') as f:
        f.write(self.__ui.plainTextEdit.toPlainText())
    except OSError as e:
      QMessageBox.warning(self, None, f'Save failed: {e.strerror}')
      traceback.print_exc()
    else:
      self.__ui.actionSave.setEnabled(False)
      self.setWindowModified(False)
      self.__lbl_unsaved.setVisible(False)
      self.__ui.statusbar.showMessage('Saved document', timeout=2000)
      print('saved text file')

  @QtCore.Slot()
  def __on_text_changed(self):
    self.__ui.actionSave.setEnabled(True)
    self.setWindowModified(True)
    self.__lbl_unsaved.setVisible(self.__ui.statusbar.currentMessage() == '')

def main():
  ap = argparse.ArgumentParser()
  ap.add_argument('TEXT_FILE')
  args = ap.parse_args()

  app = QApplication()
  app.setApplicationDisplayName('AT2 Transcription Tool')

  wind = MainWindow(args.TEXT_FILE)
  wind.show()

  app.exec()

main()
