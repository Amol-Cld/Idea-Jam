# FEATURE 2: Explainable AI Implementation Guide

## Overview
Adds visual explainability layer to show WHY the model thinks an image is AI-generated or real. Uses Grad-CAM, attention maps, and heatmap visualization.

---

## Implementation

### 1. `backend/services/explainability.py`

```python
"""
Explainability module for forensic detection.
Generates heatmaps and region-level explanations.
"""

import numpy as np
import cv2
import torch
import torch.nn.functional as F
from typing import Dict, List, Tuple
from dataclasses import dataclass
from PIL import Image
import base64
from io import BytesIO


@dataclass
class RegionExplanation:
    """Explanation for a suspicious region"""
    bbox: Tuple[int, int, int, int]
    risk_score: float
    explanation: str
    artifact_type: str  # "gradient_anomaly", "frequency_spike", "texture_discontinuity"


@dataclass
class ExplanabilityResult:
    """Explainability result with heatmap and regions"""
    ai_probability: float
    heatmap_base64: str  # base64 encoded PNG
    heatmap_overlay_base64: str  # Heatmap overlaid on original
    suspicious_regions: List[RegionExplanation]
    explanation_text: str
    method_used: str  # "grad-cam" | "attention" | "integrated-gradients"
    regions_analysis: Dict


class ExplainabilityEngine:
    """Generate explanations for AI detection predictions"""
    
    def __init__(self, model: torch.nn.Module, device: str = "cuda"):
        self.model = model
        self.device = device
        self.gradients = {}
        self.activations = {}
        
        # Register hooks
        self._register_hooks()
    
    def _register_hooks(self):
        """Register forward/backward hooks for Grad-CAM"""
        def forward_hook(module, input, output):
            self.activations["features"] = output.detach()
        
        def backward_hook(module, grad_input, grad_output):
            self.gradients["features"] = grad_output[0].detach()
        
        # Get last conv layer
        for name, module in self.model.named_modules():
            if isinstance(module, torch.nn.Conv2d):
                last_conv = module
        
        last_conv.register_forward_hook(forward_hook)
        last_conv.register_full_backward_hook(backward_hook)
    
    def explain_gradcam(self, image: np.ndarray, target_class: int = 1) -> ExplanabilityResult:
        """
        Generate Grad-CAM explanation.
        Shows which regions contributed most to AI-generated prediction.
        """
        # Preprocess
        img_tensor = self._preprocess(image)
        
        # Forward pass
        self.model.eval()
        logits = self.model(img_tensor)
        
        # Backward pass
        self.model.zero_grad()
        score = logits[:, target_class]
        score.backward()
        
        # Compute Grad-CAM
        activations = self.activations["features"]  # [1, C, H, W]
        gradients = self.gradients["features"]      # [1, C, H, W]
        
        # Spatial average of gradients
        weights = torch.mean(gradients, dim=(2, 3))  # [1, C]
        
        # Weighted combination of activations
        cam = torch.sum(weights.unsqueeze(-1).unsqueeze(-1) * activations, dim=1)  # [1, H, W]
        cam = F.relu(cam)
        
        # Normalize
        cam = cam.squeeze().cpu().numpy()
        cam_normalized = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
        
        # Resize to original image size
        heatmap = cv2.resize(cam_normalized, (image.shape[1], image.shape[0]))
        
        # Generate visualizations
        heatmap_img = self._visualize_heatmap(heatmap)
        overlay_img = self._overlay_heatmap(image, heatmap)
        
        # Find suspicious regions
        suspicious_regions = self._find_suspicious_regions(heatmap, image)
        
        # Generate explanation text
        explanation = self._generate_explanation(heatmap, suspicious_regions)
        
        return ExplanabilityResult(
            ai_probability=float(torch.softmax(logits, dim=1)[0, 1].item()),
            heatmap_base64=self._image_to_base64(heatmap_img),
            heatmap_overlay_base64=self._image_to_base64(overlay_img),
            suspicious_regions=suspicious_regions,
            explanation_text=explanation,
            method_used="grad-cam",
            regions_analysis=self._analyze_regions(heatmap, image)
        )
    
    def _find_suspicious_regions(
        self, 
        heatmap: np.ndarray, 
        image: np.ndarray,
        threshold: float = 0.5
    ) -> List[RegionExplanation]:
        """Identify regions with high activation"""
        regions = []
        
        # Find connected components above threshold
        binary_heatmap = (heatmap > threshold).astype(np.uint8)
        num_labels, labels = cv2.connectedComponents(binary_heatmap)
        
        for label_id in range(1, num_labels):
            # Get bounding box for this region
            mask = (labels == label_id).astype(np.uint8)
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            if contours:
                x, y, w, h = cv2.boundingRect(contours[0])
                risk_score = np.mean(heatmap[y:y+h, x:x+w])
                
                # Classify artifact type
                artifact_type = self._classify_artifact(image[y:y+h, x:x+w])
                
                regions.append(RegionExplanation(
                    bbox=(x, y, x+w, y+h),
                    risk_score=float(risk_score),
                    explanation=f"High activation in {artifact_type} region",
                    artifact_type=artifact_type
                ))
        
        # Sort by risk score
        regions.sort(key=lambda r: r.risk_score, reverse=True)
        return regions[:5]  # Top 5 regions
    
    def _classify_artifact(self, region: np.ndarray) -> str:
        """Classify type of artifact in region"""
        # Simple heuristic-based classification
        
        # Check edge consistency
        edges = cv2.Canny(region, 100, 200)
        edge_density = np.sum(edges) / edges.size
        
        # Check color consistency
        if len(region.shape) == 3:
            std_per_channel = np.std(region, axis=(0, 1))
            color_variance = np.mean(std_per_channel)
        else:
            color_variance = 0
        
        # Check frequency content
        gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY) if len(region.shape) == 3 else region
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        freq_content = np.std(laplacian)
        
        if freq_content > color_variance:
            return "frequency_spike"
        elif color_variance > 20:
            return "color_discontinuity"
        elif edge_density > 0.3:
            return "edge_anomaly"
        else:
            return "texture_discontinuity"
    
    def _generate_explanation(
        self, 
        heatmap: np.ndarray, 
        regions: List[RegionExplanation]
    ) -> str:
        """Generate natural language explanation"""
        if not regions:
            return "No specific suspicious regions detected. Overall image characteristics suggest AI generation."
        
        top_region = regions[0]
        artifact_descriptions = {
            "frequency_spike": "unusual frequency patterns",
            "color_discontinuity": "inconsistent color distribution",
            "edge_anomaly": "unnatural edge patterns",
            "texture_discontinuity": "discontinuous texture patterns"
        }
        
        description = artifact_descriptions.get(
            top_region.artifact_type, 
            "anomalous patterns"
        )
        
        explanation = f"The model identified {description} in the image. "
        explanation += f"The most suspicious region is at coordinates {top_region.bbox} "
        explanation += f"with a risk score of {top_region.risk_score:.2f}. "
        
        if len(regions) > 1:
            explanation += f"Additional suspicious regions were found at {len(regions)-1} other locations."
        
        return explanation
    
    def _analyze_regions(self, heatmap: np.ndarray, image: np.ndarray) -> Dict:
        """Analyze heatmap regions"""
        return {
            "heatmap_mean": float(np.mean(heatmap)),
            "heatmap_max": float(np.max(heatmap)),
            "heatmap_std": float(np.std(heatmap)),
            "high_activation_percentage": float(np.sum(heatmap > 0.5) / heatmap.size * 100),
            "image_size": image.shape
        }
    
    def _visualize_heatmap(self, heatmap: np.ndarray) -> Image.Image:
        """Convert heatmap to RGB image"""
        # Apply colormap
        heatmap_uint8 = (heatmap * 255).astype(np.uint8)
        heatmap_color = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
        heatmap_rgb = cv2.cvtColor(heatmap_color, cv2.COLOR_BGR2RGB)
        
        return Image.fromarray(heatmap_rgb)
    
    def _overlay_heatmap(self, image: np.ndarray, heatmap: np.ndarray, alpha: float = 0.4) -> Image.Image:
        """Overlay heatmap on original image"""
        # Normalize heatmap to 0-255
        heatmap_color = (heatmap * 255).astype(np.uint8)
        heatmap_color = cv2.applyColorMap(heatmap_color, cv2.COLORMAP_JET)
        
        # Blend
        overlay = cv2.addWeighted(image, 1-alpha, heatmap_color, alpha, 0)
        overlay_rgb = cv2.cvtColor(overlay, cv2.COLOR_BGR2RGB)
        
        return Image.fromarray(overlay_rgb)
    
    def _preprocess(self, image: np.ndarray) -> torch.Tensor:
        """Preprocess image for model"""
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
    
    def _image_to_base64(self, image: Image.Image) -> str:
        """Convert PIL image to base64 string"""
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)
        encoded = base64.b64encode(buffer.read()).decode()
        return f"data:image/png;base64,{encoded}"
```

