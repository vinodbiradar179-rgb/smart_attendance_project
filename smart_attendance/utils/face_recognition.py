"""
utils/face_recognition.py
CNN-based facial recognition using OpenCV DNN with a lightweight
face embedding model (compatible with FaceNet-style 128-d embeddings).
"""

import cv2
import numpy as np
import os

# Paths to model files (download separately or use OpenCV's built-in)
MODEL_DIR = os.path.join(os.path.dirname(__file__), '..', 'models')
FACE_PROTO = os.path.join(MODEL_DIR, 'deploy.prototxt')
FACE_MODEL = os.path.join(MODEL_DIR, 'res10_300x300_ssd_iter_140000.caffemodel')
EMBED_MODEL = os.path.join(MODEL_DIR, 'openface_nn4.small2.v1.t7')


class FaceRecognitionEngine:
    """
    Detects faces with SSD-ResNet10 and extracts 128-d embeddings
    using OpenFace (a FaceNet-style Torch model via OpenCV DNN).
    """

    def __init__(self):
        self.detector = None
        self.embedder = None
        self._load_models()

    def _load_models(self):
        """Load face detection + embedding models if available, else use fallback."""
        # Face detector
        if os.path.exists(FACE_PROTO) and os.path.exists(FACE_MODEL):
            self.detector = cv2.dnn.readNetFromCaffe(FACE_PROTO, FACE_MODEL)
            print("[FaceEngine] Loaded SSD-ResNet10 face detector.")
        else:
            print("[FaceEngine] Caffe model not found. Using Haar fallback.")
            self.detector = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            )

        # Embedder
        if os.path.exists(EMBED_MODEL):
            self.embedder = cv2.dnn.readNetFromTorch(EMBED_MODEL)
            print("[FaceEngine] Loaded OpenFace embedder.")
        else:
            print("[FaceEngine] OpenFace model not found. Using HOG-based fallback embedder.")
            self.embedder = None

    def detect_faces(self, frame):
        """Return list of (x, y, w, h) bounding boxes."""
        if isinstance(self.detector, cv2.CascadeClassifier):
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = self.detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
            return [(x, y, w, h) for (x, y, w, h) in faces]

        # DNN detector
        h, w = frame.shape[:2]
        blob = cv2.dnn.blobFromImage(cv2.resize(frame, (300, 300)), 1.0,
                                     (300, 300), (104.0, 177.0, 123.0))
        self.detector.setInput(blob)
        detections = self.detector.forward()
        boxes = []
        for i in range(detections.shape[2]):
            confidence = detections[0, 0, i, 2]
            if confidence > 0.5:
                box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                x1, y1, x2, y2 = box.astype(int)
                boxes.append((x1, y1, x2 - x1, y2 - y1))
        return boxes

    def get_embedding(self, frame):
        """Extract 128-d face embedding from the largest detected face."""
        faces = self.detect_faces(frame)
        if not faces:
            return None

        # Use largest face
        x, y, w, h = max(faces, key=lambda b: b[2] * b[3])
        # Add some padding
        pad = 10
        x1 = max(0, x - pad)
        y1 = max(0, y - pad)
        x2 = min(frame.shape[1], x + w + pad)
        y2 = min(frame.shape[0], y + h + pad)
        face_roi = frame[y1:y2, x1:x2]

        if face_roi.size == 0:
            return None

        if self.embedder is not None:
            face_blob = cv2.dnn.blobFromImage(
                cv2.resize(face_roi, (96, 96)), 1.0 / 255,
                (96, 96), (0, 0, 0), swapRB=True, crop=False
            )
            self.embedder.setInput(face_blob)
            embedding = self.embedder.forward()
            vec = embedding.flatten()
            norm = np.linalg.norm(vec)
            return vec / norm if norm > 0 else vec

        # HOG fallback: resize and flatten as naive descriptor
        face_gray = cv2.cvtColor(cv2.resize(face_roi, (64, 64)), cv2.COLOR_BGR2GRAY)
        hog = cv2.HOGDescriptor((64, 64), (16, 16), (8, 8), (8, 8), 9)
        vec = hog.compute(face_gray).flatten().astype(np.float32)
        norm = np.linalg.norm(vec)
        return vec / norm if norm > 0 else vec

    @staticmethod
    def compare_embeddings(emb1: np.ndarray, emb2: np.ndarray) -> float:
        """
        Cosine similarity between two embeddings.
        Same face: typically scores > 0.85
        Different face: typically scores < 0.50
        Returns value in [0, 1].
        """
        if emb1 is None or emb2 is None:
            return 0.0
        if emb1.shape != emb2.shape:
            # Shape mismatch means model mismatch — reject
            return 0.0
        dot = np.dot(emb1, emb2)
        norm = np.linalg.norm(emb1) * np.linalg.norm(emb2)
        similarity = float(dot / (norm + 1e-8))
        # Clamp to [0, 1]
        return max(0.0, similarity)

    def draw_faces(self, frame, label='', confidence=None):
        """Draw bounding boxes + labels on frame. Returns annotated frame."""
        faces = self.detect_faces(frame)
        annotated = frame.copy()
        for (x, y, w, h) in faces:
            cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 200, 100), 2)
            if label:
                text = f'{label} ({confidence:.0%})' if confidence else label
                cv2.putText(annotated, text, (x, y - 8),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 100), 2)
        return annotated
    