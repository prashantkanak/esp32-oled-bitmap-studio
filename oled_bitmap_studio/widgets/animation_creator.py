from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget, QLabel, QFileDialog, QSpinBox, QMessageBox, QFrame
from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtGui import QImage, QPixmap
import numpy as np
import cv2
import os

class AnimationCreatorWidget(QWidget):
    # Emits when the generated code changes
    codeGenerated = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.frames = []      # List of tuples: (filename, numpy_grayscale, numpy_binary)
        self.current_idx = 0
        
        # Main layout: Split into left (files control) and right (preview & settings)
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 5)

        # Left Column - Controls
        left_panel = QFrame()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        left_layout.addWidget(QLabel("Animation Frames Manager"))
        
        self.list_widget = QListWidget()
        self.list_widget.currentRowChanged.connect(self.select_frame)
        left_layout.addWidget(self.list_widget)

        # Buttons
        btn_layout = QHBoxLayout()
        self.add_btn = QPushButton("➕ Add Frames")
        self.remove_btn = QPushButton("❌ Remove")
        self.clear_btn = QPushButton("🧹 Clear All")
        
        self.add_btn.clicked.connect(self.add_frames)
        self.remove_btn.clicked.connect(self.remove_frame)
        self.clear_btn.clicked.connect(self.clear_frames)
        
        btn_layout.addWidget(self.add_btn)
        btn_layout.addWidget(self.remove_btn)
        btn_layout.addWidget(self.clear_btn)
        left_layout.addLayout(btn_layout)

        # Order buttons
        order_layout = QHBoxLayout()
        self.up_btn = QPushButton("▲ Move Up")
        self.down_btn = QPushButton("▼ Move Down")
        self.up_btn.clicked.connect(self.move_up)
        self.down_btn.clicked.connect(self.move_down)
        order_layout.addWidget(self.up_btn)
        order_layout.addWidget(self.down_btn)
        left_layout.addLayout(order_layout)
        
        main_layout.addWidget(left_panel, 2)

        # Right Column - Preview & Export
        right_panel = QFrame()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setAlignment(Qt.AlignTop)

        # Preview screen
        right_layout.addWidget(QLabel("Animation Live Preview"))
        self.preview_lbl = QLabel("No frames loaded")
        self.preview_lbl.setFixedSize(160, 90)
        self.preview_lbl.setAlignment(Qt.AlignCenter)
        self.preview_lbl.setStyleSheet("background-color: #050505; border: 1px solid #2d2d2d; border-radius: 4px;")
        right_layout.addWidget(self.preview_lbl)

        # Play / Pause / Step Controls
        playback_layout = QHBoxLayout()
        self.play_btn = QPushButton("▶ Play")
        self.stop_btn = QPushButton("⏸ Pause")
        self.play_btn.clicked.connect(self.play)
        self.stop_btn.clicked.connect(self.pause)
        playback_layout.addWidget(self.play_btn)
        playback_layout.addWidget(self.stop_btn)
        right_layout.addLayout(playback_layout)

        # Speed settings
        speed_layout = QHBoxLayout()
        speed_layout.addWidget(QLabel("Frame Delay (ms):"))
        self.delay_spin = QSpinBox()
        self.delay_spin.setRange(10, 5000)
        self.delay_spin.setValue(100) # 100ms default -> 10 FPS
        self.delay_spin.valueChanged.connect(self.update_timer)
        speed_layout.addWidget(self.delay_spin)
        right_layout.addLayout(speed_layout)

        # Code button
        self.gen_code_btn = QPushButton("⚙ Generate Animation Code")
        self.gen_code_btn.setObjectName("accent_btn")
        self.gen_code_btn.clicked.connect(self.generate_code)
        right_layout.addWidget(self.gen_code_btn)
        
        main_layout.addWidget(right_panel, 1)

        # Timer setup
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.next_frame)

        # Target dimensions from current preset
        self.target_width = 128
        self.target_height = 64

    def update_target_dimensions(self, w: int, h: int):
        self.target_width = w
        self.target_height = h
        # Re-process loaded frames if size changes
        # (For simplicity in demo, the user will reload or we preserve coordinates)

    def add_frames(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Select Animation Frames", "", "Images (*.png *.jpg *.jpeg *.bmp)"
        )
        if not files:
            return

        # Sort file names alphabetically to ensure correct frame order
        files.sort()

        from oled_bitmap_studio.processing.resize import resize_image
        from oled_bitmap_studio.processing.threshold import apply_image_controls, apply_threshold

        for path in files:
            name = os.path.basename(path)
            # Load and process image to match current dimensions
            img = cv2.imread(path)
            if img is not None:
                # Resize fit
                resized = resize_image(img, (self.target_width, self.target_height), mode="Fit")
                # Brightness/contrast default
                gray = apply_image_controls(resized)
                # Binary threshold
                binary = apply_threshold(gray)
                
                self.frames.append((name, gray, binary))
                self.list_widget.addItem(name)

        if self.frames and not self.timer.isActive():
            self.current_idx = 0
            self.list_widget.setCurrentRow(0)
            self.show_preview_frame()
            self.generate_code()

    def remove_frame(self):
        row = self.list_widget.currentRow()
        if row >= 0:
            self.list_widget.takeItem(row)
            self.frames.pop(row)
            if self.frames:
                self.current_idx = row % len(self.frames)
                self.list_widget.setCurrentRow(self.current_idx)
                self.show_preview_frame()
            else:
                self.preview_lbl.setText("No frames loaded")
            self.generate_code()

    def clear_frames(self):
        self.timer.stop()
        self.frames.clear()
        self.list_widget.clear()
        self.preview_lbl.setText("No frames loaded")
        self.generate_code()

    def select_frame(self, row: int):
        if 0 <= row < len(self.frames):
            self.current_idx = row
            self.show_preview_frame()

    def move_up(self):
        row = self.list_widget.currentRow()
        if row > 0:
            # Swap items in list and listbox
            self.frames[row], self.frames[row-1] = self.frames[row-1], self.frames[row]
            item = self.list_widget.takeItem(row)
            self.list_widget.insertItem(row-1, item)
            self.list_widget.setCurrentRow(row-1)
            self.generate_code()

    def move_down(self):
        row = self.list_widget.currentRow()
        if 0 <= row < len(self.frames) - 1:
            self.frames[row], self.frames[row+1] = self.frames[row+1], self.frames[row]
            item = self.list_widget.takeItem(row)
            self.list_widget.insertItem(row+1, item)
            self.list_widget.setCurrentRow(row+1)
            self.generate_code()

    def play(self):
        if self.frames:
            self.timer.start(self.delay_spin.value())

    def pause(self):
        self.timer.stop()

    def update_timer(self, val: int):
        if self.timer.isActive():
            self.timer.start(val)

    def next_frame(self):
        if not self.frames:
            return
        self.current_idx = (self.current_idx + 1) % len(self.frames)
        self.list_widget.setCurrentRow(self.current_idx)
        self.show_preview_frame()

    def show_preview_frame(self):
        if not self.frames or self.current_idx >= len(self.frames):
            return
        
        name, gray, binary = self.frames[self.current_idx]
        h, w = binary.shape[:2]
        
        # Format binary as Cyan visual display
        colored = np.zeros((h, w, 3), dtype=np.uint8)
        colored[binary == 255] = [0, 224, 255] # Cyan
        colored[binary == 0] = [5, 5, 5]
        
        qimg = QImage(colored.data, w, h, w * 3, QImage.Format_RGB888)
        pix = QPixmap.fromImage(qimg)
        self.preview_lbl.setPixmap(pix.scaled(self.preview_lbl.width(), self.preview_lbl.height(), Qt.KeepAspectRatio, Qt.FastTransformation))

    def generate_code(self):
        if not self.frames:
            self.codeGenerated.emit("// Load frames to generate animation code...")
            return

        from oled_bitmap_studio.processing.bitmap_generator import pack_bits
        
        code = []
        code.append("// ESP32 OLED Bitmap Studio Animation Code")
        code.append(f"// Frame Count: {len(self.frames)}")
        code.append(f"// Resolution: {self.target_width}x{self.target_height}")
        code.append("")

        frame_names = []
        for idx, (name, _, binary) in enumerate(self.frames):
            clean_name = os.path.splitext(name)[0].replace(" ", "_").replace("-", "_")
            frame_var = f"epd_frame_{clean_name}_{idx}"
            frame_names.append(frame_var)
            
            # Pack MSB first
            packed = pack_bits(binary, msb_first=True)
            
            code.append(f"const unsigned char {frame_var}[] PROGMEM = {{")
            row_bytes = (self.target_width + 7) // 8
            for r in range(self.target_height):
                row_str = "    "
                for b in range(row_bytes):
                    b_idx = r * row_bytes + b
                    row_str += f"0x{packed[b_idx]:02X}, "
                code.append(row_str)
            code.append("};\n")

        # Pointer array
        code.append("const unsigned char* const animation_frames[] PROGMEM = {")
        code.append("    " + ", ".join(frame_names))
        code.append("};\n")

        # Rendering loop code
        delay_ms = self.delay_spin.value()
        code.append(f"""// Put this setup and drawing logic in your main loop:
/*
void loop() {{
  for (int i = 0; i < {len(self.frames)}; i++) {{
    display.clearDisplay();
    display.drawBitmap(
      (SCREEN_WIDTH - {self.target_width}) / 2,   // Center horizontally
      (SCREEN_HEIGHT - {self.target_height}) / 2, // Center vertically
      (const unsigned char*)pgm_read_ptr(&(animation_frames[i])),
      {self.target_width},
      {self.target_height},
      SSD1306_WHITE
    );
    display.display();
    delay({delay_ms}); // Delay in milliseconds
  }}
}}
*/""")
        
        self.codeGenerated.emit("\n".join(code))
