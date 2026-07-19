from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QCheckBox
from PySide6.QtCore import Signal
import numpy as np
import cv2
import qrcode

class QRGeneratorWidget(QWidget):
    # Emits the generated NumPy BGR image
    imageGenerated = Signal(np.ndarray)

    def __init__(self, parent=None):
        super().__init__(parent)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(10)
        
        title = QLabel("QR Code Generator")
        title.setObjectName("section_title")
        layout.addWidget(title)

        # Text/URL input
        layout.addWidget(QLabel("URL or Text to encode:"))
        self.text_input = QLineEdit("https://github.com")
        self.text_input.textChanged.connect(self.generate)
        layout.addWidget(self.text_input)

        # Option to invert QR code colors
        self.invert_checkbox = QCheckBox("Invert Colors (White blocks, Black background)")
        self.invert_checkbox.setChecked(True) # True by default for OLED displays
        self.invert_checkbox.stateChanged.connect(self.generate)
        layout.addWidget(self.invert_checkbox)

        # Border padding size
        layout.addWidget(QLabel("QR Border Padding (Blocks):"))
        self.border_input = QLineEdit("2")
        self.border_input.textChanged.connect(self.generate)
        layout.addWidget(self.border_input)
        
        self.generate_btn = QPushButton("Generate QR Code")
        self.generate_btn.setObjectName("accent_btn")
        self.generate_btn.clicked.connect(self.generate)
        layout.addWidget(self.generate_btn)
        
        layout.addStretch()

        # Target dimensions (e.g. 128x64, will center QR on screen)
        self.target_width = 128
        self.target_height = 64

    def update_target_dimensions(self, w: int, h: int):
        self.target_width = w
        self.target_height = h
        self.generate()

    def generate(self):
        text = self.text_input.text()
        if not text:
            # Generate empty black image
            img_np = np.zeros((self.target_height, self.target_width, 3), dtype=np.uint8)
            self.imageGenerated.emit(img_np)
            return

        border = 2
        try:
            border = int(self.border_input.text())
        except ValueError:
            pass

        try:
            # 1. Generate QR Code using the qrcode library
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=border
            )
            qr.add_data(text)
            qr.make(fit=True)

            # Draw the QR code
            # Note: For QR codes to scan, they traditionally need light backgrounds. 
            # If invert is checked, we make modules white and background black.
            if self.invert_checkbox.isChecked():
                qr_img = qr.make_image(fill_color="white", back_color="black")
            else:
                qr_img = qr.make_image(fill_color="black", back_color="white")

            # Convert PIL image to BGR numpy array
            pil_img = qr_img.convert("RGB")
            qr_np = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

            # 2. Resize QR code to fit target OLED screen height (as QR codes are square)
            qr_size = min(self.target_height, self.target_width)
            resized_qr = cv2.resize(qr_np, (qr_size, qr_size), interpolation=cv2.INTER_NEAREST)

            # 3. Create full screen target size canvas
            # Base color matches QR background (black if inverted, white if not)
            bg_color = (0, 0, 0) if self.invert_checkbox.isChecked() else (255, 255, 255)
            full_canvas = np.zeros((self.target_height, self.target_width, 3), dtype=np.uint8)
            full_canvas[:, :] = bg_color

            # Paste QR code centered on the canvas
            x_offset = (self.target_width - qr_size) // 2
            y_offset = (self.target_height - qr_size) // 2
            full_canvas[y_offset:y_offset + qr_size, x_offset:x_offset + qr_size] = resized_qr

            self.imageGenerated.emit(full_canvas)

        except Exception as e:
            # Fallback black canvas in case of errors
            print("QR Code generation error:", str(e))
            img_np = np.zeros((self.target_height, self.target_width, 3), dtype=np.uint8)
            self.imageGenerated.emit(img_np)
