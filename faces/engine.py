"""InsightFace wrapper. Heavy imports are lazy so tests/migrations don't need the model."""
import threading

from django.conf import settings


class FaceError(Exception):
    """Base class for user-facing face problems."""


class InvalidImageError(FaceError):
    pass


class NoFaceError(FaceError):
    pass


class MultipleFacesError(FaceError):
    pass


_lock = threading.Lock()
_app = None


def get_app():
    global _app
    if _app is None:
        with _lock:
            if _app is None:
                from insightface.app import FaceAnalysis

                app = FaceAnalysis(name=settings.INSIGHTFACE_MODEL, providers=["CPUExecutionProvider"])
                app.prepare(ctx_id=-1, det_size=(640, 640))
                _app = app
    return _app


def _decode(image_bytes):
    import cv2
    import numpy as np

    img = cv2.imdecode(np.frombuffer(image_bytes, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise InvalidImageError("Could not read the image. Upload a JPG or PNG photo.")
    return img


def single_face_embedding(image_bytes):
    faces = get_app().get(_decode(image_bytes))
    if not faces:
        raise NoFaceError("No face detected. Face the camera in good light.")
    if len(faces) > 1:
        raise MultipleFacesError("More than one face detected. One person at a time, please.")
    return faces[0].normed_embedding
