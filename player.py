#!/usr/bin/env python
import argparse

from PySide6.QtGui import QTextCursor, QFont
from PySide6.QtWidgets import QMainWindow, QApplication, QMessageBox

from ui_player import Ui_MainWindow

class MainWindow(QMainWindow):
  def __init__(self, file_path: str):
    QMainWindow.__init__(self)
    self.__ui = Ui_MainWindow()
    self.__ui.setupUi(self)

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
