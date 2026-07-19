from PySide6.QtCore import Qt, QPoint, QRectF, Signal
from PySide6.QtGui import QPainter, QColor, QPen, QWheelEvent, QMouseEvent, QImage, QPixmap
from PySide6.QtWidgets import QWidget
import numpy as np
import cv2

class OLEDPreviewWidget(QWidget):
    # Signal emitted when mouse moves over a pixel, passing (x, y, is_on)
    pixelHovered = Signal(int, int, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.ClickFocus)

        # Image references
        self.original_gray: np.ndarray = None  # Original/adjusted grayscale image
        self.binary_image: np.ndarray = None   # Target thresholded binary image

        # Pan and Zoom state
        self.zoom = 4.0
        self.offset = QPoint(0, 0)
        self.last_mouse_pos = QPoint(0, 0)
        self.is_panning = False

        # Options
        self.show_grid = True
        self.pixel_color = QColor(0, 224, 255) # Cyan-blue OLED light
        self.before_after_mode = False
        self.split_ratio = 0.5  # 0.0 to 1.0
        self.is_dragging_split = False

    def set_images(self, gray: np.ndarray, binary: np.ndarray):
        """Sets the grayscale and binary images and repaints."""
        self.original_gray = gray
        self.binary_image = binary
        self.update()

    def reset_view(self):
        """Resets zoom and offset to fit screen."""
        self.zoom = 4.0
        self.offset = QPoint(0, 0)
        self.update()

    def set_zoom(self, zoom_factor: float):
        self.zoom = max(1.0, min(zoom_factor, 32.0))
        self.update()

    def set_pixel_color(self, color_name: str):
        if color_name == "White":
            self.pixel_color = QColor(255, 255, 255)
        elif color_name == "Blue":
            self.pixel_color = QColor(0, 180, 255)
        elif color_name == "Yellow-Blue":
            # Yellow top, Blue bottom simulation is done in paintEvent if needed
            self.pixel_color = QColor(240, 240, 0)
        else:
            self.pixel_color = QColor(0, 224, 255)  # Cyan default
        self.update()

    def toggle_grid(self, enabled: bool):
        self.show_grid = enabled
        self.update()

    def set_before_after(self, enabled: bool):
        self.before_after_mode = enabled
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        # Enable anti-aliasing for smooth lines
        painter.setRenderHint(QPainter.Antialiasing)

        # Draw background (pitch black OLED canvas)
        painter.fillRect(self.rect(), QColor(5, 5, 5))

        if self.binary_image is None:
            painter.setPen(QColor(100, 100, 100))
            painter.drawText(self.rect(), Qt.AlignCenter, "Drag & Drop Image or Click 'Import' to start")
            return

        h, w = self.binary_image.shape[:2]

        # Calculate bounding box of OLED screen centered on panel
        screen_w = w * self.zoom
        screen_h = h * self.zoom
        
        # Base top-left coordinate centered in widget
        base_x = (self.width() - screen_w) / 2 + self.offset.x()
        base_y = (self.height() - screen_h) / 2 + self.offset.y()

        # Render grayscale preview (before) and binary preview (after) side-by-side if comparison mode is ON
        # We can draw the pixels inside their grid cells
        split_x_px = int(w * self.split_ratio)

        for r in range(h):
            for c in range(w):
                # Calculate coordinates of this pixel
                px_x = base_x + c * self.zoom
                px_y = base_y + r * self.zoom

                # Skip drawing if pixel is outside visible widget bounds
                if (px_x + self.zoom < 0 or px_x > self.width() or
                    px_y + self.zoom < 0 or px_y > self.height()):
                    continue

                # Determine pixel brightness / color
                is_after = not self.before_after_mode or (c >= split_x_px)

                if is_after:
                    # Binary mode: either off (black) or on (pixel_color)
                    pixel_val = self.binary_image[r, c]
                    if pixel_val == 255:
                        # Draw OLED pixel
                        color = self.pixel_color
                        # Simulate yellow-blue display preset (e.g. top 16 rows yellow, rest blue)
                        if self.pixel_color.yellow() > 100 and r < min(16, h):
                            color = QColor(255, 230, 0)
                        elif self.pixel_color.yellow() > 100:
                            color = QColor(0, 160, 255)
                            
                        painter.fillRect(QRectF(px_x, px_y, self.zoom - 0.5, self.zoom - 0.5), color)
                else:
                    # Before mode: grayscale pixel
                    if self.original_gray is not None:
                        val = self.original_gray[r, c]
                        painter.fillRect(QRectF(px_x, px_y, self.zoom - 0.5, self.zoom - 0.5), QColor(val, val, val))

        # Draw grid lines if requested and zoom is large enough to see it
        if self.show_grid and self.zoom >= 3.0:
            grid_pen = QPen(QColor(30, 30, 30, 150), 0.5)
            painter.setPen(grid_pen)
            # Vertical lines
            for c in range(w + 1):
                lx = base_x + c * self.zoom
                painter.drawLine(QPoint(lx, base_y), QPoint(lx, base_y + screen_h))
            # Horizontal lines
            for r in range(h + 1):
                ly = base_y + r * self.zoom
                painter.drawLine(QPoint(base_x, ly), QPoint(base_x + screen_w, ly))

        # Draw Split Handle in Comparison Mode
        if self.before_after_mode:
            handle_x = base_x + split_x_px * self.zoom
            painter.setPen(QPen(QColor(0, 224, 255), 2, Qt.DashLine))
            painter.drawLine(QPoint(handle_x, base_y), QPoint(handle_x, base_y + screen_h))

            # Handle knob
            knob_y = base_y + screen_h / 2
            painter.setPen(QPen(QColor(0, 224, 255), 1.5))
            painter.setBrush(QColor(30, 30, 30))
            painter.drawEllipse(QPoint(handle_x, knob_y), 8, 16)
            painter.drawText(QRectF(handle_x - 15, knob_y - 8, 30, 16), Qt.AlignCenter, "↔")

    # Zoom and Pan Handlers
    def wheelEvent(self, event: QWheelEvent):
        # Center zoom on mouse cursor
        mouse_pos = event.position()
        old_zoom = self.zoom

        # Calculate step
        angle = event.angleDelta().y()
        if angle > 0:
            self.zoom = min(32.0, self.zoom * 1.25)
        else:
            self.zoom = max(1.0, self.zoom / 1.25)

        # Shift offset so cursor stays over the same pixel
        h, w = self.binary_image.shape[:2] if self.binary_image is not None else (0, 0)
        if w > 0:
            base_x = (self.width() - w * old_zoom) / 2 + self.offset.x()
            base_y = (self.height() - h * old_zoom) / 2 + self.offset.y()
            
            # Distance from display center
            rel_x = mouse_pos.x() - base_x
            rel_y = mouse_pos.y() - base_y
            
            self.offset.setX(int(mouse_pos.x() - (rel_x * self.zoom / old_zoom) - (self.width() - w * self.zoom) / 2))
            self.offset.setY(int(mouse_pos.y() - (rel_y * self.zoom / old_zoom) - (self.height() - h * self.zoom) / 2))

        self.update()

    def mousePressEvent(self, event: QMouseEvent):
        if self.binary_image is None:
            return

        h, w = self.binary_image.shape[:2]
        screen_w = w * self.zoom
        base_x = (self.width() - screen_w) / 2 + self.offset.x()
        split_x_px = int(w * self.split_ratio)
        handle_x = base_x + split_x_px * self.zoom

        # Check if clicking comparison slider handle
        if self.before_after_mode and abs(event.position().x() - handle_x) < 15:
            self.is_dragging_split = True
        else:
            self.is_panning = True
            self.last_mouse_pos = event.position().toPoint()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.binary_image is None:
            return

        h, w = self.binary_image.shape[:2]
        
        # If dragging comparison line
        if self.is_dragging_split:
            screen_w = w * self.zoom
            base_x = (self.width() - screen_w) / 2 + self.offset.x()
            rel_click_x = event.position().x() - base_x
            new_ratio = rel_click_x / max(1.0, screen_w)
            self.split_ratio = max(0.0, min(new_ratio, 1.0))
            self.update()
            return

        # If panning
        if self.is_panning:
            delta = event.position().toPoint() - self.last_mouse_pos
            self.offset += delta
            self.last_mouse_pos = event.position().toPoint()
            self.update()
            return

        # Regular hover details for pixel inspector
        screen_w = w * self.zoom
        screen_h = h * self.zoom
        base_x = (self.width() - screen_w) / 2 + self.offset.x()
        base_y = (self.height() - screen_h) / 2 + self.offset.y()

        rel_x = event.position().x() - base_x
        rel_y = event.position().y() - base_y

        col = int(rel_x // self.zoom)
        row = int(rel_y // self.zoom)

        if 0 <= col < w and 0 <= row < h:
            val = self.binary_image[row, col] == 255
            self.pixelHovered.emit(col, row, bool(val))

    def mouseReleaseEvent(self, event: QMouseEvent):
        self.is_panning = False
        self.is_dragging_split = False
