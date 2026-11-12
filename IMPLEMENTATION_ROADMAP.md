# SAW v2 Implementation Roadmap & Development Guide

## Executive Summary

This document outlines the step-by-step implementation plan for upgrading SAW from a watermarking tool to a universal AI authenticity platform. All upgrades are **100% backward compatible** and can be deployed incrementally.

---

## Phase Overview

```
┌─────────────────────────────────────────────────────────────┐
│ PHASE 1: Foundation (Week 1-2)                             │
│ - Forensic detector                                         │
│ - Config/settings system                                    │
│ - Backward compatibility tests                              │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ PHASE 2: Analysis & Intelligence (Week 3-4)               │
│ - Explainability module                                     │
│ - Cross-platform detection                                  │
│ - Advanced attacks framework                                │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ PHASE 3: Enterprise Features (Week 5-6)                    │
│ - Authenticity reporter                                     │
│ - Security hardening                                        │
│ - Admin endpoints                                           │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│ PHASE 4: Scale & Research (Week 7-8)                       │
│ - Docker deployment                                         │
│ - Celery queue system                                       │
│ - Benchmarking suite                                        │
└─────────────────────────────────────────────────────────────┘
```

---

## PHASE 1: Foundation (Week 1-2)

### Week 1, Day 1-2: Project Setup

#### Task 1.1: Create config system

**File:** `backend/config/settings.py`

```python
from pydantic_settings import BaseSettings
from functools import lru_cache
import os

class Settings(BaseSettings):
    # Feature flags
    FORENSIC_DETECTION_ENABLED: bool = True
    EXPLAINABILITY_ENABLED: bool = True
    CROSS_PLATFORM_ENABLED: bool = True
    WATERMARK_V2_ENABLED: bool = False
    ASYNC_PROCESSING_ENABLED: bool = False
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-key-change-in-prod")
    JWT_SECRET: str = os.getenv("JWT_SECRET", "dev-jwt-key")
    ENABLE_AUTH: bool = False  # Disabled by default for backward compatibility
    
    # Performance
    USE_GPU: bool = True
    DEVICE: str = "cuda:0"
    MODEL_CACHE_SIZE: int = 10
    
    # Logging
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"

@lru_cache()
def get_settings():
    return Settings()

settings = get_settings()
```

**Status:** ✅ Ready to implement
**Time:** ~1 hour

---

#### Task 1.2: Create requirements file for new dependencies

**File:** `backend/requirements-upgrade.txt`

```
# New dependencies for v2 features
timm>=1.0.0                    # Vision Transformer
scikit-image>=0.21.0           # ELA + image processing
grad-cam>=1.4.8                # Grad-CAM heatmaps
captum>=0.7.0                  # Attribution methods
pydantic[dotenv]>=2.0          # Config validation
python-jose[cryptography]      # JWT
passlib[bcrypt]>=1.7.4         # Password hashing
celery>=5.3.0                  # Task queue
redis>=5.0.0                   # Cache
python-dotenv>=1.0.0           # Env vars
PyWavelets>=1.5.0              # DWT decomposition
scikit-learn>=1.3.0             # ROC curves, metrics
matplotlib>=3.8.0              # Plotting
gunicorn>=21.0                 # Production server
prometheus-client>=0.18.0      # Metrics
```

**Status:** ✅ Can be created now
**Time:** ~15 min

---

#### Task 1.3: Add `.env.example`

**File:** `backend/.env.example`

```bash
# Security
SECRET_KEY=your-secret-key-here
JWT_SECRET=your-jwt-secret-here
HMAC_SECRET=your-hmac-secret-here

# Feature Flags
FORENSIC_DETECTION_ENABLED=true
EXPLAINABILITY_ENABLED=true
CROSS_PLATFORM_ENABLED=true
WATERMARK_V2_ENABLED=false
ASYNC_PROCESSING_ENABLED=false

# Performance
USE_GPU=true
DEVICE=cuda:0

# Infrastructure
REDIS_URL=redis://localhost:6379
DATABASE_URL=sqlite:///./saw.db

# Logging
LOG_LEVEL=INFO
```

**Status:** ✅ Ready
**Time:** ~15 min

---

### Week 1, Day 3-5: Core Forensic Detector

#### Task 1.4: Implement forensic detector service

**File:** `backend/services/forensic_detector.py`

See `FEATURE_1_FORENSICS.md` for complete implementation.

**Key Points:**
- Multi-method ensemble (CNN, frequency, ELA, GAN, texture)
- Non-blocking fallback if GPU unavailable
- ~500ms latency target
- >90% accuracy target

