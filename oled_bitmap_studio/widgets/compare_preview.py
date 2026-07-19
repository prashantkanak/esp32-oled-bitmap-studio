from PySide6.QtWidgets import QWidget, QGridLayout, QLabel, QScrollArea, QVBoxLayout, QFrame
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
import numpy as np
from oled_bitmap_studio.processing.dithering import apply_dithering

class DitheringCompareWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        title = QLabel("Dithering Live Comparison")
        title.setObjectName("section_title")
        main_layout.addWidget(title)
        
        # Scroll Area to hold the grid
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        main_layout.addWidget(scroll)
        
        scroll_content = QWidget()
        self.grid_layout = QGridLayout(scroll_content)
        self.grid_layout.setSpacing(15)
        scroll.setWidget(scroll_content)
        
        # Keep track of labels
        self.cells = {}
        
        # Dithering algorithms to show
        self.algorithms = [
            "None (Threshold)",
            "Floyd-Steinberg",
            "Atkinson",
            "Ordered Bayer",
            "Jarvis Judice Ninke",
            "Burkes",
            "Sierra"
        ]

    def update_comparison(self, gray_image: np.ndarray, threshold_val: int):
        """Re-generates preview for all dithering types and updates the grid."""
        if gray_image is None or gray_image.size == 0:
            return

        # Clear existing layout
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        self.cells.clear()
        
        h, w = gray_image.shape[:2]
        
        # Determine number of columns in grid
        cols = 3
        
        for idx, algo in enumerate(self.algorithms):
            row = idx // cols
            col = idx % cols
            
            # Container card
            card = QFrame()
            card.setFrameShape(QFrame.StyledPanel)
            card.setStyleSheet("QFrame { background-color: #1e1e1e; border: 1px solid #2d2d2d; border-radius: 6px; }")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(5, 5, 5, 5)
            
            # Label name
            name_lbl = QLabel(algo)
            name_lbl.setAlignment(Qt.AlignCenter)
            name_lbl.setStyleSheet("font-weight: bold; color: #00ADB5; border: none;")
            card_layout.addWidget(name_lbl)
            
            # Dither image
            short_algo = algo.split(" (")[0] if " (" in algo else algo
            dithered = apply_dithering(gray_image, short_algo, threshold_val)
            
            # Convert binary (0/255) to QImage
            # For high visibility, let's convert black (0) to #050505 and white (255) to cyan #00ADB5
            colored = np.zeros((h, w, 3), dtype=np.uint8)
            colored[dithered == 255] = [0, 224, 255] # Cyan
            colored[dithered == 0] = [10, 10, 10]    # Dark Grey
            
            qimg = QImage(colored.data, w, h, w * 3, QImage.Format_RGB888)
            
            # Scale for display while maintaining crisp nearest-neighbor scaling
            img_lbl = QLabel()
            img_lbl.setAlignment(Qt.AlignCenter)
            img_lbl.setStyleSheet("border: none;")
            
            pixmap = QPixmap.fromImage(qimg)
            # Scale up to a reasonable size (e.g. width 180px)
            scale_w = 180
            scale_h = int(scale_w * h / w)
            img_lbl.setPixmap(pixmap.scaled(scale_w, scale_h, Qt.KeepAspectRatio, Qt.FastTransformation))
            
            card_layout.addWidget(img_lbl)
            
            self.grid_layout.addWidget(card, row, col)
