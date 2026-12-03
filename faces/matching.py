import numpy as np


def best_match(query, candidates, threshold):
    """candidates: list of (item, vector). Returns (item, score) or (None, best_score)."""
    if not candidates:
        return None, 0.0
    q = np.asarray(query, dtype=np.float32)
    q = q / (np.linalg.norm(q) or 1.0)
    mat = np.stack([np.asarray(v, dtype=np.float32) for _, v in candidates])
    mat = mat / np.clip(np.linalg.norm(mat, axis=1, keepdims=True), 1e-9, None)
    scores = mat @ q
    i = int(np.argmax(scores))
    score = float(scores[i])
    return (candidates[i][0], score) if score >= threshold else (None, score)
