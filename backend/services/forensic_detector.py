"""
Hybrid AI Forensic Detection Service
Detects AI-generated images through multiple analysis methods:
- CNN-based classification (pretrained)
- Frequency domain analysis
- Compression artifact detection
- Texture coherence analysis
"""

import warnings
from typing import Dict, Optional, Tuple

import cv2
import numpy as np
from PIL import Image
import torch
from transformers import pipeline

warnings.filterwarnings("ignore", category=UserWarning)


class ForensicDetector:
    """
    Lightweight forensic detector for AI-generated images.
    Works with or without watermark presence.
    """

    def __init__(self, device: str = "cpu"):
        """
        Initialize forensic detector with pretrained model.
        
        Args:
            device: "cpu" or "cuda"
        """
        self.device = device
        self.model = None
        self.classifier = None
        self._init_model()

    def _init_model(self):
        """Initialize pretrained image classification model."""
        try:
            # Load lightweight HuggingFace vision classifier
            # Using a model trained on real vs AI-generated images
            self.classifier = pipeline(
                "image-classification",
                model="Organicknight/real-vs-ai-image-detector",
                device=0 if self.device == "cuda" else -1,
            )
        except Exception as e:
            warnings.warn(f"Could not load pretrained model: {e}. Using fallback methods.")
            self.classifier = None

    def detect_ai_generated(self, image_bgr: np.ndarray) -> Dict:
        """
        Detect if image is AI-generated using hybrid approach.
        
        Args:
            image_bgr: Image in BGR format (OpenCV)
            
        Returns:
            Dict with detection results:
            {
                "ai_generated_probability": float [0, 1],
                "confidence_score": float [0, 1],
                "detection_methods": {
                    "cnn": float,
                    "frequency": float,
                    "compression": float,
                    "texture": float,
                },
                "risk_level": "low" | "medium" | "high"
            }
        """
        try:
            results = {}

            # Method 1: CNN classification
            cnn_score = self._classify_with_cnn(image_bgr)
            results["cnn"] = cnn_score

            # Method 2: Frequency domain analysis
            freq_score = self._analyze_frequency_domain(image_bgr)
            results["frequency"] = freq_score

            # Method 3: Compression artifact detection
            compression_score = self._detect_compression_artifacts(image_bgr)
            results["compression"] = compression_score

            # Method 4: Texture coherence
            texture_score = self._analyze_texture_coherence(image_bgr)
            results["texture"] = texture_score

            # Ensemble: weighted average of methods
            weights = {
                "cnn": 0.4,
                "frequency": 0.25,
                "compression": 0.2,
                "texture": 0.15,
            }

            ai_probability = sum(
                results[method] * weights[method]
                for method in ["cnn", "frequency", "compression", "texture"]
            )

            # Confidence = how much methods agree
            method_scores = list(results.values())
            confidence = 1.0 - (np.std(method_scores) / np.mean(method_scores))
            confidence = np.clip(confidence, 0.0, 1.0)

            # Risk level classification
            if ai_probability > 0.75:
                risk = "high"
            elif ai_probability > 0.5:
                risk = "medium"
            else:
                risk = "low"

            return {
                "ai_generated_probability": float(ai_probability),
                "confidence_score": float(confidence),
                "detection_methods": {k: float(v) for k, v in results.items()},
                "risk_level": risk,
            }

        except Exception as e:
            # Fallback: return low confidence
            return {
                "ai_generated_probability": 0.5,
                "confidence_score": 0.0,
                "detection_methods": {
                    "cnn": 0.5,
                    "frequency": 0.5,
                    "compression": 0.5,
                    "texture": 0.5,
                },
                "risk_level": "medium",
                "error": str(e),
            }

    def _classify_with_cnn(self, image_bgr: np.ndarray) -> float:
        """
        CNN-based classification using pretrained model.
        Returns probability [0, 1] where 1 = AI-generated.
        """
        if self.classifier is None:
            return 0.5

        try:
            # Convert BGR to RGB and to PIL Image
            image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
            pil_image = Image.fromarray(image_rgb)

            # Classify
            results = self.classifier(pil_image)

            # Extract probability for "ai" or "generated" class
            for result in results:
                label = result["label"].lower()
                score = result["score"]

                if "ai" in label or "generated" in label or "fake" in label:
                    return float(score)

            # If no AI label found, return highest score as AI probability
            return float(max(r["score"] for r in results))

        except Exception as e:
            warnings.warn(f"CNN classification failed: {e}")
            return 0.5

    def _analyze_frequency_domain(self, image_bgr: np.ndarray) -> float:
        """
        Analyze frequency domain characteristics.
        AI images often show less high-frequency variation.
        Returns probability [0, 1] where 1 = AI-generated.
        """
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)

            # Compute FFT
            fft = np.fft.fft2(gray)
            fft_shift = np.fft.fftshift(fft)
            magnitude_spectrum = np.abs(fft_shift)

            # Log scale for better visualization/analysis
            log_spectrum = np.log1p(magnitude_spectrum)

            # Calculate high-frequency energy
            h, w = log_spectrum.shape
            center_h, center_w = h // 2, w // 2

            # Define high-frequency region (outer ring)
            y, x = np.ogrid[:h, :w]
            distance = np.sqrt((y - center_h) ** 2 + (x - center_w) ** 2)

            high_freq_mask = distance > max(h, w) * 0.3
            low_freq_mask = distance <= max(h, w) * 0.3

            high_freq_energy = np.sum(log_spectrum[high_freq_mask])
            low_freq_energy = np.sum(log_spectrum[low_freq_mask])

            # AI images: lower high-frequency to low-frequency ratio
            ratio = high_freq_energy / (low_freq_energy + 1e-8)

            # Normalize to [0, 1]
            # Typical range: 0.1 to 1.0, so invert
            ai_prob = 1.0 - np.clip(ratio / 2.0, 0, 1)

            return float(ai_prob)

        except Exception as e:
            warnings.warn(f"Frequency analysis failed: {e}")
            return 0.5

    def _detect_compression_artifacts(self, image_bgr: np.ndarray) -> float:
        """
        Detect JPEG/PNG compression artifacts.
        AI images often have less natural compression patterns.
        Returns probability [0, 1] where 1 = AI-generated.
        """
        try:
            # Apply multiple compression levels and compare
            gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)

            # Detect JPEG compression artifacts (8x8 block patterns)
            block_size = 8
            h, w = gray.shape
            block_variance = []

            for i in range(0, h - block_size, block_size):
                for j in range(0, w - block_size, block_size):
                    block = gray[i : i + block_size, j : j + block_size]
                    variance = np.var(block)
                    block_variance.append(variance)

            # AI images show less block-level consistency
            block_variance = np.array(block_variance)
            cv_ratio = np.std(block_variance) / (np.mean(block_variance) + 1e-8)

            # Normalize
            ai_prob = np.clip(cv_ratio / 10.0, 0, 1)

            return float(ai_prob)

        except Exception as e:
            warnings.warn(f"Compression artifact detection failed: {e}")
            return 0.5

    def _analyze_texture_coherence(self, image_bgr: np.ndarray) -> float:
        """
        Analyze texture coherence patterns.
        AI images often show repetitive or overly smooth textures.
        Returns probability [0, 1] where 1 = AI-generated.
        """
        try:
            gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)

            # Apply Sobel edge detection
            sobel_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
            sobel_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)

            # Edge magnitude
            edges = np.hypot(sobel_x, sobel_y)

            # AI images tend to have smoother transitions
            # Lower edge variance indicates more uniform textures
            edge_variance = np.var(edges)
            edge_mean = np.mean(edges)

            # Ratio indicates smoothness
            smoothness = 1.0 - np.clip(
                edge_variance / (edge_mean + 1e-8) / 100.0, 0, 1
            )

            return float(smoothness)

        except Exception as e:
            warnings.warn(f"Texture coherence analysis failed: {e}")
            return 0.5


def detect_ai_generated(image_bgr: np.ndarray) -> Dict:
    """
    Standalone function for AI generation detection.
    
    Args:
        image_bgr: Image in BGR format (OpenCV)
        
    Returns:
        Detection results dictionary
    """
    detector = ForensicDetector(device="cpu")
    return detector.detect_ai_generated(image_bgr)
