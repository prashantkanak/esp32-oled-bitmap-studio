from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QHBoxLayout, QFrame
from PySide6.QtCore import Qt, QRectF, QPoint
from PySide6.QtGui import QPainter, QColor, QPen
import numpy as np

class PixelInspectorWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        
        title = QLabel("Pixel Inspector")
        title.setObjectName("section_title")
        layout.addWidget(title)

        # Container for stats
        stats_frame = QFrame()
        stats_frame.setFrameShape(QFrame.StyledPanel)
        stats_layout = QVBoxLayout(stats_frame)
        stats_layout.setSpacing(5)
        
        self.coord_lbl = QLabel("Coordinate: (X: -, Y: -)")
        self.state_lbl = QLabel("State: -")
        self.index_lbl = QLabel("Byte Offset: -")
        self.bit_lbl = QLabel("Bit Mask: -")
        
        stats_layout.addWidget(self.coord_lbl)
        stats_layout.addWidget(self.state_lbl)
        stats_layout.addWidget(self.index_lbl)
        stats_layout.addWidget(self.bit_lbl)
        
        layout.addWidget(stats_frame)

        # Magnified Grid view label
        layout.addWidget(QLabel("Local Magnifier (7x7)"))
        
        # Grid canvas widget
        self.grid_canvas = MagnifierCanvas()
        layout.addWidget(self.grid_canvas)
        layout.addStretch()

    def update_pixel(self, x: int, y: int, is_on: bool, binary_image: np.ndarray, msb_first: bool = True):
        """Updates inspection labels and local pixel grid based on hovered coordinates."""
        if binary_image is None:
            return
        
        h, w = binary_image.shape[:2]
        
        # Coordinates labels
        self.coord_lbl.setText(f"Coordinate: (X: {x}, Y: {y})")
        self.state_lbl.setText(f"State: {'WHITE (ON)' if is_on else 'BLACK (OFF)'}")
        
        # Calculate byte and bit index
        row_bytes = (w + 7) // 8
        byte_index = y * row_bytes + (x // 8)
        bit_index = x % 8
        
        self.index_lbl.setText(f"Byte Offset: {byte_index} (Row: {y}, Col Byte: {x // 8})")
        
        if msb_first:
            # Bit 7 is leftmost
            bit_mask = 1 << (7 - bit_index)
            self.bit_lbl.setText(f"Bit Mask: 0x{bit_mask:02X} (Bit {7 - bit_index} of byte)")
        else:
            # Bit 0 is leftmost
            bit_mask = 1 << bit_index
            self.bit_lbl.setText(f"Bit Mask: 0x{bit_mask:02X} (Bit {bit_index} of byte)")

        # Update Magnifier grid
        # Extract 7x7 slice around (x, y)
        grid_data = np.zeros((7, 7), dtype=np.uint8)
        for r_offset in range(-3, 4):
            for c_offset in range(-3, 4):
                img_y = y + r_offset
                img_x = x + c_offset
                grid_y = r_offset + 3
                grid_x = c_offset + 3
                
                if 0 <= img_y < h and 0 <= img_x < w:
                    grid_data[grid_y, grid_x] = binary_image[img_y, img_x]
                else:
                    grid_data[grid_y, grid_x] = 0 # Out of bounds is black
        
        self.grid_canvas.set_data(grid_data)

class MagnifierCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(140, 140)
        self.grid_data = np.zeros((7, 7), dtype=np.uint8)

    def set_data(self, data: np.ndarray):
        self.grid_data = data.copy()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(10, 10, 10))

        cell_size = 20 # 140 / 7
        
        for r in range(7):
            for c in range(7):
                px_val = self.grid_data[r, c]
                x = c * cell_size
                y = r * cell_size
                
                # Draw cell pixel
                if px_val == 255:
                    painter.fillRect(x, y, cell_size - 1, cell_size - 1, QColor(0, 224, 255))
                else:
                    painter.fillRect(x, y, cell_size - 1, cell_size - 1, QColor(25, 25, 25))

                # Highlight center pixel (which is the exact coordinate inspected)
                if r == 3 and c == 3:
                    painter.setPen(QPen(QColor(255, 100, 100), 2))
                    painter.drawRect(x, y, cell_size - 1, cell_size - 1)
                else:
                    painter.setPen(QPen(QColor(40, 40, 40), 1))
                    painter.drawRect(x, y, cell_size - 1, cell_size - 1)
        
        # Center target text
        painter.setPen(QColor(255, 100, 100))
        painter.drawText(self.rect(), Qt.AlignCenter, "")
