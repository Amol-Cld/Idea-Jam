# FEATURE 1: Forensic AI Detection Implementation Guide

## Overview
This module adds AI-generated image detection without requiring SAW watermarks. It runs in parallel with existing watermark detection and provides forensic analysis results.

---

## Architecture

### Detection Pipeline

```
Image Input
  │
  ├─ Path 1 (Existing): Watermark Detection
  │  └─ Check for SAW watermark → Confidence score
  │
  ├─ Path 2 (New): Forensic Analysis
  │  ├─ CNN Classification (ResNet18/ViT)
  │  ├─ Frequency Domain Analysis (FFT)
  │  ├─ Error Level Analysis (ELA)
  │  ├─ GAN Artifact Detection
  │  └─ Texture Inconsistency Analysis
  │
  └─ Output: Merged forensic report
```

---

## Implementation Files

### 1. `backend/services/forensic_detector.py`

```python
"""
Forensic AI detection module - detects AI-generated images
using multiple forensic techniques without watermark reliance.
"""

import numpy as np
import cv2
from typing import Dict, List, Tuple
import torch
import torch.nn as nn
from torchvision import models
from PIL import Image
import scipy.fftpack as fft
from dataclasses import dataclass


@dataclass
class ForensicResult:
    """Forensic analysis result"""
    is_ai_generated: bool
    ai_probability: float
    manipulation_risk: str  # "low" | "medium" | "high"
    forensic_confidence: float
    detection_methods: List[str]
    method_scores: Dict[str, float]
    details: Dict


class ForensicDetector:
    """
    Multi-method AI forensic detector.
    Combines CNN, frequency analysis, and texture analysis.
    """
    
    def __init__(self, model_path: str = None, device: str = "cuda"):
        self.device = device
        self.cnn_model = self._load_cnn_model(model_path)
        
    def _load_cnn_model(self, model_path: str) -> nn.Module:
        """Load or create CNN classifier"""
        if model_path:
            # Load pre-trained model
            model = models.resnet18(weights=None)
            model.fc = nn.Linear(512, 2)  # Binary classification
            model.load_state_dict(torch.load(model_path, map_location=self.device))
        else:
            # Use default model
            model = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
            model.fc = nn.Linear(512, 2)
        
        model.to(self.device)
        model.eval()
        return model
    
    def detect(self, image: np.ndarray) -> ForensicResult:
        """
        Run complete forensic analysis on image.
        Returns combined result from all detection methods.
        """
        method_scores = {}
        
        # Method 1: CNN Classification
        cnn_score = self._cnn_classify(image)
        method_scores["cnn"] = cnn_score
        
        # Method 2: Frequency Domain Analysis
        freq_score = self._frequency_analysis(image)
        method_scores["frequency"] = freq_score
        
        # Method 3: Error Level Analysis
        ela_score = self._error_level_analysis(image)
        method_scores["ela"] = ela_score
        
        # Method 4: GAN Artifact Detection
        gan_score = self._gan_artifact_detection(image)
        method_scores["gan_artifacts"] = gan_score
        
        # Method 5: Texture Analysis
        texture_score = self._texture_analysis(image)
        method_scores["texture"] = texture_score
        
        # Ensemble voting
        ai_probability = np.mean(list(method_scores.values()))
        is_ai = ai_probability > 0.5
        
        # Risk assessment
        manipulation_risk = self._assess_risk(ai_probability, method_scores)
        
        # Confidence (variance of predictions)
        confidence = 1.0 - np.std(list(method_scores.values()))
        
        return ForensicResult(
            is_ai_generated=is_ai,
            ai_probability=float(ai_probability),
            manipulation_risk=manipulation_risk,
            forensic_confidence=float(confidence),
            detection_methods=list(method_scores.keys()),
            method_scores={k: float(v) for k, v in method_scores.items()},
            details={
                "num_methods": len(method_scores),
                "voting_agreement": float(confidence),
                "highest_score_method": max(method_scores, key=method_scores.get)
            }
        )
    
    def _cnn_classify(self, image: np.ndarray) -> float:
        """CNN-based classification (0-1 score for AI-generated)"""
        # Preprocess
        img_tensor = self._preprocess_image(image)
        
        # Forward pass
        with torch.no_grad():
            logits = self.cnn_model(img_tensor)
            probs = torch.softmax(logits, dim=1)
            ai_prob = probs[0, 1].item()  # Probability of class 1 (AI-generated)
        
        return ai_prob
    
    def _frequency_analysis(self, image: np.ndarray) -> float:
        """
        Frequency domain analysis.
        AI-generated images have different frequency patterns.
        """
        # Convert to grayscale
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        # Compute FFT
        f_transform = fft.fft2(gray)
        f_shift = fft.fftshift(f_transform)
        magnitude = np.abs(f_shift)
        
        # Analyze frequency patterns
        # AI-generated images typically have:
        # - Higher low-frequency content
        # - Different phase consistency
        
        # Calculate frequency spectrum statistics
        low_freq_ratio = np.sum(magnitude[:magnitude.shape[0]//3]) / np.sum(magnitude)
        
        # AI-generated typically have higher low-freq
        # Real images have more balanced distribution
        ai_score = min(1.0, low_freq_ratio * 1.5)
        
        return ai_score
    
    def _error_level_analysis(self, image: np.ndarray) -> float:
        """
        Error Level Analysis (ELA).
        Detects compression inconsistencies suggesting manipulation/generation.
        """
        # JPEG quality levels to test
        quality_levels = [85, 90, 95]
        max_error = 0.0
        
        for quality in quality_levels:
            # Encode to JPEG with specific quality
            _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, quality])
            recompressed = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
            
            # Calculate error
            error = cv2.absdiff(image, recompressed).astype(np.float32)
            error_mean = np.mean(error)
            max_error = max(max_error, error_mean)
        
        # Normalize to 0-1 range
        # Higher error suggests generation/manipulation
        ela_score = min(1.0, max_error / 50.0)
        
        return ela_score
    
    def _gan_artifact_detection(self, image: np.ndarray) -> float:
        """
        Detect GAN artifacts:
        - Color aberrations
        - Spectral patterns
        - Inconsistent edges
        """
        # Look for GAN-specific artifacts
        # GAN-generated images have characteristic defects
        
        # Analyze different frequency bands
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        
        # Apply Laplacian (edge detection)
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        edge_variance = np.var(laplacian)
        
        # Apply Gaussian blur and compare
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        diff = cv2.absdiff(gray.astype(np.float32), blurred.astype(np.float32))
        blur_diff_ratio = np.mean(diff) / (np.mean(gray.astype(np.float32)) + 1e-6)
        
        # AI-generated images often have edge inconsistencies
        gan_score = min(1.0, blur_diff_ratio * 0.8)
        
        return gan_score
    
    def _texture_analysis(self, image: np.ndarray) -> float:
        """
        Analyze texture consistency.
        Real images have more consistent texture patterns.
        AI-generated images often have texture discontinuities.
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        
        # Split image into patches
        patch_size = 32
        h, w = gray.shape
        patch_scores = []
        
        for i in range(0, h - patch_size, patch_size):
            for j in range(0, w - patch_size, patch_size):
                patch = gray[i:i+patch_size, j:j+patch_size]
                
                # Calculate local texture features
                # Use standard deviation as texture measure
                texture_energy = np.std(patch)
                patch_scores.append(texture_energy)
        
        # Inconsistent texture = high variance of patch scores
        texture_variance = np.var(patch_scores) if patch_scores else 0
        
        # Normalize
        texture_score = min(1.0, texture_variance / 100.0)
        
        return texture_score
    
    def _assess_risk(self, ai_prob: float, method_scores: Dict[str, float]) -> str:
        """Assess manipulation risk level"""
        if ai_prob > 0.7:
            return "high"
        elif ai_prob > 0.4:
            return "medium"
        else:
            return "low"
    
    def _preprocess_image(self, image: np.ndarray) -> torch.Tensor:
        """Preprocess image for CNN"""
        # Resize
        image = cv2.resize(image, (224, 224))
        
        # Convert BGR to RGB
        if len(image.shape) == 3:
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Normalize
        image = image.astype(np.float32) / 255.0
        
        # Convert to tensor
        tensor = torch.from_numpy(image).permute(2, 0, 1)
        tensor = tensor.unsqueeze(0).to(self.device)
        
        return tensor
```

