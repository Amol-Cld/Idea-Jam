# SAW Upgrade Architecture
## Semantic-Aware Watermarking → Universal AI Authenticity & Trust Platform

**Document Status:** Architecture Design | Non-Breaking Upgrade  
**Preservation Level:** 100% backward compatibility maintained

---

## 1. SYSTEM OVERVIEW: CURRENT vs UPGRADED

### Current System (v1)
```
Frontend (Next.js) → Backend (FastAPI)
                     ├─ /embed       (DCT watermark embedding)
                     ├─ /detect      (SAW watermark detection only)
                     ├─ /generate    (Stable Diffusion generation)
                     ├─ /attack      (Robustness testing)
                     └─ /health
```

**Single Detection Path:** Watermark → Confidence

### Upgraded System (v2)
```
Frontend (Enhanced Next.js + Explainability UI) → Backend (Modular FastAPI)
                                                   ├─ EXISTING ROUTES (100% preserved)
                                                   │  ├─ /embed
                                                   │  ├─ /detect
                                                   │  ├─ /generate
                                                   │  ├─ /attack
                                                   │  └─ /health
                                                   │
                                                   └─ NEW ROUTES (Non-breaking additions)
                                                      ├─ /detect-advanced (Forensics)
                                                      ├─ /verify-authenticity (Enterprise)
                                                      ├─ /explain-prediction (Grad-CAM)
                                                      ├─ /benchmark (Research)
                                                      └─ /admin/* (Security)
```

**Dual Detection Path:**
1. Watermark Detection (existing) → Confidence
2. Forensic Analysis (new) → AI Probability + Risk
3. Merged Report (new) → Authenticity Score

---

## 2. BACKEND MODULAR ARCHITECTURE

### Phase 1: New Core Services (Non-Breaking)

```
backend/
├── services/
│   ├── EXISTING SERVICES (no changes)
│   │   ├── watermark_encoder.py
│   │   ├── watermark_decoder.py
│   │   ├── semantic_detector.py
│   │   ├── feature_extractor.py
│   │   ├── image_generator.py
│   │   └── attacks.py
│   │
│   └── NEW SERVICES (v2 features)
│       ├── forensic_detector.py          [FEATURE 1 - AI Forensics]
│       ├── explainability.py             [FEATURE 2 - Grad-CAM/Heatmaps]
│       ├── watermark_encoder_v2.py       [FEATURE 4 - DWT+DCT Hybrid]
│       ├── advanced_attacks.py           [FEATURE 5 - Adversarial]
│       ├── authenticity_reporter.py      [FEATURE 6 - Enterprise Reports]
│       ├── benchmark_suite.py            [FEATURE 9 - Benchmarking]
│       ├── adversarial_robustness.py     [FEATURE 5 - Training]
│       └── cross_platform_detector.py    [FEATURE 3 - Multi-Platform]
│
├── config/
│   ├── settings.py                       [FEATURE 7 - Env vars + Security]
│   ├── feature_flags.py                  [Feature toggles]
│   └── model_registry.py                 [Model management]
│
├── api/
│   ├── EXISTING ROUTES (100% preserved)
│   │   ├── routes_embed.py
│   │   ├── routes_detect.py
│   │   ├── routes_generate.py
│   │   └── routes_attack.py
│   │
│   └── NEW ROUTES (v2 APIs - non-breaking)
│       ├── routes_forensics.py           [/detect-advanced]
│       ├── routes_authenticity.py        [/verify-authenticity]
│       ├── routes_explainability.py      [/explain-prediction]
│       ├── routes_benchmark.py           [/benchmark]
│       ├── routes_admin.py               [/admin/*]
│       └── middleware/
│           ├── auth.py                   [JWT + API keys]
│           ├── rate_limit.py             [Rate limiting]
│           └── validation.py             [Request validation]
│
├── ml_models/
│   ├── forensic_classifier.pt            [ResNet18 / ViT]
│   ├── ela_processor.py                  [Error Level Analysis]
│   ├── gan_artifact_detector.py          [GAN artifact detection]
│   ├── texture_analyzer.py               [Texture inconsistency]
│   └── robustness_trainer.py             [Train on attacked samples]
│
├── queue/
│   ├── celery_config.py                  [FEATURE 8 - Async processing]
│   └── tasks.py                          [Long-running jobs]
│
├── utils/
│   ├── model_cache.py                    [Lazy loading + GPU]
│   ├── redis_client.py                   [FEATURE 8 - Redis cache]
│   └── security.py                       [HMAC, JWT, validation]
│
├── main.py                               [Updated to include v2 routes]
└── requirements-upgrade.txt              [New dependencies]
```