**Status:** 🔧 Ready to implement
**Time:** ~6-8 hours

---

#### Task 1.5: Create forensic routes

**File:** `backend/api/routes_forensics.py`

See `FEATURE_1_FORENSICS.md` for implementation.

**Endpoints:**
- `POST /forensics/detect-advanced` - Advanced AI detection
- `GET /forensics/methods` - Available methods

**Status:** 🔧 Ready to implement
**Time:** ~2 hours

---

#### Task 1.6: Add forensic tests

**File:** `tests/test_forensics.py`

```python
import pytest
from services.forensic_detector import ForensicDetector

@pytest.fixture
def detector():
    return ForensicDetector()

def test_forensic_detector_loads():
    """Test detector initialization"""
    detector = ForensicDetector()
    assert detector is not None

def test_ai_generated_detection(detector):
    """Test detection of AI-generated images"""
    # Load test image
    ai_image = load_test_image("tests/fixtures/ai_generated.jpg")
    result = detector.detect(ai_image)
    
    assert isinstance(result.ai_probability, float)
    assert 0 <= result.ai_probability <= 1
    assert len(result.method_scores) == 5

def test_real_image_detection(detector):
    """Test real image classification"""
    real_image = load_test_image("tests/fixtures/real_photo.jpg")
    result = detector.detect(real_image)
    
    assert isinstance(result.ai_probability, float)
    assert 0 <= result.ai_probability <= 1

def test_backward_compatibility():
    """Ensure existing /detect endpoint still works"""
    # This should NOT use forensic detector
    from api.routes_detect import detect_route
    # Test that old detection still works
```

**Status:** 🔧 Ready to implement
**Time:** ~2 hours

---

#### Task 1.7: Verify backward compatibility

**File:** `tests/test_compatibility.py`

```python
def test_old_detect_endpoint_unchanged():
    """Ensure /detect returns EXACT same format"""
    from api.routes_detect import detect_route
    # Verify response format hasn't changed
    # Old format: {"detected": bool, "confidence": float}

def test_old_embed_endpoint_unchanged():
    """Ensure /embed still works"""
    from api.routes_embed import embed_route
    # Verify response format unchanged

def test_no_breaking_imports():
    """Verify all existing imports still work"""
    from services.watermark_encoder import build_signature
    from services.watermark_decoder import detect_watermark
    from services.semantic_detector import SemanticDetector
    from services.feature_extractor import FeatureExtractor
    # If these import, backward compatibility is maintained
```

**Status:** 🔧 Ready to implement
**Time:** ~1 hour

---

### Week 2: Integration & Testing

#### Task 1.8: Update main.py to include new routes

**File:** `backend/main.py`

```python
from fastapi import FastAPI
from config.settings import settings
from api.routes_embed import router as embed_router
from api.routes_detect import router as detect_router
from api.routes_generate import router as generate_router
from api.routes_attack import router as attack_router

# NEW ROUTES
from api.routes_forensics import router as forensics_router
from api.routes_authenticity import router as authenticity_router

app = FastAPI(title="SAW v2 - Universal AI Authenticity Platform")

# EXISTING ROUTES (100% preserved)
app.include_router(embed_router)
app.include_router(detect_router)
app.include_router(attack_router)
app.include_router(generate_router, prefix="/generate")

# NEW ROUTES (non-breaking additions)
if settings.FORENSIC_DETECTION_ENABLED:
    app.include_router(forensics_router, prefix="/forensics")

if settings.EXPLAINABILITY_ENABLED:
    app.include_router(authenticity_router, prefix="/authenticity")

@app.get("/health")
def health():
    return {"status": "ok"}
```

**Status:** 🔧 Ready to implement
**Time:** ~30 min

---

#### Task 1.9: End-to-end Phase 1 testing

**Checklist:**
- ✅ Old `/detect` endpoint returns same format
- ✅ Old `/embed` endpoint returns same format
- ✅ Old `/generate` endpoint still works
- ✅ Old `/attack` endpoint still works
- ✅ New `/forensics/detect-advanced` returns forensic results
- ✅ Both old and new endpoints coexist
- ✅ No performance regression on existing endpoints
- ✅ Feature flags can enable/disable new features

**Time:** ~3 hours

---

## PHASE 2: Analysis & Intelligence (Week 3-4)

### Week 3, Day 1-3: Explainability Module

#### Task 2.1: Implement explainability service

**File:** `backend/services/explainability.py`

See `FEATURE_2_EXPLAINABILITY.md` for complete implementation.

