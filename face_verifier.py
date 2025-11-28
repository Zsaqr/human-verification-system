# face_verifier.py

from typing import Tuple, Dict, Any

from deepface import DeepFace
import numpy as np


class FaceVerifier:
    """
    Wraps DeepFace to:
    - detect if a face exists
    - get basic emotion info
    Returns a score between 0 and 1 indicating confidence that
    a real human face is present.
    """

    @staticmethod
    def analyze_face(image_rgb: np.ndarray) -> Tuple[float, Dict[str, Any]]:
        """
        image_rgb: numpy array (H, W, 3) in RGB
        """

        result_info: Dict[str, Any] = {}
        score = 0.0

        try:
            analysis = DeepFace.analyze(
                img_path=image_rgb,
                actions=["emotion"],
                enforce_detection=False
            )
        except Exception as e:
            result_info["error"] = str(e)
            return score, result_info

        # DeepFace can return dict or list
        if isinstance(analysis, list):
            analysis = analysis[0]

        result_info["raw"] = {
            "dominant_emotion": analysis.get("dominant_emotion", None),
            "emotion": analysis.get("emotion", None),
            "face_confidence": analysis.get("face_confidence", None),
        }

        # Heuristic scoring
        face_conf = analysis.get("face_confidence", None)
        if face_conf is not None:
            # Already in [0,1] in recent DeepFace versions
            score = float(face_conf)
        else:
            # If DeepFace returned something but no explicit confidence,
            # we still give a mid score.
            if analysis.get("emotion", None) is not None:
                score = 0.7
            else:
                score = 0.0

        # Clamp
        score = max(0.0, min(1.0, score))
        result_info["face_score"] = round(score, 3)
        return score, result_info
