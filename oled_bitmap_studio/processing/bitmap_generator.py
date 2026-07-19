import numpy as np
from typing import List, Tuple

def pack_bits(binary_image: np.ndarray, msb_first: bool = True) -> bytes:
    """
    Packs a binary numpy array (0 or 255) into a bytes object.
    Each row is padded to a byte boundary.
    - msb_first: Leftmost pixel is bit 7 (for Adafruit_GFX drawBitmap)
    - lsb_first (msb_first=False): Leftmost pixel is bit 0 (for standard XBM/drawXBitmap)
    """
    if binary_image is None or binary_image.size == 0:
        return b""

    h, w = binary_image.shape[:2]
    row_bytes = (w + 7) // 8
    packed = bytearray(h * row_bytes)

    for y in range(h):
        for byte_x in range(row_bytes):
            val = 0
            for bit in range(8):
                x = byte_x * 8 + bit
                if x < w:
                    pixel = binary_image[y, x]
                    # Active pixel is white (255)
                    if pixel == 255:
                        if msb_first:
                            val |= (1 << (7 - bit))
                        else:
                            val |= (1 << bit)
            packed[y * row_bytes + byte_x] = val

    return bytes(packed)

def generate_cpp_array(
    packed_bytes: bytes,
    array_name: str,
    width: int,
    height: int,
    msb_first: bool = True
) -> str:
    """
    Generates a C/C++ compilation-ready byte array representation.
    """
    comment = "MSB-First (Adafruit_GFX drawBitmap)" if msb_first else "LSB-First (XBM / drawXBitmap)"
    
    code = []
    code.append(f"// ESP32 OLED Bitmap Studio Generated Image")
    code.append(f"// Format: {comment}")
    code.append(f"// Dimensions: {width}x{height}")
    code.append(f"// Size: {len(packed_bytes)} Bytes")
    code.append("")
    code.append(f"const unsigned char {array_name}[] PROGMEM = {{")
    
    row_bytes = (width + 7) // 8
    # Print formatted bytes, grouped by row or fixed length
    for y in range(height):
        row_str = "    "
        for bx in range(row_bytes):
            idx = y * row_bytes + bx
            row_str += f"0x{packed_bytes[idx]:02X}, "
        code.append(row_str)
        
    code.append("};")
    return "\n".join(code)

def generate_arduino_example(
    array_name: str,
    width: int,
    height: int
) -> str:
    """
    Generates a full ready-to-compile main.cpp/ino file using Adafruit_SSD1306.
    """
    return f"""#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64

// Declaration for an SSD1306 display connected to I2C (SDA, SCL pins)
#define OLED_RESET     -1 // Reset pin # (or -1 if sharing Arduino reset pin)
#define SCREEN_ADDRESS 0x3C /// < See datasheet for Address; 0x3D for 128x64, 0x3C for 128x32
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

// Generated Bitmap declaration
extern const unsigned char {array_name}[] PROGMEM;

void setup() {{
  Serial.begin(115200);

  // SSD1306_SWITCHCAPVCC = generate display voltage from 3.3V internally
  if(!display.begin(SSD1306_SWITCHCAPVCC, SCREEN_ADDRESS)) {{
    Serial.println(F("SSD1306 allocation failed"));
    for(;;); // Don't proceed, loop forever
  }}

  // Clear the buffer
  display.clearDisplay();

  // Draw the generated bitmap at (0, 0)
  display.drawBitmap(
    (SCREEN_WIDTH - {width}) / 2,   // Center horizontally
    (SCREEN_HEIGHT - {height}) / 2, // Center vertically
    {array_name},
    {width},
    {height},
    SSD1306_WHITE
  );

  // Display the buffer on screen
  display.display();
}}

void loop() {{
  // Nothing to do
}}
"""
