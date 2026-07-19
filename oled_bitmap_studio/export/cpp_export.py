from oled_bitmap_studio.processing.bitmap_generator import generate_cpp_array, generate_arduino_example

def generate_header_file(array_name: str) -> str:
    """Generates the C++ .h file declaration."""
    safe_name = array_name.upper()
    return f"""#ifndef {safe_name}_H
#define {safe_name}_H

#include <pgmspace.h>

extern const unsigned char {array_name}[] PROGMEM;

#endif // {safe_name}_H
"""

def generate_source_file(
    array_name: str,
    width: int,
    height: int,
    packed_bytes: bytes,
    msb_first: bool = True
) -> str:
    """Generates the C++ .cpp file definition."""
    array_code = generate_cpp_array(packed_bytes, array_name, width, height, msb_first)
    return f"""#include "{array_name}.h"

{array_code}
"""