### 2. `backend/api/routes_forensics.py` (NEW)

```python
"""
Advanced forensic detection routes.
Adds /detect-advanced endpoint for hybrid detection.
"""

from fastapi import APIRouter, File, HTTPException, UploadFile, Query
import cv2
import numpy as np
from services.forensic_detector import ForensicDetector
from services.watermark_decoder import detect_watermark
from config.settings import settings

router = APIRouter()

# Initialize forensic detector
forensic_detector = ForensicDetector(device="cuda" if settings.USE_GPU else "cpu")


def _decode_upload_to_bgr(payload: bytes) -> np.ndarray:
    """Decode upload to BGR numpy array"""
    if not payload:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    arr = np.frombuffer(payload, dtype=np.uint8)
    image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Invalid image upload.")
    return image


@router.post("/detect-advanced")
async def detect_advanced(
    image: UploadFile = File(...),
    include_details: bool = Query(False)
):
    """
    Advanced AI forensic detection.
    
    Returns:
    - Watermark detection result (if present)
    - Forensic analysis (if watermark absent)
    - Combined authenticity assessment
    """
    try:
        payload = await image.read()
        input_bgr = _decode_upload_to_bgr(payload)
        
        # Step 1: Try watermark detection first
        watermark_result = detect_watermark(input_bgr)
        
        response = {
            "watermark_detected": bool(watermark_result["detected"]),
            "watermark_confidence": float(watermark_result["confidence"]),
        }
        
        # Step 2: Run forensic analysis (always, for comprehensive report)
        if not settings.FORENSIC_DETECTION_ENABLED:
            return response
        
        forensic_result = forensic_detector.detect(input_bgr)
        
        response.update({
            "is_ai_generated": forensic_result.is_ai_generated,
            "ai_probability": forensic_result.ai_probability,
            "manipulation_risk": forensic_result.manipulation_risk,
            "forensic_confidence": forensic_result.forensic_confidence,
            "detection_methods": forensic_result.detection_methods,
        })
        
        # Include detailed breakdown if requested
        if include_details:
            response["method_scores"] = forensic_result.method_scores
            response["details"] = forensic_result.details
        
        return response
    
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Forensic detection failed: {str(exc)}"
        ) from exc


@router.get("/forensic-methods")
async def get_forensic_methods():
    """
    Get list of available forensic detection methods.
    Useful for UI to show which methods were used.
    """
    return {
        "available_methods": [
            {
                "name": "cnn",
                "description": "CNN-based AI classifier (ResNet18)",
                "latency_ms": 150
            },
            {
                "name": "frequency",
                "description": "FFT frequency domain analysis",
                "latency_ms": 50
            },
            {
                "name": "ela",
                "description": "Error Level Analysis (compression artifacts)",
                "latency_ms": 200
            },
            {
                "name": "gan_artifacts",
                "description": "GAN-specific artifact detection",
                "latency_ms": 75
            },
            {
                "name": "texture",
                "description": "Texture consistency analysis",
                "latency_ms": 100
            }
        ],
        "total_methods": 5,
        "ensemble_method": "average_voting"
    }
```

