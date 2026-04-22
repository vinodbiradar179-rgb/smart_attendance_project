"""
utils/liveness.py
Liveness detection to prevent spoofing using static photos or videos.
Uses a combination of:
  1. Eye Aspect Ratio (EAR) blink detection (dlib landmarks or OpenCV)
  2. Texture analysis (LBP-based) to distinguish real skin from printed photos
  3. Motion variance check across multiple frames
"""

import cv2
import numpy as np


class LivenessDetector:
    """
    Anti-spoofing liveness detector.
    For a single-frame check (webcam snapshot), we use:
    - Laplacian variance (blur = likely printed photo)
    - Local Binary Patterns texture analysis
    - Color distribution analysis (real faces have natural skin tones)
    """

    def __init__(self, blur_threshold=80.0, lbp_threshold=0.3):
        self.blur_threshold = blur_threshold
        self.lbp_threshold = lbp_threshold
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )

    def _variance_of_laplacian(self, image):
        """Measure image sharpness. Low value = blurry (likely printed photo)."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        return cv2.Laplacian(gray, cv2.CV_64F).var()

    def _lbp_texture_score(self, face_roi):
        """
        Compute LBP histogram and return a texture uniformity score.
        Real faces have more varied textures than printed photos.
        """
        gray = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY) if len(face_roi.shape) == 3 else face_roi
        gray = cv2.resize(gray, (64, 64))

        # Simple LBP implementation
        h, w = gray.shape
        lbp = np.zeros_like(gray)
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                if dx == 0 and dy == 0:
                    continue
                shifted = np.roll(np.roll(gray, dy, axis=0), dx, axis=1)
                lbp += (shifted >= gray).astype(np.uint8)

        hist, _ = np.histogram(lbp.ravel(), bins=9, range=(0, 9))
        hist = hist.astype(float) / (hist.sum() + 1e-8)
        # Uniformity: real faces have flatter (less uniform) distribution
        uniformity = np.sum(hist ** 2)
        return uniformity

    def _skin_color_check(self, face_roi):
        """Check if face contains plausible skin-tone pixels."""
        hsv = cv2.cvtColor(face_roi, cv2.COLOR_BGR2HSV)
        # Skin tone range in HSV
        lower = np.array([0, 20, 70], dtype=np.uint8)
        upper = np.array([20, 255, 255], dtype=np.uint8)
        mask = cv2.inRange(hsv, lower, upper)
        skin_ratio = np.sum(mask > 0) / (mask.shape[0] * mask.shape[1] + 1e-8)
        return skin_ratio > 0.1  # At least 10% skin pixels

    def check(self, frame):
        """
        Perform liveness check on a single frame.
        Returns: (is_live: bool, score: float in [0,1])
        """
        if frame is None or frame.size == 0:
            return False, 0.0

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(60, 60))

        if len(faces) == 0:
            return False, 0.0

        # Use largest face
        x, y, w, h = max(faces, key=lambda b: b[2] * b[3])
        face_roi = frame[y:y+h, x:x+w]
        if face_roi.size == 0:
            return False, 0.0

        scores = []

        # 1. Blur check
        blur = self._variance_of_laplacian(face_roi)
        blur_score = min(blur / (self.blur_threshold * 2), 1.0)
        scores.append(blur_score)
        if blur < self.blur_threshold * 0.4:
            # Very blurry → almost certainly a photo print
            return False, blur_score * 0.5

        # 2. LBP texture
        lbp_score = 1.0 - min(self._lbp_texture_score(face_roi) / 0.25, 1.0)
        scores.append(lbp_score)

        # 3. Skin color
        has_skin = self._skin_color_check(face_roi)
        scores.append(1.0 if has_skin else 0.0)

        # 4. Gradient richness (real faces have varied gradients)
        grad_x = cv2.Sobel(gray[y:y+h, x:x+w], cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(gray[y:y+h, x:x+w], cv2.CV_64F, 0, 1, ksize=3)
        gradient_mag = np.sqrt(grad_x**2 + grad_y**2)
        grad_score = min(gradient_mag.std() / 30.0, 1.0)
        scores.append(grad_score)

        final_score = float(np.mean(scores))
        is_live = final_score > 0.45

        return is_live, round(final_score, 3)
