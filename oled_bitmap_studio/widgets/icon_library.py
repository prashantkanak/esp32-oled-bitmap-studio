from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QHBoxLayout
from PySide6.QtCore import Signal
from PIL import Image, ImageDraw
import numpy as np
import cv2

class IconLibraryWidget(QWidget):
    # Emits the generated NumPy BGR image
    imageGenerated = Signal(np.ndarray)

    def __init__(self, parent=None):
        super().__init__(parent)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(10)
        
        title = QLabel("Built-in Icon Library")
        title.setObjectName("section_title")
        layout.addWidget(title)

        # Icons list
        self.list_widget = QListWidget()
        self.icons_list = [
            "WiFi", "Bluetooth", "Battery", "Temperature", "Humidity", 
            "Heart", "Warning", "Check", "Cross", "Cloud", "Rain", 
            "Sun", "Moon", "Settings", "Home", "User", "Folder", "Camera"
        ]
        
        for name in self.icons_list:
            item = QListWidgetItem(name)
            self.list_widget.addItem(item)
            
        self.list_widget.currentRowChanged.connect(self.generate)
        layout.addWidget(self.list_widget)

        self.insert_btn = QPushButton("Render Icon to Canvas")
        self.insert_btn.setObjectName("accent_btn")
        self.insert_btn.clicked.connect(self.generate)
        layout.addWidget(self.insert_btn)
        
        layout.addStretch()

        # Target dimensions (e.g. 128x64)
        self.target_width = 128
        self.target_height = 64

    def update_target_dimensions(self, w: int, h: int):
        self.target_width = w
        self.target_height = h
        self.generate()

    def generate(self):
        current_item = self.list_widget.currentItem()
        if not current_item:
            return

        icon_name = current_item.text()

        # 1. Create a black square image for the icon (e.g., 32x32)
        icon_size = 32
        pil_icon = Image.new("RGB", (icon_size, icon_size), color=(0, 0, 0))
        draw = ImageDraw.Draw(pil_icon)

        # Drawing coordinates (margins inside 32x32 box)
        c_x, c_y = icon_size // 2, icon_size // 2

        # Draw icons programmatically in white
        if icon_name == "WiFi":
            # Wifi signal waves
            draw.arc([14, 14, 18, 18], start=220, end=320, fill=(255, 255, 255), width=2)
            draw.arc([10, 10, 22, 22], start=220, end=320, fill=(255, 255, 255), width=2)
            draw.arc([6, 6, 26, 26], start=220, end=320, fill=(255, 255, 255), width=2)
            draw.ellipse([15, 18, 17, 20], fill=(255, 255, 255))
        elif icon_name == "Bluetooth":
            # Geometric bluetooth icon
            draw.line([(16, 4), (16, 28)], fill=(255, 255, 255), width=2)
            draw.line([(16, 4), (22, 10)], fill=(255, 255, 255), width=2)
            draw.line([(22, 10), (10, 22)], fill=(255, 255, 255), width=2)
            draw.line([(10, 10), (22, 22)], fill=(255, 255, 255), width=2)
            draw.line([(22, 22), (16, 28)], fill=(255, 255, 255), width=2)
        elif icon_name == "Battery":
            # Battery cylinder & cap
            draw.rectangle([6, 10, 24, 22], outline=(255, 255, 255), width=2)
            draw.rectangle([24, 13, 26, 19], fill=(255, 255, 255))
            # Charge levels
            draw.rectangle([9, 13, 13, 19], fill=(255, 255, 255))
            draw.rectangle([14, 13, 18, 19], fill=(255, 255, 255))
            draw.rectangle([19, 13, 21, 19], fill=(255, 255, 255))
        elif icon_name == "Temperature":
            # Thermometer
            draw.ellipse([13, 20, 19, 26], fill=(255, 255, 255))
            draw.rectangle([14, 6, 18, 22], fill=(255, 255, 255))
            draw.ellipse([13, 20, 19, 26], outline=(255, 255, 255), width=2)
            draw.rectangle([14, 6, 18, 22], outline=(255, 255, 255), width=2)
            draw.ellipse([15, 22, 17, 24], fill=(0, 0, 0)) # hollow bulb
        elif icon_name == "Humidity":
            # Water drop
            # Draw triangle + bottom circle
            draw.polygon([(16, 4), (10, 18), (22, 18)], fill=(255, 255, 255))
            draw.ellipse([10, 14, 22, 26], fill=(255, 255, 255))
        elif icon_name == "Heart":
            # Classic heart
            draw.polygon([(16, 26), (6, 16), (6, 11), (11, 6), (16, 11), (21, 6), (26, 11), (26, 16)], fill=(255, 255, 255))
        elif icon_name == "Warning":
            # Exclamation Triangle
            draw.polygon([(16, 4), (5, 26), (27, 26)], outline=(255, 255, 255), width=2)
            draw.line([(16, 10), (16, 18)], fill=(255, 255, 255), width=2)
            draw.ellipse([15, 21, 17, 23], fill=(255, 255, 255))
        elif icon_name == "Check":
            # Tick mark
            draw.line([(6, 16), (13, 23)], fill=(255, 255, 255), width=3)
            draw.line([(13, 23), (27, 8)], fill=(255, 255, 255), width=3)
        elif icon_name == "Cross":
            # X mark
            draw.line([(6, 6), (26, 26)], fill=(255, 255, 255), width=3)
            draw.line([(26, 6), (6, 26)], fill=(255, 255, 255), width=3)
        elif icon_name == "Cloud":
            # Fluffy cloud
            draw.ellipse([8, 14, 16, 22], fill=(255, 255, 255))
            draw.ellipse([14, 10, 24, 20], fill=(255, 255, 255))
            draw.ellipse([20, 14, 26, 22], fill=(255, 255, 255))
            draw.rectangle([12, 16, 22, 22], fill=(255, 255, 255))
        elif icon_name == "Rain":
            # Cloud + raindrops
            draw.ellipse([8, 10, 16, 18], fill=(255, 255, 255))
            draw.ellipse([14, 7, 24, 17], fill=(255, 255, 255))
            draw.ellipse([20, 10, 26, 18], fill=(255, 255, 255))
            draw.rectangle([12, 12, 22, 18], fill=(255, 255, 255))
            # Drops
            draw.line([(11, 21), (9, 25)], fill=(255, 255, 255), width=1)
            draw.line([(16, 22), (14, 26)], fill=(255, 255, 255), width=1)
            draw.line([(21, 21), (19, 25)], fill=(255, 255, 255), width=1)
        elif icon_name == "Sun":
            # Circle + rays
            draw.ellipse([11, 11, 21, 21], fill=(255, 255, 255))
            for i in range(8):
                angle = i * 45
                import math
                rad = math.radians(angle)
                x1 = int(16 + 11 * math.cos(rad))
                y1 = int(16 + 11 * math.sin(rad))
                x2 = int(16 + 14 * math.cos(rad))
                y2 = int(16 + 14 * math.sin(rad))
                draw.line([(x1, y1), (x2, y2)], fill=(255, 255, 255), width=1)
        elif icon_name == "Moon":
            # Crescent moon
            draw.ellipse([6, 6, 26, 26], fill=(255, 255, 255))
            draw.ellipse([12, 4, 30, 22], fill=(0, 0, 0))
        elif icon_name == "Settings":
            # Gear
            draw.ellipse([9, 9, 23, 23], outline=(255, 255, 255), width=3)
            draw.ellipse([14, 14, 18, 18], fill=(255, 255, 255))
            for i in range(8):
                angle = i * 45
                import math
                rad = math.radians(angle)
                x1 = int(16 + 7 * math.cos(rad))
                y1 = int(16 + 7 * math.sin(rad))
                x2 = int(16 + 13 * math.cos(rad))
                y2 = int(16 + 13 * math.sin(rad))
                draw.line([(x1, y1), (x2, y2)], fill=(255, 255, 255), width=3)
        elif icon_name == "Home":
            # House
            draw.polygon([(16, 5), (6, 15), (26, 15)], fill=(255, 255, 255))
            draw.rectangle([9, 15, 23, 27], fill=(255, 255, 255))
            draw.rectangle([14, 20, 18, 27], fill=(0, 0, 0)) # Door
        elif icon_name == "User":
            # User head & shoulders
            draw.ellipse([11, 6, 21, 16], fill=(255, 255, 255))
            draw.ellipse([6, 18, 26, 32], fill=(255, 255, 255))
        elif icon_name == "Folder":
            # Folder shape
            draw.rectangle([4, 8, 14, 12], fill=(255, 255, 255))
            draw.rectangle([4, 12, 28, 25], outline=(255, 255, 255), width=2)
            draw.line([(4, 12), (28, 12)], fill=(255, 255, 255), width=2)
        elif icon_name == "Camera":
            # Camera silhouette
            draw.rectangle([6, 11, 26, 24], outline=(255, 255, 255), width=2)
            draw.rectangle([12, 8, 20, 11], fill=(255, 255, 255))
            draw.ellipse([11, 13, 21, 23], outline=(255, 255, 255), width=2)

        # 2. Paste centered on target OLED resolution canvas
        full_canvas = np.zeros((self.target_height, self.target_width, 3), dtype=np.uint8)
        
        # Convert icon PIL image to BGR numpy array
        icon_np = cv2.cvtColor(np.array(pil_icon), cv2.COLOR_RGB2BGR)

        # Paste centered
        x_offset = (self.target_width - icon_size) // 2
        y_offset = (self.target_height - icon_size) // 2
        
        # Crop or fit if icon is larger than target display
        paste_w = min(icon_size, self.target_width)
        paste_h = min(icon_size, self.target_height)
        
        full_canvas[y_offset:y_offset+paste_h, x_offset:x_offset+paste_w] = icon_np[:paste_h, :paste_w]

        self.imageGenerated.emit(full_canvas)
