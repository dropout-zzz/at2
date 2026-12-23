#!/usr/bin/env python
from PySide6.QtWidgets import QMainWindow, QApplication

from ui_player import Ui_MainWindow

class MainWindow(QMainWindow):
  def __init__(self):
    QMainWindow.__init__(self)
    self.__ui = Ui_MainWindow()
    self.__ui.setupUi(self)

def main():
  app = QApplication()
  app.setApplicationDisplayName('AT2 Transcription Tool')

  wind = MainWindow()
  wind.show()

  app.exec()

main()
