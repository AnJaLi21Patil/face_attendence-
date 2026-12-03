from django.conf import settings

from employees.models import Employee

from .engine import single_face_embedding
from .matching import best_match


def identify(image_bytes):
    """Return (Employee | None, score). Raises FaceError for no/multiple faces."""
    query = single_face_embedding(image_bytes)
    candidates = [(e, e.get_embedding()) for e in Employee.objects.filter(is_active=True)]
    return best_match(query, candidates, settings.FACE_MATCH_THRESHOLD)