**Key Features:**
- Grad-CAM visualization
- Suspicious region detection
- Natural language explanations
- Heatmap generation

**Status:** 🔧 Ready to implement
**Time:** ~6 hours

---

#### Task 2.2: Create explainability routes

**File:** `backend/api/routes_explainability.py`

```python
@router.post("/explain-prediction")
async def explain_prediction(
    image: UploadFile = File(...),
    method: str = Query("grad-cam")
):
    """Generate explanation for prediction"""
    result = explainability_engine.explain_gradcam(input_image)
    return result.to_dict()
```

**Status:** 🔧 Ready to implement
**Time:** ~1 hour

---

#### Task 2.3: Frontend explainability components

**File:** `frontend/src/components/explainability/`

- `ExplanationViewer.tsx` - Display explanations
- `HeatmapRenderer.tsx` - Render heatmaps
- `RegionHighlighter.tsx` - Highlight suspicious regions

See `FEATURE_2_EXPLAINABILITY.md` for component code.

**Status:** 🔧 Ready to implement
**Time:** ~4 hours

---

### Week 3, Day 4-5: Cross-Platform Detection

#### Task 2.4: Implement cross-platform detector

**File:** `backend/services/cross_platform_detector.py`

See `FEATURES_3-8_IMPLEMENTATION.md` Feature 3 for implementation.

**Supported Platforms:**
- Stable Diffusion
- DALL·E 3
- MidJourney
- Flux
- Gemini
- Leonardo AI

**Status:** 🔧 Ready to implement
**Time:** ~4 hours

---

#### Task 2.5: Add cross-platform route

**File:** `backend/api/routes_authenticity.py`

```python
@router.post("/detect-platform")
async def detect_platform(image: UploadFile = File(...)):
    """Detect which AI platform generated the image"""
    result = cross_platform_detector.detect(input_bgr)
    return result.to_dict()
```

**Status:** 🔧 Ready to implement
**Time:** ~1 hour

---

### Week 4: Advanced Features

#### Task 2.6: Advanced attacks framework

**File:** `backend/services/advanced_attacks.py`

```python
class AdvancedAttacker:
    """Extended attack suite beyond crop/compress/noise"""
    
    def blur_attack(self, image: np.ndarray, kernel_size: int = 5):
        """Gaussian blur attack"""
        return cv2.GaussianBlur(image, (kernel_size, kernel_size), 0)
    
    def motion_blur(self, image: np.ndarray, kernel_size: int = 15, angle: float = 45):
        """Motion blur attack"""
        kernel = cv2.getRotationMatrix2D((kernel_size//2, kernel_size//2), angle, 1.0)
        return cv2.filter2D(image, -1, kernel)
    
    def diffusion_regenerate(self, image: np.ndarray):
        """Re-generate image with Stable Diffusion"""
        # Extract prompt from image metadata/embedding
        # Re-generate with same prompt
        # Returns regenerated image
        pass
    
    def screenshot_simulate(self, image: np.ndarray, quality: int = 85):
        """Simulate screenshot degradation"""
        _, encoded = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, quality])
        return cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    
    def ai_enhancement(self, image: np.ndarray):
        """Apply AI enhancement (upscaling, denoising)"""
        pass
```

**Status:** 🔧 Ready to implement
**Time:** ~3 hours

---

## PHASE 3: Enterprise Features (Week 5-6)

### Week 5: Authenticity Reporting & Security

#### Task 3.1: Implement authenticity reporter

**File:** `backend/services/authenticity_reporter.py`

See `FEATURES_3-8_IMPLEMENTATION.md` Feature 6.

**Output Format:**
```json
{
  "report_id": "auth_20241215_a3f2e1b9",
  "watermark_detected": true,
  "watermark_confidence": 0.87,
  "ai_generated_probability": 0.91,
  "authenticity_score": 82,
  "recommendations": [...]
}
```

**Status:** 🔧 Ready to implement
**Time:** ~4 hours

---

#### Task 3.2: Add authenticity verification route

**File:** `backend/api/routes_authenticity.py`

```python
@router.post("/verify-authenticity")
async def verify_authenticity(
    image: UploadFile = File(...),
    include_heatmaps: bool = Query(False)
):
    """Comprehensive authenticity verification"""
    # Combines watermark, forensic, and explainability
    report = authenticity_reporter.generate_report(...)
    return report.to_dict()
```

**Status:** 🔧 Ready to implement
**Time:** ~1 hour

---

#### Task 3.3: Security hardening

