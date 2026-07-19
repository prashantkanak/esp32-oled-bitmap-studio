import cv2
import numpy as np
from typing import Tuple, Dict, Any

def apply_image_controls(
    image: np.ndarray,
    brightness: float = 0.0,       # -100 to 100
    contrast: float = 0.0,         # -100 to 100
    gamma: float = 1.0,            # 0.1 to 3.0
    sharpness: float = 0.0,        # 0 to 10
    noise_reduction: float = 0.0,  # 0 to 10
    auto_contrast: bool = False,
    auto_levels: bool = False,
    hist_equalization: bool = False
) -> np.ndarray:
    """
    Applies image adjustments (contrast, brightness, gamma, sharpen, blur, etc.)
    and returns a grayscale image ready for thresholding.
    """
    if image is None or image.size == 0:
        return image

    # Work in BGR color space or convert to Gray if monochrome
    if len(image.shape) == 2:
        img_color = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    else:
        img_color = image.copy()

    # 1. Noise Reduction / Blur
    if noise_reduction > 0:
        # Scale kernel size (must be odd)
        ksize = int(noise_reduction) * 2 + 1
        img_color = cv2.GaussianBlur(img_color, (ksize, ksize), 0)

    # 2. Auto Contrast / Levels / Equalization
    if auto_contrast:
        # Normalize channels separately
        for i in range(3):
            img_color[:, :, i] = cv2.normalize(img_color[:, :, i], None, 0, 255, cv2.NORM_MINMAX)
    elif auto_levels:
        # Stretch intensity levels based on 1% and 99% percentiles
        for i in range(3):
            channel = img_color[:, :, i]
            low, high = np.percentile(channel, (1, 99))
            img_color[:, :, i] = np.clip((channel - low) * (255.0 / (high - low or 1.0)), 0, 255).astype(np.uint8)

    # 3. Brightness & Contrast
    # contrast slider from -100 to 100 -> factor from 0.1 to 3.0
    alpha = 1.0 + (contrast / 100.0) if contrast >= 0 else 1.0 + (contrast / 110.0)
    alpha = max(0.1, alpha)
    # brightness slider from -100 to 100
    beta = brightness

    img_color = cv2.convertScaleAbs(img_color, alpha=alpha, beta=beta)

    # 4. Gamma Correction
    if gamma != 1.0:
        invGamma = 1.0 / max(0.01, gamma)
        table = np.array([((i / 255.0) ** invGamma) * 255 for i in np.arange(0, 256)]).astype("uint8")
        img_color = cv2.LUT(img_color, table)

    # 5. Convert to Grayscale
    gray = cv2.cvtColor(img_color, cv2.COLOR_BGR2GRAY)

    # 6. Histogram Equalization
    if hist_equalization:
        gray = cv2.equalizeHist(gray)

    # 7. Sharpening
    if sharpness > 0:
        # Unsharp masking
        gaussian = cv2.GaussianBlur(gray, (0, 0), 2.0)
        gray = cv2.addWeighted(gray, 1.0 + (sharpness / 5.0), gaussian, -(sharpness / 5.0), 0)

    return gray

def apply_threshold(
    gray_image: np.ndarray,
    threshold_value: int = 127,
    invert: bool = False,
    adaptive: bool = False
) -> np.ndarray:
    """
    Converts grayscale image to binary (0 and 255) using global or adaptive threshold.
    """
    if gray_image is None or gray_image.size == 0:
        return gray_image

    if adaptive:
        # Adaptive thresholding
        thresh_type = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
        binary = cv2.adaptiveThreshold(
            gray_image,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            thresh_type,
            11,
            2
        )
    else:
        # Global thresholding
        thresh_type = cv2.THRESH_BINARY_INV if invert else cv2.THRESH_BINARY
        _, binary = cv2.threshold(gray_image, threshold_value, 255, thresh_type)

    return binary

def estimate_oled_quality(
    gray_image: np.ndarray,
    binary_image: np.ndarray
) -> Tuple[int, Dict[str, Any]]:
    """
    Estimates a quality score (0 to 100) of the OLED output image by comparing
    grayscale and binary images.
    Returns:
        score: integer 0-100
        analysis: dict containing warnings and suggestion keys
    """
    if gray_image is None or binary_image is None:
        return 0, {}

    # Calculate edge preservation using Canny
    edges_gray = cv2.Canny(gray_image, 50, 150)
    edges_binary = cv2.Canny(binary_image, 50, 150)

    # Count edge pixels
    cnt_gray = np.count_nonzero(edges_gray)
    cnt_binary = np.count_nonzero(edges_binary)

    # Compare edges overlapping
    overlapping = np.logical_and(edges_gray > 0, edges_binary > 0)
    cnt_overlap = np.count_nonzero(overlapping)

    # Calculate edge preservation ratio
    edge_ratio = cnt_overlap / max(1, cnt_gray)
    
    # Calculate percentage of ON pixels (too dark or too light is bad)
    on_ratio = np.count_nonzero(binary_image == 255) / binary_image.size

    # Calculate standard deviation of grayscale image (overall contrast)
    gray_std = np.std(gray_image)

    # Scored based on edge ratio and pixel balance
    score_edges = min(100, int(edge_ratio * 140))  # standard booster
    
    # Penalty for extreme pixel distributions
    if on_ratio < 0.05:
        score_balance = max(0, 100 - int((0.05 - on_ratio) * 1000))
    elif on_ratio > 0.95:
        score_balance = max(0, 100 - int((on_ratio - 0.95) * 1000))
    else:
        score_balance = 100

    # Overall score
    score = int((score_edges * 0.6) + (score_balance * 0.4))
    
    # Adjust score if input image has very low contrast to begin with
    if gray_std < 15:
        score = max(10, score - 30)

    # Safety bounds
    score = max(0, min(100, score))

    # Generate warnings & suggestions
    warnings = []
    suggestions = {}

    if on_ratio < 0.08:
        warnings.append("Image is too dark. Almost all pixels are black.")
        suggestions["threshold"] = "Lower the threshold value to reveal more details."
    elif on_ratio > 0.92:
        warnings.append("Image is too bright. Almost all pixels are white.")
        suggestions["threshold"] = "Increase the threshold value to reduce white saturation."

    if edge_ratio < 0.15:
        warnings.append("High detail loss detected. Edges are completely washed out.")
        suggestions["sharpen"] = "Increase sharpness or try a dithering algorithm instead of simple threshold."

    if gray_std < 20:
        warnings.append("Input image has extremely low contrast.")
        suggestions["contrast"] = "Enable Auto Contrast or Histogram Equalization."

    return score, {
        "warnings": warnings,
        "suggestions": suggestions,
        "on_pixel_ratio": on_ratio,
        "edge_preservation": edge_ratio
    }