---

## 3. NEW DEPENDENCIES

### Add to requirements.txt

```txt
# Forensic Detection
timm>=1.0.0                    # Vision Transformer models
scikit-image                   # ELA + image processing
# opencv-python (already present)

# Explainability
grad-cam>=1.4.8               # Grad-CAM visualization
captum>=0.7.0                 # Attribution methods

# Security
pydantic[dotenv]>=2.0         # Environment validation
python-jose[cryptography]     # JWT tokens
passlib[bcrypt]>=1.7.4        # Password hashing

# Async & Scalability
celery>=5.3.0                 # Task queue
redis>=5.0.0                  # Cache
python-dotenv>=1.0.0          # Env variables

# Monitoring & Benchmarking
scikit-learn                   # ROC curves, confusion matrices
matplotlib                     # Plotting
tensorboard>=2.10.0            # Training monitoring

# Production
gunicorn>=21.0                # WSGI server
prometheus-client>=0.18.0     # Metrics export
```

---

## 4. FEATURE IMPLEMENTATION ROADMAP

### Feature 1: Hybrid AI Forensic Detection ✨

**New Component:** `forensic_detector.py`

**Detection Path:**
```
Image Upload
  ├─ Route: POST /detect (existing - backward compatible)
  │  └─ Return: {detected, confidence}
  │
  └─ Route: POST /detect-advanced (new)
     ├─ Step 1: Check watermark (existing code)
     ├─ Step 2: If no watermark → Run forensics
     │  ├─ CNN classifier (ResNet18/ViT)
     │  ├─ Frequency analysis (FFT spectra)
     │  ├─ Error Level Analysis (ELA)
     │  ├─ GAN artifact detection
     │  └─ Texture inconsistency
     └─ Return: {
        "is_ai_generated": bool,
        "ai_probability": 0.0-1.0,
        "manipulation_risk": "low|medium|high",
        "forensic_confidence": 0.0-1.0,
        "detection_methods": ["cnn", "ela", "texture", ...],
        "watermark_detected": bool,
        "watermark_confidence": 0.0-1.0
     }
```

**Implementation:**
- Train forensic CNN on CIFAR-10 (AI-generated) vs. real images
- Use pre-trained ResNet18 as backbone
- Multi-method voting for robustness
- NO changes to existing `/detect` endpoint

---

### Feature 2: Explainable AI (XAI) 📊

**New Component:** `explainability.py`

**API Extension:**
```
POST /explain-prediction
Input: {
  "image": file,
  "method": "grad-cam" | "attention" | "integrated-gradients"
}

Output: {
  "ai_probability": 0.91,
  "heatmap": base64_encoded_image,
  "suspicious_regions": [
    {"bbox": [x1,y1,x2,y2], "risk_score": 0.85, "type": "artifact"},
    ...
  ],
  "explanation": "High frequency anomalies detected in background region",
  "confidence_per_region": {...}
}
```

**Implementation:**
- Grad-CAM layer visualization
- Attention maps from ViT
- Region-level confidence scores
- Heatmap overlay on original image

---

### Feature 3: Cross-Platform AI Detection 🌐

**New Component:** `cross_platform_detector.py`

**Supported Platforms:**
```
Training data for:
├─ Stable Diffusion
├─ DALL·E 3
├─ MidJourney
├─ Flux
├─ Gemini ImageGen
└─ Leonardo AI
```

