# ESP32 OLED Bitmap Studio

ESP32 OLED Bitmap Studio is a professional, high-performance desktop application built in Python and PySide6 (Qt) to convert any standard image format into pixel-perfect, monochrome, Arduino-compatible byte arrays. The generated arrays work directly with SSD1306 OLED displays using the popular Adafruit SSD1306/GFX libraries.

## Key Features

- **Monochrome Processing Pipeline**: Adjust Brightness, Contrast, Gamma, Sharpening, and Noise Reduction.
- **Aspect Ratio & Resize Modes**: Fit, Fill, Stretch, and Smart Portrait (face detection cropping via OpenCV Haar Cascade).
- **Dithering Algorithms**: Real-time preview of Floyd-Steinberg, Atkinson, Jarvis Judice Ninke, Ordered Bayer, Burkes, and Sierra algorithms.
- **Built-in Generators**: Text Generator (support for custom TTF font rendering), QR Code Generator, and preset System Icon Library.
- **Animation Timeline Creator**: Import multiple images as frames and export a sequence pointer array loop.
- **Batch Converter**: Parallel convert multiple images directly into a bundled ZIP containing C/C++ headers, XBM files, and PNG previews.
- **OLED Simulator & Pixel Inspector**: Interactive zoomable/pannable OLED screen drawing with a comparison split slider and magnification coordinates.
- **Exporting Options**: Generates `.h`, `.cpp`, `.xbm` (LSB-first standard), raw binary, hex dump, JSON metadata, and ready-to-run Arduino sketches.
- **Desktop Extras**: Professional dark/light theme, Undo/Redo stack, key bindings, and project save/load features.

---

## Installation & Setup

1. **Prerequisites**: Ensure Python 3.12 or newer is installed on your computer.
2. **Setup virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Run the Application**:
   ```bash
   python oled_bitmap_studio/app.py
   ```

---

## Running Unit Tests

Verify the correctness of the bit packing, scaling, and dithering algorithms by running:
```bash
pytest oled_bitmap_studio/tests/
```

---

## Compiling to a Standalone Executable (PyInstaller)

To bundle this application into a single executable that can be run on target platforms without installing Python:

### macOS / Linux
```bash
pyinstaller --noconsole --name "OLED_Bitmap_Studio" --clean oled_bitmap_studio/app.py
```

### Windows
```cmd
pyinstaller --noconsole --name "OLED_Bitmap_Studio" --clean --onefile oled_bitmap_studio/app.py
```

The compiled application will be located inside the `dist/` directory.

---

## Arduino Integration Guide

When exporting your bitmap as C/C++ files, select standard **MSB-first** format (selected by default for `display.drawBitmap()`). Add the generated `.h` and `.cpp` files to your Arduino project directory.

### Example Arduino Sketch

```cpp
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "image_bitmap.h" // Import your exported header file

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

void setup() {
  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  display.clearDisplay();

  // Draw bitmap centered
  display.drawBitmap(
    (SCREEN_WIDTH - 128) / 2,
    (SCREEN_HEIGHT - 64) / 2,
    epd_bitmap_image, // Variable name in exported header file
    128,
    64,
    SSD1306_WHITE
  );

  display.display();
}

void loop() {}
```