### 3. Configuration Update

Add to `backend/config/settings.py`:

```python
# Forensic Detection Settings
FORENSIC_DETECTION_ENABLED: bool = True
FORENSIC_MODEL_PATH: str = "./models/forensic_classifier.pt"
FORENSIC_CONFIDENCE_THRESHOLD: float = 0.5
FORENSIC_DEVICE: str = "cuda:0"  # or "cpu"
```

---

## Integration with Existing System

### No Changes to Existing Endpoints

```python
# OLD /detect endpoint - UNCHANGED
@router.post("/detect")
async def detect_route(image: UploadFile = File(...)):
    # Still returns exactly the same format
    return {
        "detected": bool(result["detected"]),
        "confidence": float(result["confidence"]),
    }
```

### New Optional Endpoint

```python
# NEW /detect-advanced endpoint - NON-BREAKING
@router.post("/detect-advanced")
async def detect_advanced(image: UploadFile = File(...)):
    # Returns enhanced format with forensic results
    return {
        "watermark_detected": bool,
        "watermark_confidence": float,
        "is_ai_generated": bool,
        "ai_probability": float,
        "manipulation_risk": str,
        ...
    }
```

---

## Training the Forensic CNN

### Dataset Preparation

```python
# scripts/train_forensic_model.py
import torch
from torch.utils.data import DataLoader, Dataset
import torch.nn as nn
import torch.optim as optim
from torchvision import transforms, models

# Create dataset from:
# - Real images: CelebA, ImageNet, COCO
# - AI-generated: Diffusion outputs, DALL-E, Stable Diffusion

class AIDetectionDataset(Dataset):
    def __init__(self, real_images_dir, ai_images_dir, transform=None):
        self.real_images = load_images(real_images_dir)  # Label: 0
        self.ai_images = load_images(ai_images_dir)      # Label: 1
        self.transform = transform
    
    def __len__(self):
        return len(self.real_images) + len(self.ai_images)
    
    def __getitem__(self, idx):
        if idx < len(self.real_images):
            image = self.real_images[idx]
            label = 0
        else:
            image = self.ai_images[idx - len(self.real_images)]
            label = 1
        
        if self.transform:
            image = self.transform(image)
        
        return image, label

# Train
model = models.resnet18(weights=models.ResNet18_Weights.IMAGENET1K_V1)
model.fc = nn.Linear(512, 2)

optimizer = optim.Adam(model.parameters(), lr=0.001)
criterion = nn.CrossEntropyLoss()

for epoch in range(10):
    for images, labels in train_loader:
        logits = model(images)
        loss = criterion(logits, labels)
        
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

torch.save(model.state_dict(), "./models/forensic_classifier.pt")
```