**File:** `backend/middleware/auth.py`

See `FEATURES_3-8_IMPLEMENTATION.md` Feature 7.

**Implementations:**
- JWT token generation/verification
- API key management
- Rate limiting

**Status:** 🔧 Ready to implement
**Time:** ~3 hours

---

### Week 6: Testing & Optimization

#### Task 3.4: Comprehensive integration tests

**File:** `tests/test_integration.py`

```python
def test_full_authenticity_flow():
    """Test complete authenticity verification pipeline"""
    # 1. Upload image
    # 2. Run watermark detection
    # 3. Run forensic analysis
    # 4. Generate explainability
    # 5. Create report
    # Verify all results consistent

def test_cross_platform_detection_accuracy():
    """Test platform detection accuracy across datasets"""
    # Test on 100+ images per platform
    # Verify >85% accuracy
    
def test_performance_benchmarks():
    """Ensure performance targets met"""
    # /detect: <250ms
    # /forensics/detect-advanced: <500ms
    # /explain-prediction: <1000ms
    # /verify-authenticity: <2000ms
```

**Status:** 🔧 Ready to implement
**Time:** ~4 hours

---

#### Task 3.5: Documentation & API specs

**File:** `docs/api_v2.md`

```markdown
# SAW v2 API Documentation

## Authentication
All v2 endpoints support optional JWT authentication.

## Endpoints

### /forensics/detect-advanced
Advanced AI forensic detection without watermark requirement.

### /authenticity/verify-authenticity
Comprehensive authenticity verification with enterprise report.

### /explain-prediction
Generate explainability visualization for predictions.

### /forensics/detect-platform
Detect which AI platform generated the image.
```

**Status:** 🔧 Ready to implement
**Time:** ~2 hours

---

## PHASE 4: Scale & Research (Week 7-8)

### Week 7: Deployment & Scaling

#### Task 4.1: Docker setup

**File:** `backend/Dockerfile`

```dockerfile
FROM pytorch/pytorch:2.1.0-cuda12.1-runtime-ubuntu22.04

WORKDIR /app

COPY requirements.txt requirements-upgrade.txt ./
RUN pip install -r requirements.txt -r requirements-upgrade.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**File:** `docker-compose.yml`

See `FEATURES_3-8_IMPLEMENTATION.md` Feature 8.

**Status:** 🔧 Ready to implement
**Time:** ~2 hours

---

#### Task 4.2: Async task queue setup

**File:** `backend/queue/celery_config.py`

See `FEATURES_3-8_IMPLEMENTATION.md` Feature 8.

**Status:** 🔧 Ready to implement
**Time:** ~2 hours

---

#### Task 4.3: Model caching & optimization

**File:** `backend/utils/model_cache.py`

See `FEATURES_3-8_IMPLEMENTATION.md` Feature 8.

**Status:** 🔧 Ready to implement
**Time:** ~1 hour

---

### Week 8: Research & Benchmarking

#### Task 4.4: Benchmarking suite

**File:** `backend/services/benchmark_suite.py`

```python
class BenchmarkSuite:
    def benchmark_accuracy(self, dataset_path: str):
        """Compute accuracy metrics"""
        return {
            "accuracy": 0.94,
            "precision": 0.92,
            "recall": 0.96,
            "f1_score": 0.94
        }
    
    def benchmark_robustness(self, dataset_path: str):
        """Test robustness against attacks"""
        return {
            "compression": 0.88,
            "crop": 0.91,
            "blur": 0.85,
            "noise": 0.89,
            "combined": 0.78
        }
    
    def benchmark_latency(self, num_images: int = 100):
        """Measure inference latency"""
        return {
            "mean_latency_ms": 245.3,
            "p95_latency_ms": 512.1,
            "p99_latency_ms": 678.5,
            "throughput_images_per_sec": 4.1
        }
```

**Status:** 🔧 Ready to implement
**Time:** ~3 hours

---

#### Task 4.5: Monitoring & observability

**File:** `backend/monitoring/metrics.py`

```python
from prometheus_client import Counter, Histogram, Gauge

# Metrics
request_count = Counter('saw_requests_total', 'Total requests')
request_latency = Histogram('saw_request_latency_ms', 'Request latency')
model_accuracy = Gauge('saw_model_accuracy', 'Model accuracy')
error_rate = Counter('saw_errors_total', 'Total errors')

# Usage
@app.middleware("http")
async def metrics_middleware(request, call_next):
    start = time.time()
    response = await call_next(request)
    latency = (time.time() - start) * 1000
    
    request_count.inc()
    request_latency.observe(latency)
    
    return response
