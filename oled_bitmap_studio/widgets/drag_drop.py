from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel, QFileDialog
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
import os

class DragDropArea(QFrame):
    fileSelected = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setObjectName("drag_drop_area")
        
        # Style sheet
        self.default_style = """
            QFrame#drag_drop_area {
                border: 2px dashed #3e3e42;
                border-radius: 8px;
                background-color: #1a1a1a;
            }
            QFrame#drag_drop_area:hover {
                border-color: #00ADB5;
                background-color: #222222;
            }
        """
        self.hover_style = """
            QFrame#drag_drop_area {
                border: 2px dashed #00ADB5;
                border-radius: 8px;
                background-color: #2b2b2b;
            }
        """
        self.setStyleSheet(self.default_style)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        self.icon_label = QLabel("📥")
        self.icon_label.setStyleSheet("font-size: 32px; border: none; background: transparent;")
        self.icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.icon_label)

        self.text_label = QLabel("Drag & Drop Image here\n- or -\nClick to Browse Files")
        self.text_label.setStyleSheet("color: #8a8a8a; border: none; background: transparent; font-size: 13px; line-height: 1.4;")
        self.text_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.text_label)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            filename, _ = QFileDialog.getOpenFileName(
                self,
                "Select Image File",
                "",
                "Image Files (*.png *.jpg *.jpeg *.bmp *.webp *.tiff);;All Files (*)"
            )
            if filename:
                self.fileSelected.emit(filename)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setStyleSheet(self.hover_style)

    def dragLeaveEvent(self, event):
        self.setStyleSheet(self.default_style)

    def dropEvent(self, event: QDropEvent):
        self.setStyleSheet(self.default_style)
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if os.path.exists(path):
                # Verify file extension is an image
                _, ext = os.path.splitext(path)
                if ext.lower() in ['.png', '.jpg', '.jpeg', '.bmp', '.webp', '.tiff']:
                    self.fileSelected.emit(path)
                    break
