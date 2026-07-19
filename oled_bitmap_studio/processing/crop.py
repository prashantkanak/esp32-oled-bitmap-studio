import numpy as np
from typing import Tuple

def crop_image(
    image: np.ndarray, 
    crop_box: Tuple[int, int, int, int]
) -> np.ndarray:
    """
    Crops an image to the specified bounding box (x, y, w, h).
    Guarantees coordinates are within image boundaries.
    """
    if image is None or image.size == 0:
        return image

    img_h, img_w = image.shape[:2]
    x, y, w, h = crop_box

    # Ensure bounds are valid
    x1 = max(0, min(x, img_w - 1))
    y1 = max(0, min(y, img_h - 1))
    x2 = max(x1 + 1, min(x + w, img_w))
    y2 = max(y1 + 1, min(y + h, img_h))

    return image[y1:y2, x1:x2].copy()
