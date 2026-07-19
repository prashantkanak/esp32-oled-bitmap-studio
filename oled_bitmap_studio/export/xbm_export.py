def convert_to_xbm_string(
    packed_bytes: bytes,
    name: str,
    width: int,
    height: int
) -> str:
    """
    Generates standard XBM representation string.
    Bits are assumed to be LSB-first as required by XBM standards.
    """
    safe_name = name.replace(" ", "_").replace("-", "_").lower()
    
    code = []
    code.append(f"#define {safe_name}_width {width}")
    code.append(f"#define {safe_name}_height {height}")
    code.append(f"static unsigned char {safe_name}_bits[] = {{")
    
    row_bytes = (width + 7) // 8
    for y in range(height):
        row_str = "    "
        for bx in range(row_bytes):
            idx = y * row_bytes + bx
            row_str += f"0x{packed_bytes[idx]:02X}, "
        code.append(row_str)
        
    code.append("};")
    return "\n".join(code)
