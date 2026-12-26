# TCB is short for TransCriBe, file extension is .TXT
# A simple format for drafting transcriptions.
# It's plain text containing some tags enclosed with brackets.
# Can be read by human or opened in normal text editors.
# For working, more handy way is to use `player.py` shipped in AT2.

from typing import override
import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent, QTextCursor, QSyntaxHighlighter, QTextDocument, QTextCharFormat, QColorConstants, QFont
from PySide6.QtWidgets import QPlainTextEdit, QWidget

TCB_TOKS = ('[sc]',  # "Scene change"
            '[nr]',  # "Narration start"
            '[ed]',  # "Ending theme"
            '[fm]',  # "Fix me"
            '[ti]',  # "Title call"
            '[ns]',  # "Narrator begin"
            '[ne]')  # "Narrator stop"

class TcbHighlighter(QSyntaxHighlighter):
  def __init__(self, document: QTextDocument):
    QSyntaxHighlighter.__init__(self, document)

    self.__tok_pattern = re.compile('|'.join(map(re.escape, TCB_TOKS)))

    # "To-Do"
    self.__td_pattern = re.compile(r'\[td \d{2}:\d{2}:\d{2}.\d{3}\]')

    self.__stylish_tok = QTextCharFormat()
    self.__stylish_tok.setFontItalic(True)
    self.__stylish_tok.setFontWeight(QFont.Weight.Bold)
    self.__stylish_tok.setFontFamily('Arial')
    self.__stylish_tok.setFontPointSize(15)

  @override
  def highlightBlock(self, text: str):
    for pat, color in ((self.__tok_pattern, QColorConstants.Svg.mediumpurple),
                       (self.__td_pattern, QColorConstants.Svg.orange)):
      if (m := pat.fullmatch(text)) is not None:
        self.__stylish_tok.setForeground(color)
        self.setFormat(0, len(m.group(0)), self.__stylish_tok)
        break

class TcbTextEdit(QPlainTextEdit):
  def __init__(self, parent: QWidget | None = None):
    QPlainTextEdit.__init__(self, parent)

    self.__syntax = TcbHighlighter(self.document())

  @override
  def keyPressEvent(self, event: QKeyEvent):
    if event.modifiers() == Qt.KeyboardModifier.NoModifier:
      match event.key():
        case Qt.Key.Key_BracketLeft:
          if self.textCursor().block().text() == '':
            self.insertPlainText('[]')
            self.moveCursor(QTextCursor.MoveOperation.PreviousCharacter)
            return

    QPlainTextEdit.keyPressEvent(self, event)

  def at2_cut_line(self):
    self.textCursor().beginEditBlock()
    self.moveCursor(QTextCursor.MoveOperation.StartOfBlock)
    self.moveCursor(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
    self.cut()
    self.textCursor().deleteChar()
    self.textCursor().endEditBlock()
