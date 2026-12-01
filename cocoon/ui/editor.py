from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QTextEdit

EM_DASH = "\u2014"


class Editor(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptRichText(True)

    def keyPressEvent(self, event):
        if event.text() == "-":
            cursor = self.textCursor()
            pos = cursor.positionInBlock()
            block_text = cursor.block().text()
            if pos >= 2 and block_text[pos - 2:pos] == "--":
                cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, 2)
                cursor.insertText(EM_DASH)
                self.setTextCursor(cursor)
                return
        super().keyPressEvent(event)

    def word_count(self):
        return len(self.toPlainText().split())

    def char_count(self):
        return len(self.toPlainText())