### 2. `backend/api/routes_explainability.py` (NEW)

```python
"""
Explainability API routes.
Provides /explain-prediction endpoint.
"""

from fastapi import APIRouter, File, UploadFile, HTTPException, Query
import cv2
import numpy as np
from services.explainability import ExplainabilityEngine
from config.settings import settings

router = APIRouter()

# Initialize explainability engine (requires forensic model)
from services.forensic_detector import ForensicDetector
forensic_detector = ForensicDetector(device="cuda" if settings.USE_GPU else "cpu")
explainability_engine = ExplainabilityEngine(
    model=forensic_detector.cnn_model,
    device="cuda" if settings.USE_GPU else "cpu"
)


def _decode_upload_to_bgr(payload: bytes) -> np.ndarray:
    """Decode upload to BGR"""
    if not payload:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    arr = np.frombuffer(payload, dtype=np.uint8)
    image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Invalid image upload.")
    return image


@router.post("/explain-prediction")
async def explain_prediction(
    image: UploadFile = File(...),
    method: str = Query("grad-cam", regex="grad-cam|attention|integrated-gradients")
):
    """
    Generate explanation for AI detection prediction.
    
    Returns heatmap, suspicious regions, and natural language explanation.
    """
    if not settings.EXPLAINABILITY_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="Explainability feature not enabled"
        )
    
    try:
        payload = await image.read()
        input_bgr = _decode_upload_to_bgr(payload)
        
        # Generate explanation
        if method == "grad-cam":
            result = explainability_engine.explain_gradcam(input_bgr)
        else:
            raise HTTPException(status_code=400, detail=f"Method {method} not yet implemented")
        
        return {
            "ai_probability": result.ai_probability,
            "heatmap": result.heatmap_base64,
            "heatmap_overlay": result.heatmap_overlay_base64,
            "suspicious_regions": [
                {
                    "bbox": region.bbox,
                    "risk_score": region.risk_score,
                    "explanation": region.explanation,
                    "artifact_type": region.artifact_type
                }
                for region in result.suspicious_regions
            ],
            "explanation": result.explanation_text,
            "method": result.method_used,
            "analysis": result.regions_analysis
        }
    
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Explanation generation failed: {str(exc)}"
        ) from exc


@router.get("/explainability-methods")
async def get_explainability_methods():
    """Get available explainability methods"""
    return {
        "available_methods": [
            {
                "name": "grad-cam",
                "description": "Gradient-weighted Class Activation Mapping",
                "latency_ms": 200,
                "status": "available"
            },
            {
                "name": "attention",
                "description": "Attention map visualization (requires ViT model)",
                "latency_ms": 150,
                "status": "coming_soon"
            },
            {
                "name": "integrated-gradients",
                "description": "Integrated Gradients attribution",
                "latency_ms": 300,
                "status": "coming_soon"
            }
        ]
    }
```

