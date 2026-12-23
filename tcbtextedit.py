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
        cur = self.textCursor()
        cur.insertText('[]')
        cur.movePosition(QTextCursor.MoveOperation.Left)
        self.setTextCursor(cur)
      case _:
        QPlainTextEdit.keyPressEvent(self, event)
