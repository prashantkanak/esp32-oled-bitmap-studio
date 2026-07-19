import cv2
import numpy as np
from typing import List, Tuple, Optional

class FaceDetector:
    def __init__(self) -> None:
        # Load OpenCV's built-in Haar Cascade for frontal face detection
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)

    def detect_faces(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detects faces in the image.
        Returns a list of bounding boxes as (x, y, w, h).
        """
        if image is None or image.size == 0:
            return []

        # Convert to grayscale if image is colored
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()

        # Improve detection by equalizing histogram first
        gray = cv2.equalizeHist(gray)

        # Detect faces
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )

        # Convert faces list from numpy format to python list of tuples
        return [tuple(map(int, face)) for face in faces]

    def get_smart_crop_box(
        self, 
        image: np.ndarray, 
        face_index: int = 0
    ) -> Optional[Tuple[int, int, int, int]]:
        """
        Calculates a bounding box centered around the face at face_index.
        Returns (x, y, w, h) for cropping, or None if no faces found.
        """
        faces = self.detect_faces(image)
        if not faces:
            return None

        # Sort faces: largest first
        faces = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)

        if face_index >= len(faces):
            face_index = 0

        fx, fy, fw, fh = faces[face_index]
        img_h, img_w = image.shape[:2]

        # Add padding around the face for a better portrait crop (e.g. 50% extra size)
        pad_x = int(fw * 0.4)
        pad_y = int(fh * 0.5)

        x1 = max(0, fx - pad_x)
        y1 = max(0, fy - pad_y)
        x2 = min(img_w, fx + fw + pad_x)
        y2 = min(img_h, fy + fh + pad_y)

        return (x1, y1, x2 - x1, y2 - y1)
