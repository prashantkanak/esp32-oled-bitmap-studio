import sys
import os
import cv2
import numpy as np
from typing import List, Tuple, Dict, Any, Optional
from PIL import Image, ImageDraw, ImageFont

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QSpinBox, QSlider, QCheckBox, QPushButton, QTabWidget, QSplitter,
    QFileDialog, QMessageBox, QGroupBox, QListWidget, QListWidgetItem,
    QStatusBar, QScrollArea, QFrame, QInputDialog, QLineEdit
)
from PySide6.QtCore import Qt, QSize, Slot
from PySide6.QtGui import QAction, QKeySequence, QIcon

from oled_bitmap_studio.processing import (
    resize_image, apply_dithering, apply_image_controls, apply_threshold,
    estimate_oled_quality, pack_bits, generate_cpp_array, generate_arduino_example
)
from oled_bitmap_studio.widgets import (
    DragDropArea, OLEDPreviewWidget, DitheringCompareWidget, CodePreviewWidget,
    TextGeneratorWidget, QRGeneratorWidget, IconLibraryWidget, AnimationCreatorWidget,
    BatchConverterWidget, PixelInspectorWidget
)
from oled_bitmap_studio.export import (
    generate_header_file, generate_source_file, convert_to_xbm_string,
    generate_hex_dump, generate_json_metadata
)
from oled_bitmap_studio.ui.theme import DARK_THEME_STYLE, LIGHT_THEME_STYLE


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ESP32 OLED Bitmap Studio")
        self.resize(1280, 800)

        # Core State
        self.original_image_path: str = ""
        self.loaded_image: Optional[np.ndarray] = None  # Original BGR loaded image
        self.active_image: Optional[np.ndarray] = None  # Image currently fed into pipeline
        self.gray_processed: Optional[np.ndarray] = None # Intermediary grayscale image
        self.binary_processed: Optional[np.ndarray] = None # Final output binary image

        # Undo/Redo Stacks
        self.undo_stack: List[Dict[str, Any]] = []
        self.redo_stack: List[Dict[str, Any]] = []
        self.block_signals = False

        # Build UI
        self.init_ui()
        self.setup_menu()

        # Load default settings
        self.apply_theme(dark=True)
        self.on_preset_changed(0) # Default to 128x64 SSD1306
        self.push_state_to_undo()

        # Connect custom generators
        self.text_generator.imageGenerated.connect(self.load_generated_image)
        self.qr_generator.imageGenerated.connect(self.load_generated_image)
        self.icon_library.imageGenerated.connect(self.load_generated_image)

        # Sync dimensions changes to generators
        self.width_spin.valueChanged.connect(self.sync_target_dimensions_to_generators)
        self.height_spin.valueChanged.connect(self.sync_target_dimensions_to_generators)
        self.sync_target_dimensions_to_generators()

    def init_ui(self):
        # Central widget is split into Left, Center, and Right panels using QSplitter
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)

        main_splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(main_splitter)

        # =====================================================================
        # LEFT PANEL: Controls (Presets, Adjustments, Generators)
        # =====================================================================
        left_tab_widget = QTabWidget()
        left_tab_widget.setObjectName("sidebar_frame")
        
        # TAB 1: File & Presets
        file_preset_scroll = QScrollArea()
        file_preset_scroll.setWidgetResizable(True)
        file_preset_scroll.setFrameShape(QFrame.NoFrame)
        file_preset_widget = QWidget()
        file_preset_scroll.setWidget(file_preset_widget)
        file_preset_layout = QVBoxLayout(file_preset_widget)
        file_preset_layout.setSpacing(10)
        file_preset_layout.setAlignment(Qt.AlignTop)

        # Drag and Drop Area
        self.drag_drop_area = DragDropArea()
        self.drag_drop_area.fileSelected.connect(self.load_image)
        file_preset_layout.addWidget(self.drag_drop_area)

        # Open file button
        self.open_btn = QPushButton("📂 Open Local Image File")
        self.open_btn.clicked.connect(self.open_image_dialog)
        file_preset_layout.addWidget(self.open_btn)

        # OLED Presets
        preset_group = QGroupBox("OLED Display Settings")
        preset_layout = QVBoxLayout(preset_group)
        preset_layout.addWidget(QLabel("Display Preset:"))
        self.preset_combo = QComboBox()
        self.preset_combo.addItems([
            "128 × 64 SSD1306 (OLED)",
            "128 × 32 SSD1306 (OLED)",
            "64 × 48 OLED",
            "64 × 32 OLED",
            "96 × 16 OLED",
            "Custom Resolution..."
        ])
        self.preset_combo.currentIndexChanged.connect(self.on_preset_changed)
        preset_layout.addWidget(self.preset_combo)

        # Custom dimensions (visible/enabled if custom selected)
        dim_layout = QHBoxLayout()
        self.width_spin = QSpinBox()
        self.width_spin.setRange(8, 1024)
        self.width_spin.setValue(128)
        self.width_spin.valueChanged.connect(self.trigger_pipeline)
        
        self.height_spin = QSpinBox()
        self.height_spin.setRange(8, 1024)
        self.height_spin.setValue(64)
        self.height_spin.valueChanged.connect(self.trigger_pipeline)
        
        dim_layout.addWidget(QLabel("W:"))
        dim_layout.addWidget(self.width_spin)
        dim_layout.addWidget(QLabel("H:"))
        dim_layout.addWidget(self.height_spin)
        preset_layout.addLayout(dim_layout)
        
        file_preset_layout.addWidget(preset_group)

        # Scaling/Resizing Options
        resize_group = QGroupBox("Geometry & Rotation")
        resize_layout = QVBoxLayout(resize_group)
        
        resize_layout.addWidget(QLabel("Scale Mode:"))
        self.resize_combo = QComboBox()
        self.resize_combo.addItems(["Fit", "Fill", "Stretch", "Smart Portrait"])
        self.resize_combo.currentIndexChanged.connect(self.trigger_pipeline)
        resize_layout.addWidget(self.resize_combo)

        # Rotation
        resize_layout.addWidget(QLabel("Rotation:"))
        self.rotate_combo = QComboBox()
        self.rotate_combo.addItems(["0°", "90°", "180°", "270°"])
        self.rotate_combo.currentIndexChanged.connect(self.trigger_pipeline)
        resize_layout.addWidget(self.rotate_combo)

        # Mirror/Flip
        flip_layout = QHBoxLayout()
        self.mirror_h_cb = QCheckBox("Flip Horiz")
        self.mirror_h_cb.stateChanged.connect(self.trigger_pipeline)
        self.mirror_v_cb = QCheckBox("Flip Vert")
        self.mirror_v_cb.stateChanged.connect(self.trigger_pipeline)
        flip_layout.addWidget(self.mirror_h_cb)
        flip_layout.addWidget(self.mirror_v_cb)
        resize_layout.addLayout(flip_layout)

        file_preset_layout.addWidget(resize_group)

        # Text Overlay Group Box
        text_overlay_group = QGroupBox("Text Overlay")
        text_overlay_layout = QVBoxLayout(text_overlay_group)
        
        # Top Text Controls
        top_layout = QHBoxLayout()
        self.overlay_top_cb = QCheckBox("Top:")
        self.overlay_top_cb.stateChanged.connect(self.trigger_pipeline)
        self.overlay_top_text_input = QLineEdit("OLED STUDIO")
        self.overlay_top_text_input.textChanged.connect(self.trigger_pipeline)
        
        self.overlay_top_size_spin = QSpinBox()
        self.overlay_top_size_spin.setRange(6, 32)
        self.overlay_top_size_spin.setValue(10)
        self.overlay_top_size_spin.valueChanged.connect(self.trigger_pipeline)
        
        top_layout.addWidget(self.overlay_top_cb, 2)
        top_layout.addWidget(self.overlay_top_text_input, 5)
        top_layout.addWidget(QLabel("Sz:"))
        top_layout.addWidget(self.overlay_top_size_spin, 2)
        text_overlay_layout.addLayout(top_layout)
        
        # Bottom Text Controls
        bottom_layout = QHBoxLayout()
        self.overlay_bottom_cb = QCheckBox("Bottom:")
        self.overlay_bottom_cb.stateChanged.connect(self.trigger_pipeline)
        self.overlay_bottom_text_input = QLineEdit("ESP32 SSD1306")
        self.overlay_bottom_text_input.textChanged.connect(self.trigger_pipeline)
        
        self.overlay_bottom_size_spin = QSpinBox()
        self.overlay_bottom_size_spin.setRange(6, 32)
        self.overlay_bottom_size_spin.setValue(10)
        self.overlay_bottom_size_spin.valueChanged.connect(self.trigger_pipeline)
        
        bottom_layout.addWidget(self.overlay_bottom_cb, 2)
        bottom_layout.addWidget(self.overlay_bottom_text_input, 5)
        bottom_layout.addWidget(QLabel("Sz:"))
        bottom_layout.addWidget(self.overlay_bottom_size_spin, 2)
        text_overlay_layout.addLayout(bottom_layout)
        
        # Background Bar Option
        self.overlay_bg_bar_cb = QCheckBox("Solid Background Bar behind Text")
        self.overlay_bg_bar_cb.setChecked(True)
        self.overlay_bg_bar_cb.stateChanged.connect(self.trigger_pipeline)
        text_overlay_layout.addWidget(self.overlay_bg_bar_cb)
        
        file_preset_layout.addWidget(text_overlay_group)

        left_tab_widget.addTab(file_preset_scroll, "Presets")

        # TAB 2: Image Enhancements
        adjust_widget = QWidget()
        adjust_scroll = QScrollArea()
        adjust_scroll.setWidgetResizable(True)
        adjust_scroll.setFrameShape(QFrame.NoFrame)
        adjust_scroll.setWidget(adjust_widget)
        
        adjust_layout = QVBoxLayout(adjust_widget)
        adjust_layout.setSpacing(10)
        adjust_layout.setAlignment(Qt.AlignTop)

        # Brightness & Contrast
        adjust_layout.addWidget(QLabel("Brightness:"))
        self.brightness_slider = QSlider(Qt.Horizontal)
        self.brightness_slider.setRange(-100, 100)
        self.brightness_slider.setValue(0)
        self.brightness_slider.valueChanged.connect(self.trigger_pipeline)
        adjust_layout.addWidget(self.brightness_slider)

        adjust_layout.addWidget(QLabel("Contrast:"))
        self.contrast_slider = QSlider(Qt.Horizontal)
        self.contrast_slider.setRange(-100, 100)
        self.contrast_slider.setValue(0)
        self.contrast_slider.valueChanged.connect(self.trigger_pipeline)
        adjust_layout.addWidget(self.contrast_slider)

        # Gamma
        adjust_layout.addWidget(QLabel("Gamma:"))
        self.gamma_slider = QSlider(Qt.Horizontal)
        self.gamma_slider.setRange(1, 30) # mapped to 0.1 - 3.0
        self.gamma_slider.setValue(10) # 1.0 default
        self.gamma_slider.valueChanged.connect(self.trigger_pipeline)
        adjust_layout.addWidget(self.gamma_slider)

        # Sharpness
        adjust_layout.addWidget(QLabel("Sharpening:"))
        self.sharpness_slider = QSlider(Qt.Horizontal)
        self.sharpness_slider.setRange(0, 10)
        self.sharpness_slider.setValue(0)
        self.sharpness_slider.valueChanged.connect(self.trigger_pipeline)
        adjust_layout.addWidget(self.sharpness_slider)

        # Noise Reduction
        adjust_layout.addWidget(QLabel("Noise Reduction:"))
        self.noise_slider = QSlider(Qt.Horizontal)
        self.noise_slider.setRange(0, 10)
        self.noise_slider.setValue(0)
        self.noise_slider.valueChanged.connect(self.trigger_pipeline)
        adjust_layout.addWidget(self.noise_slider)

        # Quick enhancements checkboxes
        opt_group = QGroupBox("Enhancements")
        opt_layout = QVBoxLayout(opt_group)
        
        self.auto_contrast_cb = QCheckBox("Auto Contrast")
        self.auto_contrast_cb.stateChanged.connect(self.trigger_pipeline)
        opt_layout.addWidget(self.auto_contrast_cb)

        self.auto_levels_cb = QCheckBox("Auto Levels")
        self.auto_levels_cb.stateChanged.connect(self.trigger_pipeline)
        opt_layout.addWidget(self.auto_levels_cb)

        self.hist_equal_cb = QCheckBox("Histogram Equalization")
        self.hist_equal_cb.stateChanged.connect(self.trigger_pipeline)
        opt_layout.addWidget(self.hist_equal_cb)

        adjust_layout.addWidget(opt_group)
        left_tab_widget.addTab(adjust_scroll, "Adjust")

        # TAB 3: Dithering & Threshold
        binarize_widget = QWidget()
        binarize_layout = QVBoxLayout(binarize_widget)
        binarize_layout.setSpacing(10)
        binarize_layout.setAlignment(Qt.AlignTop)

        # Threshold slider
        binarize_layout.addWidget(QLabel("Binary Cutoff Threshold:"))
        self.threshold_slider = QSlider(Qt.Horizontal)
        self.threshold_slider.setRange(0, 255)
        self.threshold_slider.setValue(127)
        self.threshold_slider.valueChanged.connect(self.trigger_pipeline)
        binarize_layout.addWidget(self.threshold_slider)

        self.adaptive_thresh_cb = QCheckBox("Adaptive Thresholding")
        self.adaptive_thresh_cb.stateChanged.connect(self.trigger_pipeline)
        binarize_layout.addWidget(self.adaptive_thresh_cb)

        # Invert Colors
        self.invert_cb = QCheckBox("Invert Output Colors")
        self.invert_cb.stateChanged.connect(self.trigger_pipeline)
        binarize_layout.addWidget(self.invert_cb)

        # Dithering selector
        binarize_layout.addWidget(QLabel("Dithering Algorithm:"))
        self.dither_combo = QComboBox()
        self.dither_combo.addItems([
            "None (Threshold)",
            "Floyd-Steinberg",
            "Atkinson",
            "Ordered Bayer",
            "Jarvis Judice Ninke",
            "Burkes",
            "Sierra"
        ])
        self.dither_combo.currentIndexChanged.connect(self.trigger_pipeline)
        binarize_layout.addWidget(self.dither_combo)

        left_tab_widget.addTab(binarize_widget, "Binarize")

        # TAB 4: Generators
        generator_tab = QTabWidget()
        
        self.text_generator = TextGeneratorWidget()
        self.qr_generator = QRGeneratorWidget()
        self.icon_library = IconLibraryWidget()

        generator_tab.addTab(self.text_generator, "Text")
        generator_tab.addTab(self.qr_generator, "QR")
        generator_tab.addTab(self.icon_library, "Icons")
        
        left_tab_widget.addTab(generator_tab, "Generator")

        main_splitter.addWidget(left_tab_widget)

        # =====================================================================
        # CENTER PANEL: Previews & Creators
        # =====================================================================
        center_tab_widget = QTabWidget()

        # Tab 1: Live OLED Preview
        preview_container = QWidget()
        preview_container_layout = QVBoxLayout(preview_container)
        preview_container_layout.setContentsMargins(5, 5, 5, 5)

        # Preview Toolbar
        preview_toolbar = QHBoxLayout()
        self.zoom_combo = QComboBox()
        self.zoom_combo.addItems(["100%", "200%", "400%", "800%", "1600%", "3200%"])
        self.zoom_combo.setCurrentIndex(2) # 400%
        self.zoom_combo.currentIndexChanged.connect(self.on_zoom_changed)
        preview_toolbar.addWidget(QLabel("Zoom:"))
        preview_toolbar.addWidget(self.zoom_combo)

        # Color simulation selector
        self.color_combo = QComboBox()
        self.color_combo.addItems(["Cyan Glow", "White", "Blue", "Yellow-Blue"])
        self.color_combo.currentIndexChanged.connect(self.on_color_theme_changed)
        preview_toolbar.addWidget(QLabel("Color Preset:"))
        preview_toolbar.addWidget(self.color_combo)

        self.grid_cb = QCheckBox("Pixel Grid")
        self.grid_cb.setChecked(True)
        self.grid_cb.stateChanged.connect(lambda state: self.oled_preview.toggle_grid(bool(state)))
        preview_toolbar.addWidget(self.grid_cb)

        self.compare_cb = QCheckBox("Before/After Split")
        self.compare_cb.stateChanged.connect(lambda state: self.oled_preview.set_before_after(bool(state)))
        preview_toolbar.addWidget(self.compare_cb)

        self.reset_btn = QPushButton("Reset View")
        self.reset_btn.clicked.connect(lambda: self.oled_preview.reset_view())
        preview_toolbar.addWidget(self.reset_btn)
        preview_toolbar.addStretch()

        preview_container_layout.addLayout(preview_toolbar)

        # OLED Preview Canvas
        self.oled_preview = OLEDPreviewWidget()
        self.oled_preview.pixelHovered.connect(self.on_pixel_inspected)
        preview_container_layout.addWidget(self.oled_preview)

        center_tab_widget.addTab(preview_container, "OLED Live Preview")

        # Tab 2: Dithering live grid comparison
        self.compare_widget = DitheringCompareWidget()
        center_tab_widget.addTab(self.compare_widget, "Dithering Compare")

        # Tab 3: Animation Creator
        self.animation_creator = AnimationCreatorWidget()
        self.animation_creator.codeGenerated.connect(self.load_animation_code)
        center_tab_widget.addTab(self.animation_creator, "Animation Creator")

        # Tab 4: Batch Converter
        self.batch_converter = BatchConverterWidget()
        center_tab_widget.addTab(self.batch_converter, "Batch Converter")

        main_splitter.addWidget(center_tab_widget)

        # =====================================================================
        # RIGHT PANEL: Live Code, Pixel Inspector & History
        # =====================================================================
        right_tab_widget = QTabWidget()
        right_tab_widget.setObjectName("right_sidebar_frame")

        # Tab 1: Live C Code
        self.code_preview = CodePreviewWidget()
        right_tab_widget.addTab(self.code_preview, "C/C++ Code")

        # Tab 2: Pixel Inspector
        self.pixel_inspector = PixelInspectorWidget()
        right_tab_widget.addTab(self.pixel_inspector, "Inspector")

        # Tab 3: Undo/Redo History
        history_widget = QWidget()
        history_layout = QVBoxLayout(history_widget)
        self.history_list = QListWidget()
        self.history_list.itemClicked.connect(self.on_history_item_clicked)
        history_layout.addWidget(self.history_list)
        right_tab_widget.addTab(history_widget, "History")

        main_splitter.addWidget(right_tab_widget)

        # Set sizes (400px Left, 600px Center, 280px Right)
        main_splitter.setSizes([350, 600, 330])

        # Bottom Bar: Status Info & Export Buttons
        bottom_widget = QWidget()
        bottom_layout = QHBoxLayout(bottom_widget)
        bottom_layout.setContentsMargins(5, 5, 5, 5)

        self.stats_label = QLabel("Dimensions: 128x64 | Memory: - Bytes | Quality Score: -")
        self.stats_label.setStyleSheet("font-weight: 500;")
        bottom_layout.addWidget(self.stats_label)

        self.warning_label = QLabel("")
        self.warning_label.setStyleSheet("color: #FF5E5E; font-weight: bold;")
        bottom_layout.addWidget(self.warning_label)
        bottom_layout.addStretch()

        self.export_cpp_btn = QPushButton("💾 Export .h/.cpp")
        self.export_cpp_btn.clicked.connect(self.export_cpp_files)
        bottom_layout.addWidget(self.export_cpp_btn)

        self.export_xbm_btn = QPushButton("💾 Export XBM")
        self.export_xbm_btn.clicked.connect(self.export_xbm_file)
        bottom_layout.addWidget(self.export_xbm_btn)

        self.export_bin_btn = QPushButton("💾 Export Bin")
        self.export_bin_btn.clicked.connect(self.export_binary_file)
        bottom_layout.addWidget(self.export_bin_btn)

        self.export_png_btn = QPushButton("📸 Save Preview PNG")
        self.export_png_btn.clicked.connect(self.export_png_preview)
        bottom_layout.addWidget(self.export_png_btn)

        main_layout.addWidget(bottom_widget)

        # Status Bar
        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Ready.")

    def setup_menu(self):
        menubar = self.menuBar()

        # File Menu
        file_menu = menubar.addMenu("&File")
        
        open_action = QAction("&Open Image...", self)
        open_action.setShortcut(QKeySequence.Open)
        open_action.triggered.connect(self.open_image_dialog)
        file_menu.addAction(open_action)
        
        save_proj_action = QAction("&Save Project Settings...", self)
        save_proj_action.setShortcut(QKeySequence.Save)
        save_proj_action.triggered.connect(self.save_project_settings)
        file_menu.addAction(save_proj_action)

        load_proj_action = QAction("&Load Project Settings...", self)
        load_proj_action.triggered.connect(self.load_project_settings)
        file_menu.addAction(load_proj_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("&Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Edit Menu (Undo/Redo)
        edit_menu = menubar.addMenu("&Edit")
        
        self.undo_action = QAction("&Undo", self)
        self.undo_action.setShortcut(QKeySequence.Undo)
        self.undo_action.triggered.connect(self.undo)
        edit_menu.addAction(self.undo_action)

        self.redo_action = QAction("&Redo", self)
        self.redo_action.setShortcut(QKeySequence.Redo)
        self.redo_action.triggered.connect(self.redo)
        edit_menu.addAction(self.redo_action)

        # View Menu (Themes)
        view_menu = menubar.addMenu("&View")
        
        dark_theme_action = QAction("&Dark Theme", self)
        dark_theme_action.triggered.connect(lambda: self.apply_theme(dark=True))
        view_menu.addAction(dark_theme_action)

        light_theme_action = QAction("&Light Theme", self)
        light_theme_action.triggered.connect(lambda: self.apply_theme(dark=False))
        view_menu.addAction(light_theme_action)

    def apply_theme(self, dark: bool = True):
        if dark:
            self.setStyleSheet(DARK_THEME_STYLE)
        else:
            self.setStyleSheet(LIGHT_THEME_STYLE)

    def on_preset_changed(self, index: int):
        # Check if custom selected
        custom = (index == 5)
        self.width_spin.setEnabled(custom)
        self.height_spin.setEnabled(custom)

        preset_sizes = [
            (128, 64), # 128x64 SSD1306
            (128, 32), # 128x32 SSD1306
            (64, 48),  # 64x48
            (64, 32),  # 64x32
            (96, 16),  # 96x16
        ]

        if not custom:
            w, h = preset_sizes[index]
            self.block_signals = True
            self.width_spin.setValue(w)
            self.height_spin.setValue(h)
            self.block_signals = False
        
        self.trigger_pipeline()

    def sync_target_dimensions_to_generators(self):
        w = self.width_spin.value()
        h = self.height_spin.value()
        self.text_generator.update_target_dimensions(w, h)
        self.qr_generator.update_target_dimensions(w, h)
        self.icon_library.update_target_dimensions(w, h)
        self.animation_creator.update_target_dimensions(w, h)

    def on_zoom_changed(self, index: int):
        zoom_factors = [1.0, 2.0, 4.0, 8.0, 16.0, 32.0]
        self.oled_preview.set_zoom(zoom_factors[index])

    def on_color_theme_changed(self, index: int):
        themes = ["Cyan", "White", "Blue", "Yellow-Blue"]
        self.oled_preview.set_pixel_color(themes[index])

    def open_image_dialog(self):
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Open Image File",
            "",
            "Image Files (*.png *.jpg *.jpeg *.bmp *.webp *.tiff);;All Files (*)"
        )
        if filename:
            self.load_image(filename)

    def load_image(self, filepath: str):
        if not os.path.exists(filepath):
            return
        
        self.original_image_path = filepath
        img = cv2.imread(filepath)
        if img is not None:
            self.loaded_image = img
            self.active_image = img.copy()
            self.push_state_to_undo()
            self.trigger_pipeline()
            self.statusBar().showMessage(f"Loaded image: {os.path.basename(filepath)}")

    def load_generated_image(self, img_np: np.ndarray):
        """Loads a programmatically generated image from text/QR/icon library."""
        if img_np is not None:
            self.loaded_image = img_np
            self.active_image = img_np.copy()
            self.push_state_to_undo()
            self.trigger_pipeline()
            self.statusBar().showMessage("Loaded programmatically generated image source.")

    def get_overlay_font(self, size: int):
        font_names = [
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Cache/Arial.ttf",
            "C:\\Windows\\Fonts\\arial.ttf",
            "C:\\Windows\\Fonts\\consolas.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "arial.ttf",
            "Arial.ttf",
            "DejaVuSans.ttf"
        ]
        for font_path in font_names:
            try:
                return ImageFont.truetype(font_path, size)
            except Exception:
                continue
        return ImageFont.load_default()

    # =====================================================================
    # PROCESSING PIPELINE CORE ENGINE
    # =====================================================================
    def trigger_pipeline(self):
        if self.block_signals:
            return
            
        if self.active_image is None:
            return

        w = self.width_spin.value()
        h = self.height_spin.value()
        scale_mode = self.resize_combo.currentText()
        rotation_mode = self.rotate_combo.currentText()
        flip_h = self.mirror_h_cb.isChecked()
        flip_v = self.mirror_v_cb.isChecked()

        # Image operations (sliders & enhancements)
        brightness = self.brightness_slider.value()
        contrast = self.contrast_slider.value()
        gamma = self.gamma_slider.value() / 10.0 # scale slider range 1-30 to 0.1-3.0
        sharpness = self.sharpness_slider.value()
        noise = self.noise_slider.value()
        
        auto_contrast = self.auto_contrast_cb.isChecked()
        auto_levels = self.auto_levels_cb.isChecked()
        hist_equal = self.hist_equal_cb.isChecked()

        # Binarization
        threshold_val = self.threshold_slider.value()
        adaptive = self.adaptive_thresh_cb.isChecked()
        invert = self.invert_cb.isChecked()
        dither_algo = self.dither_combo.currentText()

        # 1. Geometry transforms (Rotate / Flip on active_image source)
        img_transformed = self.active_image.copy()
        
        if rotation_mode == "90°":
            img_transformed = cv2.rotate(img_transformed, cv2.ROTATE_90_CLOCKWISE)
        elif rotation_mode == "180°":
            img_transformed = cv2.rotate(img_transformed, cv2.ROTATE_180)
        elif rotation_mode == "270°":
            img_transformed = cv2.rotate(img_transformed, cv2.ROTATE_90_COUNTERCLOCKWISE)

        if flip_h and flip_v:
            img_transformed = cv2.flip(img_transformed, -1)
        elif flip_h:
            img_transformed = cv2.flip(img_transformed, 1)
        elif flip_v:
            img_transformed = cv2.flip(img_transformed, 0)

        # 2. Scaling (Fit, Fill, Stretch, Smart Portrait)
        # Using a fresh FaceDetector or caching if needed
        resized = resize_image(img_transformed, (w, h), mode=scale_mode)

        # Text Overlay on Resized Image (Top & Bottom Support)
        has_top = hasattr(self, 'overlay_top_cb') and self.overlay_top_cb.isChecked() and self.overlay_top_text_input.text()
        has_bottom = hasattr(self, 'overlay_bottom_cb') and self.overlay_bottom_cb.isChecked() and self.overlay_bottom_text_input.text()

        if has_top or has_bottom:
            # Convert BGR NumPy array to PIL RGB Image
            pil_img = Image.fromarray(cv2.cvtColor(resized, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(pil_img)

            # Draw Top Text if enabled
            if has_top:
                font = self.get_overlay_font(self.overlay_top_size_spin.value())
                text = self.overlay_top_text_input.text()
                try:
                    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
                    tw = right - left
                    th = bottom - top
                except AttributeError:
                    tw, th = draw.textsize(text, font=font)
                
                tx = (w - tw) // 2
                ty = 2
                
                if self.overlay_bg_bar_cb.isChecked():
                    pad_y = 1
                    pad_x = 3
                    draw.rectangle([max(0, tx - pad_x), max(0, ty - pad_y), min(w, tx + tw + pad_x), min(h, ty + th + pad_y)], fill=(0, 0, 0))
                
                draw.text((tx, ty), text, font=font, fill=(255, 255, 255))

            # Draw Bottom Text if enabled
            if has_bottom:
                font = self.get_overlay_font(self.overlay_bottom_size_spin.value())
                text = self.overlay_bottom_text_input.text()
                try:
                    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
                    tw = right - left
                    th = bottom - top
                except AttributeError:
                    tw, th = draw.textsize(text, font=font)
                
                tx = (w - tw) // 2
                ty = h - th - 4
                
                if self.overlay_bg_bar_cb.isChecked():
                    pad_y = 1
                    pad_x = 3
                    draw.rectangle([max(0, tx - pad_x), max(0, ty - pad_y), min(w, tx + tw + pad_x), min(h, ty + th + pad_y)], fill=(0, 0, 0))
                
                draw.text((tx, ty), text, font=font, fill=(255, 255, 255))

            # Convert back to NumPy BGR
            resized = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

        # 3. Grayscale conversion + enhancements
        self.gray_processed = apply_image_controls(
            resized,
            brightness=brightness,
            contrast=contrast,
            gamma=gamma,
            sharpness=sharpness,
            noise_reduction=noise,
            auto_contrast=auto_contrast,
            auto_levels=auto_levels,
            hist_equalization=hist_equal
        )

        # 4. Binary conversion (Thresholding or Dithering)
        if dither_algo == "None" or dither_algo == "Threshold":
            self.binary_processed = apply_threshold(
                self.gray_processed,
                threshold_value=threshold_val,
                invert=invert,
                adaptive=adaptive
            )
        else:
            # Error diffusion dithering
            self.binary_processed = apply_dithering(
                self.gray_processed,
                algorithm=dither_algo,
                threshold_val=threshold_val
            )
            if invert:
                self.binary_processed = cv2.bitwise_not(self.binary_processed)

        # 5. Update UI Preview Widget
        self.oled_preview.set_images(self.gray_processed, self.binary_processed)

        # 6. Update side-by-side comparison tab
        self.compare_widget.update_comparison(self.gray_processed, threshold_val)

        # 7. Quality Analysis & Warnings
        quality_score, analysis = estimate_oled_quality(self.gray_processed, self.binary_processed)
        
        # Display Stats & Warnings
        row_bytes = (w + 7) // 8
        array_size = row_bytes * h
        on_pixel_percent = int(analysis.get("on_pixel_ratio", 0) * 100)
        
        self.stats_label.setText(
            f"Dimensions: {w}x{h} px | Array Size: {array_size} Bytes | "
            f"Quality Score: {quality_score}/100 | Active Pixels: {on_pixel_percent}%"
        )
        
        warnings = analysis.get("warnings", [])
        if warnings:
            # Show first warning in visual status bar
            self.warning_label.setText(f"⚠ {warnings[0]}")
            # Suggest adjustments in tooltip
            sugg_text = "\n".join(f"- {k.capitalize()}: {v}" for k, v in analysis.get("suggestions", {}).items())
            self.warning_label.setToolTip(f"Warnings:\n" + "\n".join(warnings) + f"\n\nSuggestions:\n{sugg_text}")
        else:
            self.warning_label.setText("")
            self.warning_label.setToolTip("")

        # 8. Update Live Code View
        # Generate C array name based on loaded image filename or custom name
        array_name = "imageBitmap"
        
        packed_bytes = pack_bits(self.binary_processed, msb_first=True)
        cpp_code = generate_cpp_array(packed_bytes, array_name, w, h, msb_first=True)
        self.code_preview.set_code(cpp_code)

        # 9. Sync parameters to Batch Converter settings
        self.batch_converter.update_settings(
            w, h, scale_mode, brightness, contrast, gamma, sharpness, noise,
            threshold_val, dither_algo, invert
        )

        # Sync inspection coordinate if hovered
        self.on_pixel_inspected(0, 0, False)

    @Slot(int, int, bool)
    def on_pixel_inspected(self, x: int, y: int, is_on: bool):
        self.pixel_inspector.update_pixel(
            x, y, is_on,
            self.binary_processed,
            msb_first=True
        )

    def load_animation_code(self, code_text: str):
        """Loads generated animation code directly into the code viewer tab."""
        self.code_preview.set_code(code_text)

    # =====================================================================
    # UNDO / REDO / STATE SYSTEM
    # =====================================================================
    def get_state_snapshot(self) -> Dict[str, Any]:
        return {
            "image_path": self.original_image_path,
            "width": self.width_spin.value(),
            "height": self.height_spin.value(),
            "preset_idx": self.preset_combo.currentIndex(),
            "resize_mode": self.resize_combo.currentText(),
            "rotate_mode": self.rotate_combo.currentText(),
            "flip_h": self.mirror_h_cb.isChecked(),
            "flip_v": self.mirror_v_cb.isChecked(),
            "brightness": self.brightness_slider.value(),
            "contrast": self.contrast_slider.value(),
            "gamma": self.gamma_slider.value(),
            "sharpness": self.sharpness_slider.value(),
            "noise": self.noise_slider.value(),
            "auto_contrast": self.auto_contrast_cb.isChecked(),
            "auto_levels": self.auto_levels_cb.isChecked(),
            "hist_equal": self.hist_equal_cb.isChecked(),
            "threshold": self.threshold_slider.value(),
            "adaptive": self.adaptive_thresh_cb.isChecked(),
            "invert": self.invert_cb.isChecked(),
            "dither": self.dither_combo.currentText(),
            "overlay_top_enabled": self.overlay_top_cb.isChecked(),
            "overlay_top_text": self.overlay_top_text_input.text(),
            "overlay_top_size": self.overlay_top_size_spin.value(),
            "overlay_bottom_enabled": self.overlay_bottom_cb.isChecked(),
            "overlay_bottom_text": self.overlay_bottom_text_input.text(),
            "overlay_bottom_size": self.overlay_bottom_size_spin.value(),
            "overlay_bg_bar": self.overlay_bg_bar_cb.isChecked()
        }

    def push_state_to_undo(self):
        state = self.get_state_snapshot()
        
        # Don't add duplicate back-to-back entries
        if self.undo_stack and self.undo_stack[-1] == state:
            return
            
        self.undo_stack.append(state)
        # Limit stack size to 50
        if len(self.undo_stack) > 50:
            self.undo_stack.pop(0)
            
        self.redo_stack.clear()
        self.update_history_list()

    def restore_state(self, state: Dict[str, Any]):
        self.block_signals = True
        
        # Re-load image if path changed
        if state["image_path"] != self.original_image_path:
            self.original_image_path = state["image_path"]
            if os.path.exists(self.original_image_path):
                img = cv2.imread(self.original_image_path)
                if img is not None:
                    self.loaded_image = img
                    self.active_image = img.copy()

        self.width_spin.setValue(state["width"])
        self.height_spin.setValue(state["height"])
        self.preset_combo.setCurrentIndex(state["preset_idx"])
        self.resize_combo.setCurrentText(state["resize_mode"])
        self.rotate_combo.setCurrentText(state["rotate_mode"])
        self.mirror_h_cb.setChecked(state["flip_h"])
        self.mirror_v_cb.setChecked(state["flip_v"])
        self.brightness_slider.setValue(state["brightness"])
        self.contrast_slider.setValue(state["contrast"])
        self.gamma_slider.setValue(state["gamma"])
        self.sharpness_slider.setValue(state["sharpness"])
        self.noise_slider.setValue(state["noise"])
        self.auto_contrast_cb.setChecked(state["auto_contrast"])
        self.auto_levels_cb.setChecked(state["auto_levels"])
        self.hist_equal_cb.setChecked(state["hist_equal"])
        self.threshold_slider.setValue(state["threshold"])
        self.adaptive_thresh_cb.setChecked(state["adaptive"])
        self.invert_cb.setChecked(state["invert"])
        self.dither_combo.setCurrentText(state["dither"])
        self.overlay_top_cb.setChecked(state.get("overlay_top_enabled", False))
        self.overlay_top_text_input.setText(state.get("overlay_top_text", "OLED STUDIO"))
        self.overlay_top_size_spin.setValue(state.get("overlay_top_size", 10))
        self.overlay_bottom_cb.setChecked(state.get("overlay_bottom_enabled", False))
        self.overlay_bottom_text_input.setText(state.get("overlay_bottom_text", "ESP32 SSD1306"))
        self.overlay_bottom_size_spin.setValue(state.get("overlay_bottom_size", 10))
        self.overlay_bg_bar_cb.setChecked(state.get("overlay_bg_bar", True))
        
        self.block_signals = False
        self.trigger_pipeline()
        self.update_history_list()

    def undo(self):
        if len(self.undo_stack) > 1:
            # Pop current state to redo
            current = self.undo_stack.pop()
            self.redo_stack.append(current)
            # Restore previous
            prev = self.undo_stack[-1]
            self.restore_state(prev)
            self.statusBar().showMessage("Undo performed.")

    def redo(self):
        if self.redo_stack:
            state = self.redo_stack.pop()
            self.undo_stack.append(state)
            self.restore_state(state)
            self.statusBar().showMessage("Redo performed.")

    def update_history_list(self):
        self.history_list.blockSignals(True)
        self.history_list.clear()
        
        # Draw undo history items
        for idx, state in enumerate(self.undo_stack):
            desc = f"Change {state['dither']} / Res: {state['width']}x{state['height']}"
            item = QListWidgetItem(desc)
            if idx == len(self.undo_stack) - 1:
                item.setBackground(Qt.darkCyan)
                item.setForeground(Qt.black)
            self.history_list.addItem(item)
            
        self.history_list.blockSignals(False)

    def on_history_item_clicked(self, item):
        row = self.history_list.row(item)
        if 0 <= row < len(self.undo_stack):
            target_state = self.undo_stack[row]
            self.restore_state(target_state)

    # Save/Load Project settings
    def save_project_settings(self):
        filename, _ = QFileDialog.getSaveFileName(
            self, "Save Project Settings", "project.json", "JSON Files (*.json)"
        )
        if filename:
            try:
                state = self.get_state_snapshot()
                import json
                with open(filename, 'w') as f:
                    json.dump(state, f, indent=4)
                QMessageBox.information(self, "Success", "Project settings saved successfully!")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not save project: {str(e)}")

    def load_project_settings(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Load Project Settings", "", "JSON Files (*.json)"
        )
        if filename:
            try:
                import json
                with open(filename, 'r') as f:
                    state = json.load(f)
                self.restore_state(state)
                self.undo_stack = [state]
                self.redo_stack.clear()
                self.update_history_list()
                QMessageBox.information(self, "Success", "Project settings loaded!")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Could not load project: {str(e)}")

    # =====================================================================
    # EXPORTING METHODS
    # =====================================================================
    def export_cpp_files(self):
        if self.binary_processed is None:
            return
        
        w = self.width_spin.value()
        h = self.height_spin.value()
        packed_bytes = pack_bits(self.binary_processed, msb_first=True)

        # Prompt for variable name
        var_name, ok = QInputDialog.getText(self, "Export Variable Name", "Enter C++ variable name:", QLineEdit.Normal, "imageBitmap")
        if not ok or not var_name:
            return
            
        clean_var_name = var_name.replace(" ", "_").replace("-", "_")

        folder = QFileDialog.getExistingDirectory(self, "Select Output Directory to Export C++")
        if folder:
            try:
                header_path = os.path.join(folder, f"{clean_var_name}.h")
                source_path = os.path.join(folder, f"{clean_var_name}.cpp")
                main_cpp_path = os.path.join(folder, "main.cpp")

                # Generate code string
                h_code = generate_header_file(clean_var_name)
                cpp_code = generate_source_file(clean_var_name, w, h, packed_bytes, msb_first=True)
                main_code = generate_arduino_example(clean_var_name, w, h)

                with open(header_path, 'w', encoding='utf-8') as f:
                    f.write(h_code)
                with open(source_path, 'w', encoding='utf-8') as f:
                    f.write(cpp_code)
                with open(main_cpp_path, 'w', encoding='utf-8') as f:
                    f.write(main_code)

                QMessageBox.information(
                    self,
                    "Export Success",
                    f"C++ files exported successfully:\n- {header_path}\n- {source_path}\n- {main_cpp_path}"
                )
            except Exception as e:
                QMessageBox.critical(self, "Export Error", f"Failed to save files: {str(e)}")

    def export_xbm_file(self):
        if self.binary_processed is None:
            return

        filename_base = "image"
        if self.original_image_path:
            filename_base = os.path.splitext(os.path.basename(self.original_image_path))[0]
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Save XBM Image", f"{filename_base.lower()}.xbm", "XBM Files (*.xbm)"
        )
        if filename:
            try:
                w = self.width_spin.value()
                h = self.height_spin.value()
                # Standard XBM is packed LSB-first
                packed_bytes = pack_bits(self.binary_processed, msb_first=False)
                
                # Make safe filename name
                name_ref = os.path.splitext(os.path.basename(filename))[0]
                xbm_str = convert_to_xbm_string(packed_bytes, name_ref, w, h)

                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(xbm_str)

                QMessageBox.information(self, "Export Success", f"XBM File saved successfully:\n{filename}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", f"Failed to save XBM: {str(e)}")

    def export_binary_file(self):
        if self.binary_processed is None:
            return

        filename_base = "image"
        if self.original_image_path:
            filename_base = os.path.splitext(os.path.basename(self.original_image_path))[0]

        filename, _ = QFileDialog.getSaveFileName(
            self, "Save Raw Binary File", f"{filename_base.lower()}.bin", "Binary Files (*.bin);;All Files (*)"
        )
        if filename:
            try:
                packed_bytes = pack_bits(self.binary_processed, msb_first=True)
                with open(filename, 'wb') as f:
                    f.write(packed_bytes)
                QMessageBox.information(self, "Export Success", f"Raw Binary File saved:\n{filename}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", f"Failed to save binary: {str(e)}")

    def export_png_preview(self):
        if self.binary_processed is None:
            return

        filename_base = "image"
        if self.original_image_path:
            filename_base = os.path.splitext(os.path.basename(self.original_image_path))[0]

        filename, _ = QFileDialog.getSaveFileName(
            self, "Save PNG Preview", f"preview_{filename_base.lower()}.png", "PNG Files (*.png)"
        )
        if filename:
            try:
                h, w = self.binary_processed.shape[:2]
                # Re-create visual representation matching selected theme colors
                visual_img = np.zeros((h, w, 3), dtype=np.uint8)
                color = self.oled_preview.pixel_color
                
                visual_img[self.binary_processed == 255] = [color.blue(), color.green(), color.red()]
                visual_img[self.binary_processed == 0] = [5, 5, 5]

                # Upscale by nearest neighbor to preserve clean retro pixel look (e.g. scale up by 8x)
                scale_factor = 4
                visual_img_scaled = cv2.resize(visual_img, (w * scale_factor, h * scale_factor), interpolation=cv2.INTER_NEAREST)

                cv2.imwrite(filename, visual_img_scaled)
                QMessageBox.information(self, "Export Success", f"PNG Preview image saved:\n{filename}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", f"Failed to save PNG: {str(e)}")

    # Keyboard shortcut handling overrides
    def keyPressEvent(self, event):
        if event.modifiers() & Qt.ControlModifier:
            if event.key() == Qt.Key_Z:
                self.undo()
                event.accept()
            elif event.key() == Qt.Key_Y:
                self.redo()
                event.accept()
        super().keyPressEvent(event)
