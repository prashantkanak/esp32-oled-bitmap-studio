from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget, QLabel, QFileDialog, QMessageBox, QFrame, QProgressBar
from PySide6.QtCore import Qt
import cv2
import os
import zipfile
import numpy as np
from oled_bitmap_studio.processing.resize import resize_image
from oled_bitmap_studio.processing.threshold import apply_image_controls, apply_threshold
from oled_bitmap_studio.processing.bitmap_generator import pack_bits, generate_cpp_array
from oled_bitmap_studio.export.xbm_export import convert_to_xbm_string

class BatchConverterWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.batch_files = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(10)

        title = QLabel("Batch Image Converter")
        title.setObjectName("section_title")
        layout.addWidget(title)

        layout.addWidget(QLabel("Selected Images for Batch Conversion:"))
        
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)

        # Buttons
        btn_layout = QHBoxLayout()
        self.add_btn = QPushButton("➕ Add Images")
        self.remove_btn = QPushButton("❌ Remove Selected")
        self.clear_btn = QPushButton("🧹 Clear All")
        
        self.add_btn.clicked.connect(self.add_files)
        self.remove_btn.clicked.connect(self.remove_file)
        self.clear_btn.clicked.connect(self.clear_files)
        
        btn_layout.addWidget(self.add_btn)
        btn_layout.addWidget(self.remove_btn)
        btn_layout.addWidget(self.clear_btn)
        layout.addLayout(btn_layout)

        # Progress bar
        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        # Settings variables (will be updated by the main pipeline before running)
        self.target_width = 128
        self.target_height = 64
        self.resize_mode = "Fit"
        self.brightness = 0.0
        self.contrast = 0.0
        self.gamma = 1.0
        self.sharpness = 0.0
        self.noise_reduction = 0.0
        self.threshold_val = 127
        self.dithering_algo = "Floyd-Steinberg"
        self.invert = False

        self.export_btn = QPushButton("📦 Convert & Export ZIP Archive")
        self.export_btn.setObjectName("accent_btn")
        self.export_btn.clicked.connect(self.process_batch)
        layout.addWidget(self.export_btn)
        
        layout.addStretch()

    def update_settings(self, w, h, mode, bright, cont, gam, sharp, noise, thresh, dither, inv):
        self.target_width = w
        self.target_height = h
        self.resize_mode = mode
        self.brightness = bright
        self.contrast = cont
        self.gamma = gam
        self.sharpness = sharp
        self.noise_reduction = noise
        self.threshold_val = thresh
        self.dithering_algo = dither
        self.invert = inv

    def add_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select Images for Batch", "", "Images (*.png *.jpg *.jpeg *.bmp *.webp *.tiff)"
        )
        if files:
            for f in files:
                if f not in self.batch_files:
                    self.batch_files.append(f)
                    self.list_widget.addItem(os.path.basename(f))

    def remove_file(self):
        row = self.list_widget.currentRow()
        if row >= 0:
            self.list_widget.takeItem(row)
            self.batch_files.pop(row)

    def clear_files(self):
        self.batch_files.clear()
        self.list_widget.clear()

    def process_batch(self):
        if not self.batch_files:
            QMessageBox.warning(self, "Warning", "Please select files to convert first.")
            return

        zip_filename, _ = QFileDialog.getSaveFileName(
            self, "Save Export Archive", "oled_bitmaps.zip", "ZIP Archives (*.zip)"
        )
        if not zip_filename:
            return

        self.progress.setVisible(True)
        self.progress.setMaximum(len(self.batch_files))
        self.progress.setValue(0)
        
        try:
            with zipfile.ZipFile(zip_filename, 'w') as zip_file:
                for idx, path in enumerate(self.batch_files):
                    self.progress.setValue(idx)
                    img = cv2.imread(path)
                    if img is None:
                        continue

                    # Process image
                    resized = resize_image(img, (self.target_width, self.target_height), mode=self.resize_mode)
                    gray = apply_image_controls(
                        resized,
                        brightness=self.brightness,
                        contrast=self.contrast,
                        gamma=self.gamma,
                        sharpness=self.sharpness,
                        noise_reduction=self.noise_reduction
                    )
                    
                    # Apply dither or threshold
                    if self.dithering_algo == "None" or self.dithering_algo == "Threshold":
                        binary = apply_threshold(gray, threshold_value=self.threshold_val, invert=self.invert)
                    else:
                        from oled_bitmap_studio.processing.dithering import apply_dithering
                        binary = apply_dithering(gray, algorithm=self.dithering_algo, threshold_val=self.threshold_val)
                        if self.invert:
                            binary = cv2.bitwise_not(binary)

                    # Pack bits
                    packed_msb = pack_bits(binary, msb_first=True)
                    packed_lsb = pack_bits(binary, msb_first=False)

                    base_name = os.path.splitext(os.path.basename(path))[0]
                    clean_name = base_name.replace(" ", "_").replace("-", "_").lower()

                    # Write C Array Header file
                    cpp_array = generate_cpp_array(packed_msb, f"epd_bitmap_{clean_name}", self.target_width, self.target_height, msb_first=True)
                    header_content = f"""#ifndef BITMAP_{clean_name.upper()}_H
#define BITMAP_{clean_name.upper()}_H
#include <pgmspace.h>

{cpp_array}

#endif
"""
                    zip_file.writestr(f"{clean_name}.h", header_content)

                    # Write XBM file (LSB-first)
                    xbm_content = convert_to_xbm_string(packed_lsb, f"{clean_name}", self.target_width, self.target_height)
                    zip_file.writestr(f"{clean_name}.xbm", xbm_content)

                    # Save PNG preview
                    # Convert monochrome 0/255 to standard 8-bit visual image
                    preview_img = cv2.cvtColor(binary, cv2.COLOR_GRAY2BGR)
                    _, buf = cv2.imencode(".png", preview_img)
                    zip_file.writestr(f"preview_{clean_name}.png", buf.tobytes())

            self.progress.setValue(len(self.batch_files))
            QMessageBox.information(self, "Success", f"Batch conversion complete! Exported to:\n{zip_filename}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error during batch process: {str(e)}")
        finally:
            self.progress.setVisible(False)
