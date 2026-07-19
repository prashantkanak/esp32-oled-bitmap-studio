import numpy as np
import pytest
from oled_bitmap_studio.processing.resize import resize_image
from oled_bitmap_studio.processing.dithering import apply_dithering
from oled_bitmap_studio.processing.threshold import apply_image_controls, apply_threshold, estimate_oled_quality
from oled_bitmap_studio.processing.bitmap_generator import pack_bits, generate_cpp_array

def test_resize_modes():
    # Create simple 10x20 BGR image
    img = np.zeros((20, 10, 3), dtype=np.uint8)
    
    # Test Stretch
    out_stretch = resize_image(img, (128, 64), mode="Stretch")
    assert out_stretch.shape == (64, 128, 3)
    
    # Test Fit
    out_fit = resize_image(img, (128, 64), mode="Fit")
    assert out_fit.shape == (64, 128, 3)
    
    # Test Fill
    out_fill = resize_image(img, (128, 64), mode="Fill")
    assert out_fill.shape == (64, 128, 3)

def test_dithering():
    # Simple gray image
    img = np.array([
        [100, 150],
        [200, 50]
    ], dtype=np.uint8)
    
    # Threshold dithering
    out_thresh = apply_dithering(img, "Threshold", threshold_val=127)
    assert out_thresh.shape == (2, 2)
    assert out_thresh[0, 0] == 0
    assert out_thresh[0, 1] == 255
    assert out_thresh[1, 0] == 255
    assert out_thresh[1, 1] == 0

    # Ordered Bayer dithering
    out_bayer = apply_dithering(img, "Ordered Bayer")
    assert out_bayer.shape == (2, 2)

    # Floyd-Steinberg dithering
    out_fs = apply_dithering(img, "Floyd-Steinberg", threshold_val=127)
    assert out_fs.shape == (2, 2)

def test_bit_packing():
    # 8x1 monochrome image (first 4 white, last 4 black)
    # Binary representation: [255, 255, 255, 255, 0, 0, 0, 0]
    img = np.array([[255, 255, 255, 255, 0, 0, 0, 0]], dtype=np.uint8)
    
    # MSB-first packing: leftmost pixel (255) is bit 7 (1<<7).
    # Result should be 11110000 binary = 0xF0
    packed_msb = pack_bits(img, msb_first=True)
    assert len(packed_msb) == 1
    assert packed_msb[0] == 0xF0
    
    # LSB-first packing: leftmost pixel (255) is bit 0 (1<<0).
    # Result should be 00001111 binary = 0x0F
    packed_lsb = pack_bits(img, msb_first=False)
    assert len(packed_lsb) == 1
    assert packed_lsb[0] == 0x0F

def test_quality_estimator():
    gray = np.ones((10, 10), dtype=np.uint8) * 128
    binary = np.ones((10, 10), dtype=np.uint8) * 255
    score, analysis = estimate_oled_quality(gray, binary)
    assert 0 <= score <= 100
    assert "warnings" in analysis
