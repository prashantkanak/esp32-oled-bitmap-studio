import sys
import os

# Ensure the root of oled_bitmap_studio is in system path for clean imports
sys.path.insert(0, os.path.abspath(os.path.dirname(os.path.dirname(__file__))))

from PySide6.QtWidgets import QApplication
from oled_bitmap_studio.ui.main_window import MainWindow

def main():
    # Fix high DPI scaling issues on modern monitors
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
    
    app = QApplication(sys.argv)
    app.setApplicationName("ESP32 OLED Bitmap Studio")
    app.setApplicationVersion("1.0.0")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
