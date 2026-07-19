DARK_THEME_STYLE = """
/* Global Stylesheet for ESP32 OLED Bitmap Studio */

QMainWindow {
    background-color: #121212;
}

/* Central Widget styling */
QWidget {
    color: #e0e0e0;
    font-family: 'Segoe UI', 'Inter', -apple-system, sans-serif;
    font-size: 13px;
}

/* Tooltips */
QToolTip {
    background-color: #1e1e1e;
    color: #ffffff;
    border: 1px solid #333333;
    border-radius: 4px;
    padding: 5px;
}

/* Dialogs */
QDialog {
    background-color: #1a1a1a;
    border: 1px solid #333333;
}

/* Sidebar & Panels */
QFrame#sidebar_frame {
    background-color: #1e1e1e;
    border-right: 1px solid #2d2d2d;
}

QFrame#right_sidebar_frame {
    background-color: #1e1e1e;
    border-left: 1px solid #2d2d2d;
}

/* Headers / Titles */
QLabel#section_title {
    font-weight: bold;
    font-size: 15px;
    color: #00ADB5; /* Accent Cyan */
    padding-bottom: 5px;
}

QLabel#panel_title {
    font-weight: bold;
    font-size: 16px;
    color: #ffffff;
    padding: 5px 0px;
}

/* Push Buttons */
QPushButton {
    background-color: #2b2b2b;
    border: 1px solid #3d3d3d;
    border-radius: 6px;
    color: #ffffff;
    padding: 6px 12px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #383838;
    border-color: #525252;
}

QPushButton:pressed {
    background-color: #1a1a1a;
    border-color: #00ADB5;
}

QPushButton:disabled {
    background-color: #1c1c1c;
    color: #5c5c5c;
    border-color: #262626;
}

/* Accent Action Buttons */
QPushButton#accent_btn {
    background-color: #00ADB5;
    color: #121212;
    border: none;
    font-weight: bold;
}

QPushButton#accent_btn:hover {
    background-color: #00c2cb;
}

QPushButton#accent_btn:pressed {
    background-color: #00969d;
}

/* Input Fields (Line Edit, Spin Box) */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #252526;
    border: 1px solid #3e3e42;
    border-radius: 4px;
    padding: 5px;
    color: #f1f1f1;
}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
    border: 1px solid #00ADB5;
}

QComboBox::drop-down {
    border: none;
    width: 20px;
}

QComboBox::down-arrow {
    image: url(no_image_needed_using_native); /* Qt handles default if empty or we can stylize */
}

/* Sliders */
QSlider::groove:horizontal {
    border: 1px solid #2d2d2d;
    height: 6px;
    background: #252526;
    margin: 2px 0;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #00ADB5;
    border: 1px solid #00adb5;
    width: 14px;
    height: 14px;
    margin: -4px 0;
    border-radius: 7px;
}

QSlider::handle:horizontal:hover {
    background: #00c2cb;
}

/* Checkboxes */
QCheckBox {
    spacing: 6px;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #3e3e42;
    border-radius: 3px;
    background-color: #252526;
}

QCheckBox::indicator:checked {
    background-color: #00ADB5;
    border-color: #00ADB5;
}

QCheckBox::indicator:hover {
    border-color: #525252;
}

/* Tabs */
QTabWidget::pane {
    border: 1px solid #2d2d2d;
    background-color: #1e1e1e;
}

QTabBar::tab {
    background-color: #181818;
    color: #8a8a8a;
    border: 1px solid #2d2d2d;
    border-bottom: none;
    padding: 8px 16px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}

QTabBar::tab:hover {
    background-color: #222222;
    color: #cccccc;
}

QTabBar::tab:selected {
    background-color: #1e1e1e;
    color: #ffffff;
    border-bottom: 2px solid #00ADB5;
}

/* Scrollbars */
QScrollBar:vertical {
    border: none;
    background: #121212;
    width: 10px;
    margin: 0px 0px 0px 0px;
}

QScrollBar::handle:vertical {
    background: #2d2d2d;
    min-height: 20px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #444444;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    border: none;
    background: #121212;
    height: 10px;
    margin: 0px 0px 0px 0px;
}

QScrollBar::handle:horizontal {
    background: #2d2d2d;
    min-width: 20px;
    border-radius: 5px;
}

QScrollBar::handle:horizontal:hover {
    background: #444444;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* List Widget */
QListWidget {
    background-color: #1a1a1a;
    border: 1px solid #2d2d2d;
    border-radius: 4px;
    padding: 5px;
}

QListWidget::item {
    padding: 8px;
    border-bottom: 1px solid #222222;
}

QListWidget::item:hover {
    background-color: #2b2b2b;
}

QListWidget::item:selected {
    background-color: #00ADB5;
    color: #121212;
    font-weight: bold;
}

/* Text Edit */
QTextEdit {
    background-color: #1e1e1e;
    border: 1px solid #2d2d2d;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 13px;
    color: #a9b7c6;
}

/* GroupBox styling */
QGroupBox {
    border: 1px solid #2d2d2d;
    border-radius: 6px;
    margin-top: 15px;
    font-weight: bold;
    padding: 10px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 5px;
    color: #00ADB5;
}

/* Splitter handle */
QSplitter::handle {
    background-color: #2d2d2d;
}
"""

