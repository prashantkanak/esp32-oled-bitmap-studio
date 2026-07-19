import cv2
import numpy as np
from typing import Tuple, Optional
from oled_bitmap_studio.processing.face_detection import FaceDetector
from oled_bitmap_studio.processing.crop import crop_image

def resize_image(
    image: np.ndarray,
    target_size: Tuple[int, int],
    mode: str = "Fit",
    face_detector: Optional[FaceDetector] = None,
    face_index: int = 0
) -> np.ndarray:
    """
    Resizes image to target_size (width, height) using the specified mode.
    Supported modes: 'Fit', 'Fill', 'Stretch', 'Smart Portrait'.
    """
    if image is None or image.size == 0:
        return np.zeros((target_size[1], target_size[0], 3), dtype=np.uint8)

    target_w, target_h = target_size
    img_h, img_w = image.shape[:2]

    # Quick check for Stretch
    if mode == "Stretch":
        return cv2.resize(image, (target_w, target_h), interpolation=cv2.INTER_AREA if (img_w > target_w) else cv2.INTER_CUBIC)

    # Smart Portrait mode
    if mode == "Smart Portrait":
        detector = face_detector or FaceDetector()
        crop_box = detector.get_smart_crop_box(image, face_index)
        if crop_box is not None:
            cropped = crop_image(image, crop_box)
            # After crop, we standard fill or fit. Usually fill is better for portrait.
            return resize_image(cropped, target_size, mode="Fill")
        else:
            # Fallback to Fill if no face detected
            return resize_image(image, target_size, mode="Fill")

    img_aspect = img_w / img_h
    target_aspect = target_w / target_h

    if mode == "Fit":
        # Scale to fit within bounds
        if img_aspect > target_aspect:
            # Width limited
            new_w = target_w
            new_h = int(target_w / img_aspect)
        else:
            # Height limited
            new_h = target_h
            new_w = int(target_h * img_aspect)

        new_h = max(1, new_h)
        new_w = max(1, new_w)
        resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA if (img_w > new_w) else cv2.INTER_CUBIC)

        # Pad with black to target size
        padded = np.zeros((target_h, target_w, 3) if len(image.shape) == 3 else (target_h, target_w), dtype=np.uint8)
        x_offset = (target_w - new_w) // 2
        y_offset = (target_h - new_h) // 2

        if len(image.shape) == 3:
            padded[y_offset:y_offset + new_h, x_offset:x_offset + new_w, :] = resized
        else:
            padded[y_offset:y_offset + new_h, x_offset:x_offset + new_w] = resized
        return padded

    elif mode == "Fill":
        # Scale to fill bounds, crop excess
        if img_aspect > target_aspect:
            # Height limited for scaling, width will overflow
            new_h = target_h
            new_w = int(target_h * img_aspect)
        else:
            # Width limited for scaling, height will overflow
            new_w = target_w
            new_h = int(target_w / img_aspect)

        new_h = max(1, new_h)
        new_w = max(1, new_w)
        resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA if (img_w > new_w) else cv2.INTER_CUBIC)

        # Crop center
        x_offset = (new_w - target_w) // 2
        y_offset = (new_h - target_h) // 2

        if len(image.shape) == 3:
            cropped = resized[y_offset:y_offset + target_h, x_offset:x_offset + target_w, :]
        else:
            cropped = resized[y_offset:y_offset + target_h, x_offset:x_offset + target_w]
        return cropped

    return image
