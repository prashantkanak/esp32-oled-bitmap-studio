import json
from typing import Dict, Any

def generate_hex_dump(packed_bytes: bytes, bytes_per_line: int = 16) -> str:
    """Generates a text hex dump of the packed bytes."""
    lines = []
    for idx in range(0, len(packed_bytes), bytes_per_line):
        chunk = packed_bytes[idx : idx + bytes_per_line]
        hex_part = " ".join(f"{b:02X}" for b in chunk)
        ascii_part = "".join(chr(b) if 32 <= b <= 126 else "." for b in chunk)
        # Pad hex part to match alignment
        hex_padded = hex_part.ljust(bytes_per_line * 3 - 1)
        lines.append(f"{idx:04X}:  {hex_padded}  |{ascii_part}|")
    return "\n".join(lines)

def generate_json_metadata(
    array_name: str,
    width: int,
    height: int,
    msb_first: bool,
    quality_score: int,
    pipeline_params: Dict[str, Any]
) -> str:
    """Generates a JSON metadata representation of the conversion settings and results."""
    metadata = {
        "project": "ESP32 OLED Bitmap Studio",
        "bitmap_name": array_name,
        "dimensions": {
            "width": width,
            "height": height,
            "total_pixels": width * height,
            "byte_count": len(pack_bits_len(width, height)) # calculated dynamically in practice
        },
        "bit_order": "MSB-first (Adafruit GFX)" if msb_first else "LSB-first (XBM)",
        "quality_metrics": {
            "score": quality_score
        },
        "processing_settings": pipeline_params
    }
    # Calculate dimensions byte count
    row_bytes = (width + 7) // 8
    metadata["dimensions"]["byte_count"] = row_bytes * height
    
    return json.dumps(metadata, indent=4)

def pack_bits_len(w: int, h: int) -> int:
    return ((w + 7) // 8) * h
