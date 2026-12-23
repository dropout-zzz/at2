#!/usr/bin/env python
import argparse

from PySide6 import QtCore
from PySide6.QtGui import QTextCursor, QFont, QKeySequence
from PySide6.QtWidgets import QMainWindow, QApplication, QMessageBox, QStyle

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

  @QtCore.Slot()
  def __do_save(self):
    try:
      with open(self.__file_path, 'w') as f:
        f.write(self.__ui.plainTextEdit.toPlainText())
    except OSError as e:
      QMessageBox.warning(self, None, f'Save failed: {e.strerror}')
    else:
      self.__ui.actionSave.setEnabled(False)
      self.setWindowModified(False)

  @QtCore.Slot()
  def __on_text_changed(self):
    self.__ui.actionSave.setEnabled(True)
    self.setWindowModified(True)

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