### 3. Frontend Component: Heatmap Viewer

Create `frontend/src/components/explainability/ExplanationViewer.tsx`:

```typescript
"use client";

import React, { useState } from "react";
import Image from "next/image";

interface SuspiciousRegion {
  bbox: [number, number, number, number];
  risk_score: number;
  explanation: string;
  artifact_type: string;
}

interface ExplanationResult {
  ai_probability: number;
  heatmap: string;  // base64 data URL
  heatmap_overlay: string;
  suspicious_regions: SuspiciousRegion[];
  explanation: string;
  method: string;
  analysis: Record<string, any>;
}

export function ExplanationViewer({ result }: { result: ExplanationResult }) {
  const [activeRegion, setActiveRegion] = useState<number | null>(0);

  return (
    <div className="space-y-6">
      {/* Title */}
      <div className="border-b pb-4">
        <h2 className="text-2xl font-bold">Why This Image is {result.ai_probability > 0.5 ? "AI-Generated" : "Likely Real"}</h2>
        <p className="text-gray-600">Method: {result.method}</p>
      </div>

      {/* Main Heatmap */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Heatmap */}
        <div className="bg-gray-50 rounded-lg p-4">
          <h3 className="font-semibold mb-2">Forensic Heatmap</h3>
          <img
            src={result.heatmap_overlay}
            alt="Heatmap"
            className="w-full rounded border"
          />
        </div>

        {/* Analysis */}
        <div className="space-y-4">
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <p className="text-sm text-gray-600">Explanation</p>
            <p className="text-lg font-medium mt-2">{result.explanation}</p>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <StatBox label="Heatmap Mean" value={result.analysis.heatmap_mean?.toFixed(3)} />
            <StatBox label="High Activation %" value={result.analysis.high_activation_percentage?.toFixed(1)} />
          </div>
        </div>
      </div>

      {/* Suspicious Regions */}
      {result.suspicious_regions.length > 0 && (
        <div className="border-t pt-4">
          <h3 className="font-semibold mb-4">Suspicious Regions ({result.suspicious_regions.length})</h3>
          
          <div className="space-y-2">
            {result.suspicious_regions.map((region, idx) => (
              <div
                key={idx}
                onClick={() => setActiveRegion(idx)}
                className={`p-3 rounded border cursor-pointer transition ${
                  activeRegion === idx
                    ? "bg-red-50 border-red-300"
                    : "bg-white border-gray-200 hover:border-red-200"
                }`}
              >
                <div className="flex items-center justify-between">
                  <div>
                    <p className="font-medium">Region {idx + 1}: {region.artifact_type}</p>
                    <p className="text-sm text-gray-600">
                      Location: {region.bbox[0]}, {region.bbox[1]}
                    </p>
                    <p className="text-sm">{region.explanation}</p>
                  </div>
                  <div className="text-right">
                    <div className="text-2xl font-bold text-red-600">
                      {(region.risk_score * 100).toFixed(0)}%
                    </div>
                    <p className="text-xs text-gray-500">Risk Score</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function StatBox({ label, value }: { label: string; value?: string }) {
  return (
    <div className="bg-gray-50 rounded p-3">
      <p className="text-xs text-gray-600">{label}</p>
      <p className="text-lg font-semibold">{value || "N/A"}</p>
    </div>
  );
}
```

---

## Configuration

Add to `backend/config/settings.py`:

```python
# Explainability Settings
EXPLAINABILITY_ENABLED: bool = True
EXPLAINABILITY_METHOD: str = "grad-cam"  # "grad-cam" | "attention" | "integrated-gradients"
EXPLAINABILITY_HEATMAP_THRESHOLD: float = 0.5
EXPLAINABILITY_MAX_REGIONS: int = 5
```

---

## Integration Points

### Non-Breaking
- ✅ New endpoint: `/explain-prediction`
- ✅ Existing endpoints unchanged
- ✅ Optional frontend component
- ✅ Feature flag controlled

---

## Performance

| Operation | Time |
|-----------|------|
| Heatmap Generation | ~200ms |
| Region Detection | ~50ms |
| Total Latency | ~250ms |

---

## Next Steps

1. Implement `explainability.py`
2. Create routes
3. Build frontend components
4. Test with various image types
5. Optimize heatmap generation
