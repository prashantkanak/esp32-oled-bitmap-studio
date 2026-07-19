from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox, QSpinBox, QPushButton, QFileDialog
from PySide6.QtCore import Signal
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import os
import cv2

class TextGeneratorWidget(QWidget):
    # Emits the generated NumPy BGR image when text or font settings change
    imageGenerated = Signal(np.ndarray)

    def __init__(self, parent=None):
        super().__init__(parent)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(10)
        
        title = QLabel("Text Bitmap Generator")
        title.setObjectName("section_title")
        layout.addWidget(title)

        # Text input
        layout.addWidget(QLabel("Text Content:"))
        self.text_input = QLineEdit("ESP32 OLED")
        self.text_input.textChanged.connect(self.generate)
        layout.addWidget(self.text_input)

        # Font size
        layout.addWidget(QLabel("Font Size (px):"))
        self.font_size = QSpinBox()
        self.font_size.setRange(8, 120)
        self.font_size.setValue(16)
        self.font_size.valueChanged.connect(self.generate)
        layout.addWidget(self.font_size)

        # Font face selection
        layout.addWidget(QLabel("Font Family:"))
        self.font_combo = QComboBox()
        self.font_combo.addItems(["Sans-Serif (Default)", "Serif", "Monospace", "Import Custom TTF..."])
        self.font_combo.currentIndexChanged.connect(self.on_font_changed)
        layout.addWidget(self.font_combo)

        # Alignment
        layout.addWidget(QLabel("Alignment:"))
        self.align_combo = QComboBox()
        self.align_combo.addItems(["Center", "Left", "Right"])
        self.align_combo.currentIndexChanged.connect(self.generate)
        layout.addWidget(self.align_combo)

        # Custom TTF tracking
        self.custom_font_path = ""
        
        self.generate_btn = QPushButton("Render to Preview")
        self.generate_btn.setObjectName("accent_btn")
        self.generate_btn.clicked.connect(self.generate)
        layout.addWidget(self.generate_btn)
        
        layout.addStretch()

        # Target dimensions (default 128x64, will update based on current preset)
        self.target_width = 128
        self.target_height = 64

    def update_target_dimensions(self, w: int, h: int):
        self.target_width = w
        self.target_height = h
        self.generate()

    def on_font_changed(self, index: int):
        if index == 3: # Import custom
            filename, _ = QFileDialog.getOpenFileName(
                self, "Import TTF Font", "", "TrueType Fonts (*.ttf *.otf)"
            )
            if filename:
                self.custom_font_path = filename
                self.generate()
            else:
                self.font_combo.setCurrentIndex(0)
        else:
            self.custom_font_path = ""
            self.generate()

    def generate(self):
        text = self.text_input.text()
        if not text:
            # Generate empty black image
            img_np = np.zeros((self.target_height, self.target_width, 3), dtype=np.uint8)
            self.imageGenerated.emit(img_np)
            return

        # 1. Create PIL image with black background
        pil_img = Image.new("RGB", (self.target_width, self.target_height), color=(0, 0, 0))
        draw = ImageDraw.Draw(pil_img)

        # 2. Select font
        size = self.font_size.value()
        try:
            if self.custom_font_path and os.path.exists(self.custom_font_path):
                font = ImageFont.truetype(self.custom_font_path, size)
            else:
                # Load default system font or fallback
                # Try standard names depending on platform
                default_fonts = ["Arial.ttf", "arial.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf"]
                if self.font_combo.currentIndex() == 1:
                    default_fonts = ["Times New Roman.ttf", "times.ttf", "LiberationSerif-Regular.ttf", "DejaVuSerif.ttf"]
                elif self.font_combo.currentIndex() == 2:
                    default_fonts = ["Courier New.ttf", "cour.ttf", "LiberationMono-Regular.ttf", "DejaVuSansMono.ttf"]
                
                font = None
                for font_name in default_fonts:
                    try:
                        font = ImageFont.truetype(font_name, size)
                        break
                    except IOError:
                        continue
                if font is None:
                    # Absolute default fallback
                    font = ImageFont.load_default()
        except Exception:
            font = ImageFont.load_default()

        # 3. Render text
        # Calculate bounding box to align text
        try:
            left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
            text_w = right - left
            text_h = bottom - top
        except AttributeError:
            # Fallback for older PIL versions
            text_w, text_h = draw.textsize(text, font=font)

        # Calculate positioning
        align = self.align_combo.currentText()
        if align == "Center":
            x = (self.target_width - text_w) // 2
        elif align == "Right":
            x = self.target_width - text_w - 5
        else: # Left
            x = 5

        y = (self.target_height - text_h) // 2

        # Draw text in white
        draw.text((x, y), text, font=font, fill=(255, 255, 255))

        # Convert to numpy array in BGR format
        img_np = np.array(pil_img)
        # Convert RGB to BGR for OpenCV consistency
        img_np = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)

        self.imageGenerated.emit(img_np)
