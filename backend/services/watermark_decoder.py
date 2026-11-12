from typing import Dict, List

import numpy as np

from services.feature_extractor import FeatureExtractor
from services.semantic_detector import SemanticDetector
from services.watermark_encoder import (
    CODED_BIT_LENGTH,
    DEFAULT_EMBED_ALPHA,
    DEFAULT_REDUNDANCY,
    LOGICAL_BIT_LENGTH,
    SYNC_BIT_LENGTH,
    _embed_strength,
    build_payload_bits,
    build_signature,
    ecc_match_score,
    encode_payload_with_ecc,
    extract_coded_bits_multiview,
)


SECRET_KEY = "hackathon-secret-key"
CONFIDENCE_THRESHOLD = 0.62
SYNC_THRESHOLD = 0.66
ECC_THRESHOLD = 0.68

semantic_detector = SemanticDetector()
feature_extractor = FeatureExtractor()


def _bit_agreement(extracted_bits: List[int], expected_bits: List[int]) -> float:
    return float(np.mean([1.0 if a == b else 0.0 for a, b in zip(extracted_bits, expected_bits)]))


def _aligned_strength(expected_bits: List[int], soft_votes: List[float], alpha: float) -> float:
    strengths: List[float] = []
    for bit_index, (expected_bit, mean_val) in enumerate(zip(expected_bits, soft_votes)):
        bit_alpha = _embed_strength(alpha, bit_index)
        if expected_bit == 1:
            strengths.append(float(np.clip(mean_val / bit_alpha, 0.0, 1.0)))
        else:
            strengths.append(float(np.clip(-mean_val / bit_alpha, 0.0, 1.0)))
    return float(np.mean(strengths)) if strengths else 0.0


def _score_extraction(
    extracted_coded: List[int],
    expected_coded: List[int],
    soft_votes: List[float],
    alpha: float,
) -> Dict[str, float]:
    logical_extracted = extracted_coded[:LOGICAL_BIT_LENGTH]
    logical_expected = expected_coded[:LOGICAL_BIT_LENGTH]

    sync_match = _bit_agreement(logical_extracted[:SYNC_BIT_LENGTH], logical_expected[:SYNC_BIT_LENGTH])
    logical_match = _bit_agreement(logical_extracted, logical_expected)
    ecc_match = ecc_match_score(extracted_coded, SECRET_KEY)
    align_strength = _aligned_strength(expected_coded, soft_votes, alpha)

    score = 0.40 * sync_match + 0.30 * logical_match + 0.20 * ecc_match + 0.10 * align_strength
    return {
        "score": float(score),
        "sync_match": float(sync_match),
        "logical_match": float(logical_match),
        "ecc_match": float(ecc_match),
        "align_strength": float(align_strength),
    }


def detect_watermark(
    image_bgr: np.ndarray,
    redundancy: int = DEFAULT_REDUNDANCY,
    confidence_threshold: float = CONFIDENCE_THRESHOLD,
    sync_threshold: float = SYNC_THRESHOLD,
    ecc_threshold: float = ECC_THRESHOLD,
    embed_alpha: float = DEFAULT_EMBED_ALPHA,
) -> Dict[str, float]:
    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Input image is empty or invalid.")

    bbox = semantic_detector.detect_main_region(image_bgr)
    x1, y1, x2, y2 = bbox
    semantic_roi = image_bgr[y1:y2, x1:x2]
    if semantic_roi.size == 0:
        raise ValueError("Unable to extract valid ROI.")

    embedding = feature_extractor.extract_embedding(semantic_roi)
    embedding_signature = build_signature(embedding, SECRET_KEY)
    expected_logical = build_payload_bits(embedding_signature, SECRET_KEY)
    expected_coded = encode_payload_with_ecc(expected_logical, SECRET_KEY)

    best_metrics: Dict[str, float] | None = None
    for extracted_coded, soft_votes in extract_coded_bits_multiview(
        image_bgr,
        SECRET_KEY,
        redundancy=redundancy,
        alpha=embed_alpha,
    ):
        if len(extracted_coded) < CODED_BIT_LENGTH:
            continue
        metrics = _score_extraction(extracted_coded, expected_coded, soft_votes, embed_alpha)
        if best_metrics is None or metrics["score"] > best_metrics["score"]:
            best_metrics = metrics

    if best_metrics is None:
        return {"detected": False, "confidence": 0.0}

    confidence = float(np.clip(best_metrics["score"], 0.0, 1.0))
    sync_confidence = float(best_metrics["sync_match"])
    ecc_confidence = float(best_metrics["ecc_match"])

    sync_ok = sync_confidence >= 0.72 or sync_confidence >= sync_threshold
    ecc_ok = ecc_confidence >= ecc_threshold
    sync_presence_ok = sync_confidence >= 0.78 and ecc_confidence >= 0.40
    detected = (confidence >= confidence_threshold and sync_ok and ecc_ok) or sync_presence_ok

    return {
        "detected": bool(detected),
        "confidence": confidence,
    }