---

## Performance Expectations

| Metric | Target |
|--------|--------|
| Accuracy (Real vs AI) | >90% |
| Precision | >88% |
| Recall | >92% |
| Inference Latency | <500ms |
| False Positive Rate | <8% |
| False Negative Rate | <4% |

---

## Testing

```python
# tests/test_forensics.py
import pytest
from services.forensic_detector import ForensicDetector

@pytest.fixture
def detector():
    return ForensicDetector()

def test_ai_generated_detection(detector):
    """Test detection of AI-generated images"""
    ai_image = load_test_image("ai_generated.jpg")
    result = detector.detect(ai_image)
    
    assert result.is_ai_generated == True
    assert result.ai_probability > 0.7

def test_real_image_detection(detector):
    """Test real image classification"""
    real_image = load_test_image("real_photo.jpg")
    result = detector.detect(real_image)
    
    assert result.is_ai_generated == False
    assert result.ai_probability < 0.3

def test_method_ensemble(detector):
    """Verify all methods contribute to result"""
    image = load_test_image("test.jpg")
    result = detector.detect(image)
    
    assert len(result.method_scores) == 5
    assert all(0 <= v <= 1 for v in result.method_scores.values())
```

---

## Next Steps

1. Create forensic detector service
2. Add CNN model training script
3. Implement routes
4. Add tests
5. Deploy alongside existing endpoints
6. Monitor accuracy metrics
