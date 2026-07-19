from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTextEdit, QFileDialog, QMessageBox
from PySide6.QtGui import QSyntaxHighlighter, QTextCharFormat, QColor, QFont
from PySide6.QtCore import Qt, QRegularExpression
import sys

class CppHighlighter(QSyntaxHighlighter):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.rules = []

        # Format styles
        keyword_format = QTextCharFormat()
        keyword_format.setForeground(QColor("#C586C0")) # Purple
        keyword_format.setFontWeight(QFont.Bold)

        type_format = QTextCharFormat()
        type_format.setForeground(QColor("#569CD6")) # Light Blue
        type_format.setFontWeight(QFont.Bold)

        macro_format = QTextCharFormat()
        macro_format.setForeground(QColor("#BD63C5")) # Pinkish

        comment_format = QTextCharFormat()
        comment_format.setForeground(QColor("#6A9955")) # Green
        comment_format.setFontItalic(True)

        hex_format = QTextCharFormat()
        hex_format.setForeground(QColor("#B5CEA8")) # Light Green / Yellowish

        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#B5CEA8"))

        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#CE9178")) # Orange

        # Rules definitions
        keywords = [
            "const", "extern", "void", "setup", "loop", "return", "if", "for", 
            "while", "switch", "case", "break", "continue"
        ]
        for word in keywords:
            pattern = QRegularExpression(rf"\\b{word}\\b")
            self.rules.append((pattern, keyword_format))

        types = ["unsigned", "char", "int", "float", "double", "long", "short"]
        for word in types:
            pattern = QRegularExpression(rf"\\b{word}\\b")
            self.rules.append((pattern, type_format))

        macros = ["PROGMEM", "SCREEN_WIDTH", "SCREEN_HEIGHT", "OLED_RESET", "SCREEN_ADDRESS", "SSD1306_WHITE", "SSD1306_SWITCHCAPVCC"]
        for word in macros:
            pattern = QRegularExpression(rf"\\b{word}\\b")
            self.rules.append((pattern, macro_format))

        # Single-line comment
        self.rules.append((QRegularExpression("//[^\n]*"), comment_format))

        # Preprocessor directive
        self.rules.append((QRegularExpression("#[a-zA-Z]+"), keyword_format))

        # Hex values (e.g. 0x3F)
        self.rules.append((QRegularExpression("0[xX][0-9a-fA-F]+"), hex_format))

        # Integers
        self.rules.append((QRegularExpression("\\b[0-9]+\\b"), number_format))

        # String literals
        self.rules.append((QRegularExpression("\".*\""), string_format))
        self.rules.append((QRegularExpression("<.*>"), string_format))

    def highlightBlock(self, text):
        for pattern, char_format in self.rules:
            iterator = pattern.globalMatch(text)
            while iterator.hasNext():
                match = iterator.next()
                self.setFormat(match.capturedStart(), match.capturedLength(), char_format)

class CodePreviewWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Code editor setup
        self.editor = QTextEdit()
        self.editor.setReadOnly(True)
        self.editor.setLineWrapMode(QTextEdit.NoWrap)
        
        # Configure font
        font = QFont("Consolas", 10)
        if sys.platform == "darwin":
            font = QFont("Menlo", 10)
        self.editor.setFont(font)

        # Apply highlighters
        self.highlighter = CppHighlighter(self.editor.document())

        layout.addWidget(self.editor)

        # Buttons Panel
        btn_layout = QHBoxLayout()
        self.copy_btn = QPushButton("📋 Copy to Clipboard")
        self.save_btn = QPushButton("💾 Save As File")
        
        self.copy_btn.clicked.connect(self.copy_to_clipboard)
        self.save_btn.clicked.connect(self.save_to_file)
        
        btn_layout.addWidget(self.copy_btn)
        btn_layout.addWidget(self.save_btn)
        layout.addLayout(btn_layout)

    def set_code(self, code_text: str):
        """Sets the code text inside editor."""
        self.editor.setPlainText(code_text)

    def copy_to_clipboard(self):
        from PySide6.QtGui import QGuiApplication
        clipboard = QGuiApplication.clipboard()
        clipboard.setText(self.editor.toPlainText())
        
        # Temp display change to provide visual feedback
        original_text = self.copy_btn.text()
        self.copy_btn.setText("✓ Copied!")
        self.copy_btn.setEnabled(False)
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1500, lambda: (self.copy_btn.setText(original_text), self.copy_btn.setEnabled(True)))

    def save_to_file(self):
        code_str = self.editor.toPlainText()
        if not code_str:
            return

        # Simple file guess extension based on inclusion
        ext = "cpp" if "drawBitmap" in code_str else "h"
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Save Generated Code",
            f"bitmap.{ext}",
            "C++ Files (*.cpp *.h);;All Files (*)"
        )
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(code_str)
                QMessageBox.information(self, "Success", "File saved successfully!")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not save file: {str(e)}")