**API Extension:**
```
POST /detect-advanced
Output: {
  "is_ai_generated": true,
  "ai_probability": 0.91,
  "likely_source": "diffusion-based" | "transformer-based" | "hybrid",
  "confidence_by_platform": {
    "stable_diffusion": 0.85,
    "dalle": 0.72,
    "midjourney": 0.65,
    ...
  },
  "platform_agnostic_score": 0.88
}
```

**Implementation:**
- Train separate lightweight classifiers per platform
- Ensemble voting mechanism
- Fallback to platform-agnostic detector
- NO breaking changes

---

### Feature 4: Advanced Watermark Robustness 💪

**New Component:** `watermark_encoder_v2.py`

**Hybrid Approach:**
```
Current (v1):       DCT-based embedding
New (v2):          DWT + DCT hybrid
                   ├─ Wavelet decomposition
                   ├─ Multi-frequency embedding
                   └─ Stronger redundancy
```

**Feature Toggle:**
```python
# In config/settings.py
WATERMARK_VERSION = "v1"  # Default (backward compatible)
# Can be switched to "v2" for new embeds
```

**Implementation:**
- `watermark_encoder_v2.py` (NEW - doesn't touch existing code)
- Original `watermark_encoder.py` stays UNCHANGED
- API flag: `POST /embed?watermark_version=v2`
- Decoder auto-detects version

**Robustness Improvements:**
- DWT decomposition before DCT
- Multi-region embedding (5+ regions instead of 1)
- Stronger error correction codes
- Better JPEG compression survival

---

### Feature 5: Adversarial Robustness 🛡️

**New Components:**
- `advanced_attacks.py` - Extended attack suite
- `adversarial_robustness.py` - Training on attacked samples

**Extended Attack Types:**
```
Existing:
├─ crop
├─ compress
└─ noise

New:
├─ blur (Gaussian, motion, box)
├─ diffusion_regeneration (Re-generate with Stable Diffusion)
├─ screenshot_simulation (JPG encode/decode cycles)
├─ ai_enhancement (Upscaling, denoising)
├─ frequency_filtering (High-pass, low-pass)
└─ combined_attacks (sequential chaining)
```

**API Extension:**
```
POST /attack?type=blur|diffusion_regeneration|screenshot_simulation|combined
```

**Training:**
- Generate watermarked images
- Apply all attack types
- Train forensic detector on attacked samples
- Monitor F1-score across attack types

---

### Feature 6: Enterprise Authenticity Report 📋

**New Component:** `authenticity_reporter.py`

**API Endpoint:**
```
POST /verify-authenticity
Input: {
  "image": file,
  "include_heatmaps": true,
  "enterprise_mode": true
}

Output: {
  "watermark_detected": true,
  "watermark_confidence": 0.87,
  "watermark_version": "v1",
  
  "ai_generated_probability": 0.91,
  "manipulation_risk": "medium",
  
  "likely_source": "diffusion-based",
  "platform_probabilities": {
    "stable_diffusion": 0.82,
    "dalle": 0.65,
    ...
  },
  
  "tampered_regions": [
    {
      "bbox": [x1, y1, x2, y2],
      "risk": 0.78,
      "type": "artifact_concentration"
    }
  ],
  
  "authenticity_score": 82,
  "confidence_metrics": {
    "watermark_confidence": 0.87,
    "forensic_confidence": 0.91,
    "overall_confidence": 0.89
  },
  
  "recommendations": [
    "Image shows characteristics of AI generation",
    "Watermark detected (SAW v1)",
    "Consider manual verification due to medium risk"
  ],
  
  "generated_at": "2024-12-15T10:30:00Z",
  "report_id": "auth_20241215_a3f2e1b9"
}
```

**Frontend Display:**
- Verification dashboard
- Confidence meter with color coding
- Heatmap overlay
- Risk assessment banner
- Detailed report download (PDF)

---

### Feature 7: Security Improvements 🔐

**New Components:**
- `config/settings.py` - Environment-based config
- `middleware/auth.py` - JWT + API keys
- `middleware/rate_limit.py` - Rate limiting
- `utils/security.py` - HMAC signing

**Implementation:**

```python
# config/settings.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SECRET_KEY: str  # from env
    JWT_SECRET: str  # from env
    HMAC_SECRET: str  # from env
    
    ENABLE_AUTH: bool = True
    RATE_LIMIT_CALLS: int = 100
    RATE_LIMIT_PERIOD: int = 60  # seconds
    
    DATABASE_URL: str = None  # optional
    REDIS_URL: str = None
    
    class Config:
        env_file = ".env"

# Existing hardcoded key replaced:
# OLD: SECRET_KEY = "hackathon-secret-key"
# NEW: from config.settings import settings
#      SECRET_KEY = settings.SECRET_KEY
```

**Backward Compatibility:**
- Existing API calls work WITHOUT auth (for transition)
- Optional auth middleware can be toggled
- Environment variable defaults to fallback

**Security Upgrades:**
- JWT tokens for stateless auth
- API key management
- Request validation (Pydantic)
- Rate limiting per IP/key
- HMAC signature verification

---

### Feature 8: Scalability 📈

**New Components:**
- `queue/celery_config.py` - Task queue
- `utils/redis_client.py` - Caching + queue
- `utils/model_cache.py` - Lazy loading

**Docker Deployment:**

```yaml
# docker-compose.yml (new)
version: '3.8'
services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - REDIS_URL=redis://redis:6379
    depends_on:
      - redis
      - celery_worker
  
  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
  
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
  
  celery_worker:
    build: ./backend
    command: celery -A queue.celery_config worker --loglevel=info
    environment:
      - REDIS_URL=redis://redis:6379
    depends_on:
      - redis
```

**GPU Optimization:**
```python
# utils/model_cache.py
class ModelCache:
    """Lazy-load models to GPU, cache by device"""
    def __init__(self):
        self.models = {}
    
    def load_model(self, name, device="cuda"):
        if name not in self.models:
            # Load model lazily
            self.models[name] = _load_and_cache(name, device)
        return self.models[name]
```

**Async Processing:**
```python
# queue/tasks.py
from celery import shared_task

@shared_task
def process_forensics_async(image_path: str):
    """Long-running detection pushed to queue"""
    result = forensic_detector.detect(image_path)
    return result
```

---

### Feature 9: Benchmarking & Research 📊

**New Component:** `benchmark_suite.py`

**API Endpoint:**
```
POST /benchmark
Input: {
  "dataset_path": "/data/test_images",
  "metrics": ["accuracy", "f1", "roc", "latency"],
  "test_types": ["saw_generated", "external_ai", "real", "attacked"]
}

Output: {
  "accuracy": 0.94,
  "precision": 0.92,
  "recall": 0.96,
  "f1_score": 0.94,
  
  "roc_curve": base64_image,
  "confusion_matrix": base64_image,
  
  "attack_robustness": {
    "compression": 0.88,
    "crop": 0.91,
    "blur": 0.85,
    "noise": 0.89,
    "combined": 0.78
  },
  
  "inference_metrics": {
    "mean_latency_ms": 245.3,
    "p95_latency_ms": 512.1,
    "throughput_images_per_sec": 4.1
  },
  
  "false_positives": 0.08,
  "false_negatives": 0.04,
  
  "per_platform_detection": {
    "stable_diffusion": {"accuracy": 0.96, "f1": 0.95},
    "dalle": {"accuracy": 0.91, "f1": 0.90},
    ...
  }
}
```

**Metrics Generated:**
- ROC curves with AUC scores
- Confusion matrices
- Per-attack robustness scores
- Latency percentiles
- Throughput analysis
- Cross-platform accuracy

---

## 5. BACKWARD COMPATIBILITY GUARANTEE

### Existing Endpoints: ZERO Changes Required

```
✅ GET /health              → Returns same format
✅ POST /embed              → Returns same format
✅ POST /detect             → Returns same format
✅ POST /attack             → Returns same format
✅ POST /generate           → Returns same format
✅ All existing frontend code works unchanged
```

### Migration Path

**Phase 1 (Compatibility):**
- Deploy new services alongside existing code
- New routes are optional additions
- Old API works exactly as before
- Frontend can call either old or new endpoints

**Phase 2 (Gradual Enhancement):**
- Frontend UI can be enhanced to show new features
- Backend routes added without breaking old ones
- Feature flags control which services run

**Phase 3 (Full Upgrade - Optional):**
- Switch to v2 watermark encoding (optional)
- Enable security middleware (optional)
- Use async processing (optional)

---

## 6. FRONTEND ENHANCEMENTS (Non-Breaking)

### New UI Components (Optional)

```
frontend/src/components/
├── EXISTING COMPONENTS (unchanged)
│   └── *
│
└── NEW COMPONENTS (v2 features)
    ├── authenticity-dashboard/
    │   ├── AuthenticityCard.tsx
    │   ├── ConfidenceMeter.tsx
    │   ├── HeatmapViewer.tsx
    │   ├── RiskIndicator.tsx
    │   └── DetailedReport.tsx
    │
    ├── explainability/
    │   ├── ExplanationViewer.tsx
    │   ├── RegionHighlighter.tsx
    │   └── HeatmapRenderer.tsx
    │
    ├── forensic-analysis/
    │   ├── ForensicResults.tsx
    │   ├── PlatformComparison.tsx
    │   └── MethodBreakdown.tsx
    │
    └── benchmark/
        ├── BenchmarkChart.tsx
        ├── MetricsTable.tsx
        └── PerformanceGraph.tsx
```

### Existing Routes Stay Functional

```typescript
// frontend/src/app/page.tsx
// Existing code works unchanged
// New features added in optional tabs/panels
```

---

## 7. DATABASE SCHEMA (Optional - For Tracking)

```sql
-- Optional: Track verification reports
CREATE TABLE authenticity_reports (
  id UUID PRIMARY KEY,
  image_hash VARCHAR(64),
  watermark_detected BOOLEAN,
  watermark_confidence FLOAT,
  ai_probability FLOAT,
  authenticity_score INT,
  created_at TIMESTAMP,
  forensic_methods JSON
);

CREATE TABLE benchmarks (
  id UUID PRIMARY KEY,
  dataset_name VARCHAR(255),
  accuracy FLOAT,
  f1_score FLOAT,
  attack_type VARCHAR(50),
  metrics JSON,
  created_at TIMESTAMP
);

CREATE TABLE api_keys (
  id UUID PRIMARY KEY,
  key_hash VARCHAR(255) UNIQUE,
  name VARCHAR(255),
  owner VARCHAR(255),
  rate_limit INT,
  created_at TIMESTAMP,
  disabled BOOLEAN DEFAULT FALSE
);
```

---

## 8. DEVELOPMENT WORKFLOW

### Step-by-Step Implementation

```
Week 1: Foundation
├─ Feature 1: Forensic detector (separate service)
├─ Feature 7: Security setup (config + env vars)
└─ Test /detect-advanced endpoint

Week 2: Explainability & Robustness
├─ Feature 2: Grad-CAM implementation
├─ Feature 5: Advanced attacks
└─ Test /explain-prediction endpoint

Week 3: Enterprise & Cross-Platform
├─ Feature 3: Cross-platform detector
├─ Feature 6: Authenticity reporter
└─ Test /verify-authenticity endpoint

Week 4: Scalability & Research
├─ Feature 8: Docker + Celery
├─ Feature 9: Benchmarking suite
└─ Comprehensive testing

Week 5: Enhancement & Polish
├─ Feature 4: Watermark v2 (optional)
├─ Frontend UI updates
└─ Performance optimization
```

---

## 9. TESTING STRATEGY

### Backward Compatibility Tests

```python
# tests/test_compatibility.py
def test_old_detect_endpoint_unchanged():
    """Ensure /detect returns exact same format"""
    # upload image
    # call POST /detect
    # assert response format == old format

def test_old_embed_endpoint_unchanged():
    """Ensure /embed returns exact same format"""
    # ... similar

def test_no_breaking_changes_in_imports():
    """Ensure existing code still imports"""
    from services.watermark_encoder import build_signature  # should work
    from services.watermark_decoder import detect_watermark  # should work
```

### New Feature Tests

```python
# tests/test_features.py
def test_forensic_detector():
    """Test new forensic detection"""
    # call POST /detect-advanced
    # verify ai_probability, manipulation_risk fields

def test_explainability():
    """Test Grad-CAM output"""
    # call POST /explain-prediction
    # verify heatmap generation

def test_cross_platform():
    """Test multi-platform detection"""
    # test detection accuracy per platform
```

---

## 10. DEPLOYMENT CHECKLIST

### Pre-Deployment
- [ ] All new tests pass
- [ ] Backward compatibility verified
- [ ] Environment variables configured
- [ ] Model weights downloaded
- [ ] Docker images built
- [ ] Performance benchmarks acceptable

### Deployment
- [ ] Backend: Deploy new services (no downtime)
- [ ] Frontend: Optional UI updates
- [ ] Enable feature flags gradually
- [ ] Monitor error rates
- [ ] Verify existing endpoints work

### Post-Deployment
- [ ] Run compatibility tests
- [ ] Check API response times
- [ ] Monitor GPU utilization
- [ ] Gather telemetry
- [ ] Gradually enable new features for users

---

## 11. CONFIGURATION FILE EXAMPLES

### `.env.example`

```bash
# Core Settings
SECRET_KEY=your-secret-key-here
JWT_SECRET=your-jwt-secret-here
HMAC_SECRET=your-hmac-secret-here

# API Security
ENABLE_AUTH=false
RATE_LIMIT_CALLS=100
RATE_LIMIT_PERIOD=60

# Infrastructure
REDIS_URL=redis://localhost:6379
DATABASE_URL=sqlite:///./test.db

# Model Paths
YOLO_MODEL_PATH=./yolov8n.pt
FORENSIC_MODEL_PATH=./models/forensic_classifier.pt

# Feature Flags
FORENSIC_DETECTION_ENABLED=true
EXPLAINABILITY_ENABLED=true
CROSS_PLATFORM_DETECTION_ENABLED=true
WATERMARK_V2_ENABLED=false
ASYNC_PROCESSING_ENABLED=false

# GPU
DEVICE=cuda:0
MODEL_CACHE_SIZE=10

# Logging
LOG_LEVEL=INFO
```

---

## 12. SUCCESS METRICS

### Performance KPIs
- ✅ Old API latency: <250ms (unchanged)
- ✅ New forensic detector: <500ms
- ✅ Explainability: <1000ms
- ✅ Authenticity report: <2000ms
- ✅ Forensic accuracy: >90%
- ✅ Attack robustness: >85% (all attack types)

### System KPIs
- ✅ Zero breaking changes
- ✅ 100% backward compatibility
- ✅ All existing endpoints functional
- ✅ <5% false positive rate (real images)
- ✅ <10% false negative rate (AI-generated)

---

## 13. NEXT STEPS

1. **Immediate:** Create new service modules (no modifications to existing code)
2. **Week 1:** Implement forensic detector (Feature 1)
3. **Week 2:** Add explainability layer (Feature 2)
4. **Ongoing:** Gradually add remaining features with feature flags
5. **Testing:** Run compatibility tests after each feature addition
6. **Monitoring:** Track latency and accuracy metrics
7. **Scaling:** Enable async processing as needed

---

**Key Principle:** ⚡ **Zero Breaking Changes**  
All upgrades are additive. Existing functionality preserved.  
New features deployed as optional enhancements.

---

**Document Last Updated:** 2024-12-15  
**Upgrade Version:** v2.0-beta  
**Backward Compatibility:** ✅ Guaranteed
