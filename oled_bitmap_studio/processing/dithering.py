import numpy as np
from typing import Tuple

def apply_dithering(
    gray_image: np.ndarray,
    algorithm: str = "Floyd-Steinberg",
    threshold_val: int = 127
) -> np.ndarray:
    """
    Applies selected dithering algorithm on a grayscale image (0-255).
    Returns a binary image (0 and 255).
    """
    if gray_image is None or gray_image.size == 0:
        return gray_image

    # Ensure grayscale is float float to prevent overflow/underflow during error diffusion
    img = gray_image.astype(np.float32)
    h, w = img.shape[:2]

    # Initialize output array
    out = np.zeros((h, w), dtype=np.uint8)

    if algorithm == "None" or algorithm == "Threshold":
        # Standard thresholding
        out[img >= threshold_val] = 255
        return out

    elif algorithm == "Ordered Bayer":
        # Standard 4x4 Bayer matrix
        bayer_matrix = np.array([
            [  0, 128,  32, 160],
            [192,  64, 224,  96],
            [ 48, 176,  16, 144],
            [240, 112, 208,  80]
        ], dtype=np.float32)
        
        # Tile matrix to cover image size
        tiled_bayer = np.tile(bayer_matrix, ((h + 3) // 4, (w + 3) // 4))[:h, :w]
        
        # Binary assignment
        out[img > tiled_bayer] = 255
        return out

    # Error Diffusion Algorithms (Floyd-Steinberg, Atkinson, Jarvis-Judice-Ninke, Burkes, Sierra)
    # We will use padded image to handle boundaries cleanly without branches inside loops
    # Let's pad by 2 pixels on all sides
    pad = 2
    padded = np.pad(img, pad, mode='edge')

    if algorithm == "Floyd-Steinberg":
        # Weights: (x+1, y) = 7/16, (x-1, y+1) = 3/16, (x, y+1) = 5/16, (x+1, y+1) = 1/16
        for y in range(pad, h + pad):
            for x in range(pad, w + pad):
                old_val = padded[y, x]
                new_val = 255.0 if old_val >= threshold_val else 0.0
                padded[y, x] = new_val
                
                err = old_val - new_val
                
                padded[y, x + 1]     += err * (7.0 / 16.0)
                padded[y + 1, x - 1] += err * (3.0 / 16.0)
                padded[y + 1, x]     += err * (5.0 / 16.0)
                padded[y + 1, x + 1] += err * (1.0 / 16.0)

    elif algorithm == "Atkinson":
        # Atkinson diffuses only 3/4 of the error, preserving details and high contrast
        for y in range(pad, h + pad):
            for x in range(pad, w + pad):
                old_val = padded[y, x]
                new_val = 255.0 if old_val >= threshold_val else 0.0
                padded[y, x] = new_val
                
                err = old_val - new_val
                # Divide by 8
                err_part = err / 8.0
                
                padded[y, x + 1]     += err_part
                padded[y, x + 2]     += err_part
                padded[y + 1, x - 1] += err_part
                padded[y + 1, x]     += err_part
                padded[y + 1, x + 1] += err_part
                padded[y + 2, x]     += err_part

    elif algorithm == "Jarvis Judice Ninke":
        # Division by 48
        # Weights matrix relative to center pixel:
        #           *    7/48  5/48
        # 3/48 5/48 7/48 5/48  3/48
        # 1/48 3/48 5/48 3/48  1/48
        for y in range(pad, h + pad):
            for x in range(pad, w + pad):
                old_val = padded[y, x]
                new_val = 255.0 if old_val >= threshold_val else 0.0
                padded[y, x] = new_val
                
                err = old_val - new_val
                err_part = err / 48.0
                
                padded[y, x + 1]     += err_part * 7
                padded[y, x + 2]     += err_part * 5
                
                padded[y + 1, x - 2] += err_part * 3
                padded[y + 1, x - 1] += err_part * 5
                padded[y + 1, x]     += err_part * 7
                padded[y + 1, x + 1] += err_part * 5
                padded[y + 1, x + 2] += err_part * 3
                
                padded[y + 2, x - 2] += err_part * 1
                padded[y + 2, x - 1] += err_part * 3
                padded[y + 2, x]     += err_part * 5
                padded[y + 2, x + 1] += err_part * 3
                padded[y + 2, x + 2] += err_part * 1

    elif algorithm == "Burkes":
        # Division by 32
        # Weights:
        #           *    8/32  4/32
        # 2/32 4/32 8/32 4/32  2/32
        for y in range(pad, h + pad):
            for x in range(pad, w + pad):
                old_val = padded[y, x]
                new_val = 255.0 if old_val >= threshold_val else 0.0
                padded[y, x] = new_val
                
                err = old_val - new_val
                err_part = err / 32.0
                
                padded[y, x + 1]     += err_part * 8
                padded[y, x + 2]     += err_part * 4
                
                padded[y + 1, x - 2] += err_part * 2
                padded[y + 1, x - 1] += err_part * 4
                padded[y + 1, x]     += err_part * 8
                padded[y + 1, x + 1] += err_part * 4
                padded[y + 1, x + 2] += err_part * 2

    elif algorithm == "Sierra":
        # Sierra 3 (Standard Sierra), division by 32
        # Weights:
        #           *    5/32  3/32
        # 2/32 4/32 5/32 4/32  2/32
        #      2/32 3/32 2/32
        for y in range(pad, h + pad):
            for x in range(pad, w + pad):
                old_val = padded[y, x]
                new_val = 255.0 if old_val >= threshold_val else 0.0
                padded[y, x] = new_val
                
                err = old_val - new_val
                err_part = err / 32.0
                
                padded[y, x + 1]     += err_part * 5
                padded[y, x + 2]     += err_part * 3
                
                padded[y + 1, x - 2] += err_part * 2
                padded[y + 1, x - 1] += err_part * 4
                padded[y + 1, x]     += err_part * 5
                padded[y + 1, x + 1] += err_part * 4
                padded[y + 1, x + 2] += err_part * 2
                
                padded[y + 2, x - 1] += err_part * 2
                padded[y + 2, x]     += err_part * 3
                padded[y + 2, x + 1] += err_part * 2

    else:
        # Fallback
        out[img >= threshold_val] = 255
        return out

    # Unpad to original size
    out = np.clip(padded[pad:h + pad, pad:w + pad], 0, 255).astype(np.uint8)
    return out
