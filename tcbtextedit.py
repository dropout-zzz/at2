# TCB is short for TransCriBe, file extension is .TXT
# A simple format for drafting transcriptions.
# It's plain text containing some tags enclosed with brackets.
# Can be read by human or opened in normal text editors.
# For working, more handy way is to use `player.py` shipped in AT2.

from typing import override

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent, QTextCursor
from PySide6.QtWidgets import QPlainTextEdit, QWidget

class TcbTextEdit(QPlainTextEdit):
  def __init__(self, parent: QWidget | None = None):
    QPlainTextEdit.__init__(self, parent)

  @override
  def keyPressEvent(self, event: QKeyEvent):
    if event.modifiers() != Qt.KeyboardModifier.NoModifier:
      QPlainTextEdit.keyPressEvent(self, event)
      return

    match event.key():
      case Qt.Key.Key_BracketLeft:
        self.insertPlainText('[]')
        self.moveCursor(QTextCursor.MoveOperation.Left)
      case _:
        QPlainTextEdit.keyPressEvent(self, event)