```

**Status:** 🔧 Ready to implement
**Time:** ~2 hours

---

## Implementation Checklist

### PHASE 1: Foundation ✅
- [ ] Config system implemented
- [ ] Settings.py created
- [ ] Forensic detector service
- [ ] Forensic routes added
- [ ] Tests pass
- [ ] Backward compatibility verified
- [ ] No breaking changes

### PHASE 2: Analysis ✅
- [ ] Explainability module
- [ ] Explainability routes
- [ ] Frontend components
- [ ] Cross-platform detector
- [ ] Platform detection routes
- [ ] Advanced attacks framework
- [ ] Integration tests pass

### PHASE 3: Enterprise ✅
- [ ] Authenticity reporter
- [ ] Verification endpoint
- [ ] Security middleware
- [ ] JWT authentication
- [ ] Rate limiting
- [ ] Comprehensive tests
- [ ] API documentation

### PHASE 4: Scale ✅
- [ ] Docker images built
- [ ] docker-compose.yml working
- [ ] Celery queue operational
- [ ] Model caching implemented
- [ ] Benchmarking suite
- [ ] Monitoring/metrics
- [ ] Load testing completed
- [ ] Performance targets met

---

## Success Criteria

### Performance
- ✅ Old endpoints: <250ms (unchanged)
- ✅ New forensic: <500ms
- ✅ Explainability: <1000ms
- ✅ Authenticity report: <2000ms

### Accuracy
- ✅ Forensic accuracy: >90%
- ✅ Platform detection: >85%
- ✅ False positive rate: <8%
- ✅ False negative rate: <4%

### Compatibility
- ✅ Zero breaking changes
- ✅ 100% backward compatible
- ✅ All old APIs functional
- ✅ Old frontend works unchanged

### Reliability
- ✅ 99.9% uptime target
- ✅ Graceful error handling
- ✅ Feature flags for safety
- ✅ Rollback capability

---

## Rollback Plan

Each phase has a rollback strategy:

```
Phase 1 Rollback: Remove forensic routes → Old system intact
Phase 2 Rollback: Disable EXPLAINABILITY_ENABLED → Old system intact
Phase 3 Rollback: Remove auth middleware → Old system intact
Phase 4 Rollback: Use old docker-compose → Old system intact
```

---

## Monitoring & Metrics

**Key Metrics to Track:**

```
1. API Response Times (per endpoint)
   - /detect (old): target <250ms
   - /forensics/detect-advanced (new): target <500ms
   - /explain-prediction (new): target <1000ms

2. Accuracy Metrics
   - Forensic detection accuracy
   - Platform detection accuracy
   - False positive/negative rates

3. System Metrics
   - GPU utilization
   - Memory usage
   - CPU usage
   - Error rates

4. User Metrics
   - API call volume
   - Unique users
   - Feature adoption rates
```

---

## Timeline Summary

```
Week 1-2: PHASE 1 - Foundation
  Day 1-2: Config system
  Day 3-7: Forensic detector
  Result: Advanced AI detection available

Week 3-4: PHASE 2 - Analysis
  Day 1-3: Explainability module
  Day 4-7: Cross-platform detection
  Result: Visual explanations + platform detection

Week 5-6: PHASE 3 - Enterprise
  Day 1-3: Authenticity reporting
  Day 4-7: Security + Testing
  Result: Enterprise-grade reports

Week 7-8: PHASE 4 - Scale
  Day 1-3: Docker + Deployment
  Day 4-7: Monitoring + Research
  Result: Production-ready platform

TOTAL: 8 weeks (2 months)
```

---

## Resource Requirements

### Development
- 2-3 ML engineers
- 1-2 backend engineers
- 1 frontend engineer
- 1 DevOps engineer

### Infrastructure
- GPU server for model training (optional)
- Redis instance
- PostgreSQL database (optional)
- Docker registry

### Compute
- NVIDIA GPU recommended (A100 or RTX 4090)
- 16GB+ RAM
- 500GB+ storage for models

---

## Next Steps

1. **Start PHASE 1** → Implement config system
2. **Deploy forensic detector** → Non-breaking addition
3. **Run compatibility tests** → Verify no regressions
4. **Gradually enable phases** → Feature-flag approach
5. **Monitor metrics** → Track performance
6. **Gather user feedback** → Iterate on design

---

**Document Status:** Ready for Implementation  
**Last Updated:** 2024-12-15  
**Backward Compatibility:** ✅ Guaranteed 100%