LIGHT_THEME_STYLE = """
/* Optional Light Theme */
QMainWindow {
    background-color: #f5f5f5;
}

QWidget {
    color: #222222;
    font-family: 'Segoe UI', 'Inter', -apple-system, sans-serif;
    font-size: 13px;
}

QToolTip {
    background-color: #ffffff;
    color: #222222;
    border: 1px solid #cccccc;
    border-radius: 4px;
    padding: 5px;
}

QFrame#sidebar_frame {
    background-color: #ffffff;
    border-right: 1px solid #e0e0e0;
}

QFrame#right_sidebar_frame {
    background-color: #ffffff;
    border-left: 1px solid #e0e0e0;
}

QLabel#section_title {
    font-weight: bold;
    font-size: 15px;
    color: #005a70;
    padding-bottom: 5px;
}

QLabel#panel_title {
    font-weight: bold;
    font-size: 16px;
    color: #222222;
    padding: 5px 0px;
}

QPushButton {
    background-color: #e0e0e0;
    border: 1px solid #cccccc;
    border-radius: 6px;
    color: #222222;
    padding: 6px 12px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #d5d5d5;
    border-color: #b5b5b5;
}

QPushButton:pressed {
    background-color: #c5c5c5;
    border-color: #005a70;
}

QPushButton#accent_btn {
    background-color: #005a70;
    color: #ffffff;
    border: none;
    font-weight: bold;
}

QPushButton#accent_btn:hover {
    background-color: #00738f;
}

QPushButton#accent_btn:pressed {
    background-color: #004657;
}

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #ffffff;
    border: 1px solid #cccccc;
    border-radius: 4px;
    padding: 5px;
    color: #222222;
}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
    border: 1px solid #005a70;
}

QSlider::groove:horizontal {
    border: 1px solid #cccccc;
    height: 6px;
    background: #e0e0e0;
    margin: 2px 0;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #005a70;
    border: 1px solid #005a70;
    width: 14px;
    height: 14px;
    margin: -4px 0;
    border-radius: 7px;
}

QSlider::handle:horizontal:hover {
    background: #00738f;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #cccccc;
    border-radius: 3px;
    background-color: #ffffff;
}

QCheckBox::indicator:checked {
    background-color: #005a70;
    border-color: #005a70;
}

QTabWidget::pane {
    border: 1px solid #e0e0e0;
    background-color: #ffffff;
}

QTabBar::tab {
    background-color: #eaeaea;
    color: #555555;
    border: 1px solid #e0e0e0;
    border-bottom: none;
    padding: 8px 16px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}

QTabBar::tab:hover {
    background-color: #f0f0f0;
    color: #222222;
}

QTabBar::tab:selected {
    background-color: #ffffff;
    color: #000000;
    border-bottom: 2px solid #005a70;
}

QListWidget {
    background-color: #ffffff;
    border: 1px solid #cccccc;
    border-radius: 4px;
    color: #222222;
}

QListWidget::item {
    padding: 8px;
    border-bottom: 1px solid #eeeeee;
}

QListWidget::item:hover {
    background-color: #f0f0f0;
}

QListWidget::item:selected {
    background-color: #005a70;
    color: #ffffff;
    font-weight: bold;
}

QTextEdit {
    background-color: #ffffff;
    border: 1px solid #cccccc;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 13px;
    color: #222222;
}

QGroupBox {
    border: 1px solid #cccccc;
    border-radius: 6px;
    margin-top: 15px;
    font-weight: bold;
    padding: 10px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 5px;
    color: #005a70;
}

QSplitter::handle {
    background-color: #cccccc;
}
"""
