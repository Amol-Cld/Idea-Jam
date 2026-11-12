"""
Forensic Analysis Routes
Hybrid detection combining watermark + AI forensics
"""

from fastapi import APIRouter, File, HTTPException, UploadFile
import cv2
import numpy as np

from services.watermark_decoder import detect_watermark
from services.forensic_detector import ForensicDetector


router = APIRouter()


def _decode_upload_to_bgr(payload: bytes) -> np.ndarray:
    """Convert uploaded file to BGR image array."""
    if not payload:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    arr = np.frombuffer(payload, dtype=np.uint8)
    image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Invalid image upload.")
    return image


def _calculate_authenticity_score(
    watermark_detected: bool,
    watermark_confidence: float,
    ai_probability: float,
) -> int:
    """
    Calculate combined authenticity score (0-100).
    Higher = more authentic (less likely AI).
    """
    # Base score from watermark
    if watermark_detected and watermark_confidence > 0.7:
        authenticity = 90  # Strong watermark = authentic
    elif watermark_detected and watermark_confidence > 0.5:
        authenticity = 75  # Weak watermark = likely authentic
    else:
        authenticity = 50  # No watermark, depends on forensics

    # Adjust based on AI probability
    # If forensics show high AI probability, reduce score
    ai_impact = ai_probability * 40  # AI can reduce score by up to 40 points
    authenticity = max(0, int(authenticity - ai_impact))

    return authenticity


def _classify_manipulation_risk(
    ai_probability: float,
    watermark_confidence: float,
) -> str:
    """Classify manipulation risk level."""
    if ai_probability > 0.8:
        return "high"
    elif ai_probability > 0.6 and watermark_confidence < 0.3:
        return "high"
    elif ai_probability > 0.5:
        return "medium"
    elif watermark_confidence < 0.2:
        return "low"
    else:
        return "low"


@router.post("/detect-advanced")
async def detect_advanced_route(image: UploadFile = File(...)):
    """
    Advanced hybrid detection combining:
    - SAW watermark detection
    - AI forensic analysis
    - Combined authenticity assessment
    
    Returns:
    {
        "watermark_detected": bool,
        "watermark_confidence": float,
        "ai_generated_probability": float,
        "forensic_confidence": float,
        "manipulation_risk": "low" | "medium" | "high",
        "authenticity_score": int (0-100),
        "detection_methods": {
            "cnn": float,
            "frequency": float,
            "compression": float,
            "texture": float
        }
    }
    """
    try:
        payload = await image.read()
        input_bgr = _decode_upload_to_bgr(payload)

        # Step 1: Check watermark using existing system
        watermark_result = detect_watermark(input_bgr)
        watermark_detected = bool(watermark_result.get("detected", False))
        watermark_confidence = float(watermark_result.get("confidence", 0.0))

        # Step 2: Run forensic detection
        forensic_detector = ForensicDetector(device="cpu")
        forensic_result = forensic_detector.detect_ai_generated(input_bgr)

        ai_probability = forensic_result.get("ai_generated_probability", 0.5)
        forensic_confidence = forensic_result.get("confidence_score", 0.0)
        detection_methods = forensic_result.get("detection_methods", {})

        # Step 3: Calculate combined authenticity metrics
        authenticity_score = _calculate_authenticity_score(
            watermark_detected,
            watermark_confidence,
            ai_probability,
        )

        manipulation_risk = _classify_manipulation_risk(
            ai_probability,
            watermark_confidence,
        )

        return {
            "watermark_detected": watermark_detected,
            "watermark_confidence": float(watermark_confidence),
            "ai_generated_probability": float(ai_probability),
            "forensic_confidence": float(forensic_confidence),
            "manipulation_risk": manipulation_risk,
            "authenticity_score": authenticity_score,
            "detection_methods": {k: float(v) for k, v in detection_methods.items()},
        }

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Detection failed: {exc}") from exc


@router.post("/forensics/analyze")
async def forensics_analyze_route(image: UploadFile = File(...)):
    """
    Pure forensic analysis (without watermark detection).
    Useful when you only want AI detection results.
    """
    try:
        payload = await image.read()
        input_bgr = _decode_upload_to_bgr(payload)

        forensic_detector = ForensicDetector(device="cpu")
        result = forensic_detector.detect_ai_generated(input_bgr)

        return result

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Forensic analysis failed: {exc}") from exc
