# SAW v2: Quick Start & Code Snippets

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         FRONTEND (Next.js)                          │
│                      Enhanced UI Components                         │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐                │
│  │   Existing   │ │  Authenticity│ │Explainability│               │
│  │   Features   │ │  Dashboard   │ │  Viewer      │               │
│  └──────────────┘ └──────────────┘ └──────────────┘                │
└─────────────────────────────────────────────────────────────────────┘
                               ↓↑
┌─────────────────────────────────────────────────────────────────────┐
│                      BACKEND API (FastAPI)                          │
│                                                                      │
│  EXISTING ROUTES (100% Preserved)       NEW ROUTES (v2 Features)  │
│  ┌──────────────────────────────┐      ┌─────────────────────────┐ │
│  │ /embed                       │      │ /forensics/*            │ │
│  │ /detect                      │      │ /authenticity/*         │ │
│  │ /generate                    │      │ /explain/*              │ │
│  │ /attack                      │      │ /benchmark/*            │ │
│  │ /health                      │      │ /admin/*                │ │
│  └──────────────────────────────┘      └─────────────────────────┘ │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │                     Services Layer                           │  │
│  │                                                              │  │
│  │  EXISTING (Unchanged)        NEW (v2 Enhancement)          │  │
│  │  ├─ watermark_encoder       ├─ forensic_detector           │  │
│  │  ├─ watermark_decoder       ├─ explainability             │  │
│  │  ├─ semantic_detector       ├─ cross_platform_detector    │  │
│  │  ├─ feature_extractor       ├─ authenticity_reporter      │  │
│  │  ├─ image_generator         ├─ advanced_attacks           │  │
│  │  └─ attacks                 ├─ benchmark_suite            │  │
│  │                             └─ watermark_encoder_v2        │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              Infrastructure & Configuration                 │  │
│  │  ├─ Config System (settings.py)                             │  │
│  │  ├─ Feature Flags (enable/disable v2 features)             │  │
│  │  ├─ Security Middleware (auth, rate limiting)              │  │
│  │  ├─ Model Cache (lazy loading)                             │  │
│  │  └─ Monitoring (metrics, logging)                          │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                               ↓↑
┌─────────────────────────────────────────────────────────────────────┐
│                    INFRASTRUCTURE & STORAGE                         │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐               │
│  │  GPU Models  │ │   Redis      │ │  PostgreSQL  │               │
│  │              │ │   (Cache)    │ │  (Optional)  │               │
│  └──────────────┘ └──────────────┘ └──────────────┘               │
│  ┌──────────────┐ ┌──────────────┐                                 │
│  │  Celery      │ │  Monitoring  │                                 │
│  │  Workers     │ │  (Prometheus)│                                 │
│  └──────────────┘ └──────────────┘                                 │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Quick Start: 30-Minute Setup

### Step 1: Install Dependencies (5 min)

```bash
# In backend directory
cd backend

# Install existing dependencies
pip install -r requirements.txt

# Install new v2 dependencies
pip install -r requirements-upgrade.txt
```

### Step 2: Create Config Files (5 min)

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your settings
# (or keep defaults for development)
cat .env
```

### Step 3: Create Settings Module (10 min)

```python
# backend/config/settings.py
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # Feature flags
    FORENSIC_DETECTION_ENABLED: bool = True
    EXPLAINABILITY_ENABLED: bool = True
    CROSS_PLATFORM_ENABLED: bool = True
    WATERMARK_V2_ENABLED: bool = False
    
    # Security
    SECRET_KEY: str = "dev-key-change-in-production"
    JWT_SECRET: str = "dev-jwt-key"
    
    # Performance
    USE_GPU: bool = True
    DEVICE: str = "cuda:0"
    
    class Config:
        env_file = ".env"

@lru_cache()
def get_settings():
    return Settings()

settings = get_settings()
```

### Step 4: Add Forensic Detector (10 min)

```python
# backend/services/forensic_detector.py
# See FEATURE_1_FORENSICS.md for full code

# Copy the ForensicDetector class
# (This is the foundation for all new features)
```

### Step 5: Start Backend

```bash
# Terminal 1: Backend
cd backend
python -m uvicorn main:app --reload

# Terminal 2: Frontend
cd frontend
npm run dev

# Terminal 3: (Optional) Check endpoints
curl http://localhost:8000/health
```

---

## Code Snippets: Quick Integration

### Snippet 1: Using Forensic Detector Directly

```python
from services.forensic_detector import ForensicDetector
import cv2

# Initialize
detector = ForensicDetector(device="cuda:0")

# Load image
image = cv2.imread("test_image.jpg")

# Run detection
result = detector.detect(image)

# Print results
print(f"AI Generated: {result.is_ai_generated}")
print(f"Probability: {result.ai_probability:.2%}")
print(f"Risk Level: {result.manipulation_risk}")
print(f"Confidence: {result.forensic_confidence:.2%}")
```

### Snippet 2: Enhanced Detection Endpoint

```python
# Existing /detect endpoint response (unchanged)
GET /detect
{
  "detected": true,
  "confidence": 0.87
}

# New /detect-advanced endpoint
POST /forensics/detect-advanced
{
  "watermark_detected": true,
  "watermark_confidence": 0.87,
  "is_ai_generated": false,
  "ai_probability": 0.12,
  "manipulation_risk": "low",
  "forensic_confidence": 0.94,
  "detection_methods": ["cnn", "frequency", "ela", "gan_artifacts", "texture"]
}
```

### Snippet 3: Frontend Integration

```typescript
// frontend/src/components/DetectionResults.tsx

async function analyzeImage(file: File) {
  const formData = new FormData();
  formData.append("image", file);
  
  // Old endpoint (still works)
  const oldDetection = await fetch("/api/detect", { 
    method: "POST", 
    body: formData 
  }).then(r => r.json());
  
  // New endpoint (enhanced results)
  const newDetection = await fetch("/api/forensics/detect-advanced", { 
    method: "POST", 
    body: formData 
  }).then(r => r.json());
  
  // Display results
  return {
    basic: oldDetection,      // Simple: {detected, confidence}
    enhanced: newDetection    // Advanced: Multiple methods + risk
  };
}
```

### Snippet 4: Docker Deployment

```bash
# Build images
docker-compose build

# Start services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Stop services
docker-compose down
```

### Snippet 5: Feature Flag Usage

```python
from config.settings import settings

@app.post("/detect-advanced")
async def detect_advanced(image: UploadFile):
    # Feature flag check
    if not settings.FORENSIC_DETECTION_ENABLED:
        raise HTTPException(
            status_code=503,
            detail="Forensic detection not enabled"
        )
    
    # Proceed with detection
    result = forensic_detector.detect(input_image)
    return result.to_dict()
```

### Snippet 6: Async Task Processing

```python
from celery import shared_task

@shared_task
def process_image_async(image_path: str):
    """Long-running detection in background"""
    image = load_image(image_path)
    
    # Heavy computation
    forensic_result = forensic_detector.detect(image)
    explainability_result = explainability_engine.explain_gradcam(image)
    
    # Store results
    store_in_redis(image_path, {
        "forensic": forensic_result,
        "explainability": explainability_result
    })
    
    return {"status": "completed", "image_id": image_path}

# Usage
task = process_image_async.delay("/path/to/image.jpg")
result = task.get()  # Wait for completion
```

---

## Testing Checklist

### Test 1: Backward Compatibility

```bash
# Old endpoints should work unchanged
curl -X POST http://localhost:8000/detect -F "image=@test.jpg"
# Expected: {"detected": bool, "confidence": float}

curl -X POST http://localhost:8000/embed -F "image=@test.jpg"
# Expected: same format as before

curl http://localhost:8000/health
# Expected: {"status": "ok"}
```

### Test 2: New Forensic Endpoint

```bash
curl -X POST http://localhost:8000/forensics/detect-advanced \
  -F "image=@test.jpg"
# Expected: Enhanced response with forensic results
```

### Test 3: Model Correctness

```python
# tests/test_models.py
def test_forensic_model_loads():
    detector = ForensicDetector()
    assert detector is not None

def test_detection_returns_valid_range():
    result = detector.detect(test_image)
    assert 0 <= result.ai_probability <= 1
    assert len(result.method_scores) == 5
```

---

## Configuration Examples

### Development Configuration

```
# .env (development)
SECRET_KEY=dev-secret-key
JWT_SECRET=dev-jwt-key
FORENSIC_DETECTION_ENABLED=true
EXPLAINABILITY_ENABLED=true
USE_GPU=true
DEVICE=cuda:0
LOG_LEVEL=DEBUG
ENABLE_AUTH=false
```

### Production Configuration

```
# .env (production)
SECRET_KEY=${SECURE_RANDOM_SECRET}
JWT_SECRET=${SECURE_RANDOM_JWT}
FORENSIC_DETECTION_ENABLED=true
EXPLAINABILITY_ENABLED=true
USE_GPU=true
DEVICE=cuda:0
LOG_LEVEL=INFO
ENABLE_AUTH=true
RATE_LIMIT_CALLS=100
RATE_LIMIT_PERIOD=60
REDIS_URL=redis://redis:6379
DATABASE_URL=postgresql://user:pass@db:5432/saw
```

---

## Performance Optimization Tips

### 1. GPU Memory Management

```python
# Lazy load models to GPU
class ModelCache:
    def __init__(self):
        self.models = {}
    
    def load_model(self, name: str):
        if name not in self.models:
            self.models[name] = load_and_cache(name, device="cuda:0")
        return self.models[name]

# Usage
cache = ModelCache()
model = cache.load_model("forensic_classifier")
```

### 2. Batch Processing

```python
# Process multiple images efficiently
def process_batch(images: List[np.ndarray], batch_size: int = 32):
    results = []
    for i in range(0, len(images), batch_size):
        batch = images[i:i+batch_size]
        batch_tensor = torch.stack([preprocess(img) for img in batch])
        with torch.no_grad():
            predictions = model(batch_tensor)
        results.extend(predictions)
    return results
```

### 3. Response Caching

```python
# Cache frequent requests in Redis
@cache_response(ttl=3600)  # 1 hour
def get_forensic_methods():
    return {
        "available_methods": [...]
    }
```

### 4. Async Processing for Heavy Tasks

```python
# Move long-running tasks to queue
@router.post("/analyze-batch")
async def analyze_batch(batch_ids: List[str]):
    # Queue batch processing
    for image_id in batch_ids:
        process_image_async.delay(image_id)
    
    return {"status": "queued", "count": len(batch_ids)}
```

---

## Monitoring & Debugging

### View API Metrics

```python
# http://localhost:8000/metrics (Prometheus format)
saw_requests_total{endpoint="/detect"} 1234
saw_request_latency_ms{endpoint="/detect",le="100"} 890
saw_request_latency_ms{endpoint="/detect",le="250"} 1100
saw_request_latency_ms{endpoint="/detect",le="+Inf"} 1234
```

### Debug Slow Requests

```python
# Add timing to request
import time
from fastapi import Request

@app.middleware("http")
async def log_timing(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    latency = (time.time() - start) * 1000
    
    if latency > 1000:  # Log if > 1 second
        print(f"SLOW REQUEST: {request.url} took {latency:.0f}ms")
    
    return response
```

### Check Model Loading

```bash
# Verify models load correctly
python -c "
from services.forensic_detector import ForensicDetector
print('Loading forensic detector...')
detector = ForensicDetector()
print('✓ Model loaded successfully')
"
```

---

## Troubleshooting

### Issue 1: GPU Out of Memory

**Symptom:** `CUDA out of memory` error

**Solution:**
```python
# Reduce batch size
BATCH_SIZE = 8  # Reduce from default

# Or disable GPU
DEVICE = "cpu"  # Use CPU instead
```

### Issue 2: Slow Inference

**Symptom:** Each request takes >2 seconds

**Solution:**
```python
# Enable model caching
MODEL_CACHE = ModelCache()

# Enable GPU inference
DEVICE = "cuda:0"

# Use batch processing
# Process multiple images at once
```

### Issue 3: Out of Sync with Old API

**Symptom:** `/detect` returns different format than before

**Solution:**
```python
# Check that you haven't modified routes_detect.py
# Existing route should be unchanged:
@router.post("/detect")
async def detect_route(image: UploadFile = File(...)):
    result = detect_watermark(input_bgr)
    return {
        "detected": bool(result["detected"]),
        "confidence": float(result["confidence"]),
    }

# New features should be in NEW routes:
@router.post("/forensics/detect-advanced")  # Different path
async def detect_advanced(...):
    ...
```

---

## Files Checklist

### New Files to Create

```
backend/
├── config/
│   └── settings.py                      ← Config system
├── services/
│   ├── forensic_detector.py             ← Feature 1
│   ├── explainability.py                ← Feature 2
│   ├── cross_platform_detector.py       ← Feature 3
│   ├── watermark_encoder_v2.py          ← Feature 4
│   ├── advanced_attacks.py              ← Feature 5
│   ├── authenticity_reporter.py         ← Feature 6
│   └── benchmark_suite.py               ← Feature 9
├── api/
│   ├── routes_forensics.py              ← Feature 1
│   ├── routes_explainability.py         ← Feature 2
│   ├── routes_authenticity.py           ← Features 3,6
│   ├── routes_benchmark.py              ← Feature 9
│   └── middleware/
│       ├── auth.py                      ← Feature 7
│       ├── rate_limit.py                ← Feature 7
│       └── validation.py
├── queue/
│   ├── celery_config.py                 ← Feature 8
│   └── tasks.py                         ← Feature 8
├── utils/
│   ├── model_cache.py                   ← Feature 8
│   ├── redis_client.py                  ← Feature 8
│   └── security.py                      ← Feature 7
├── requirements-upgrade.txt              ← New deps
├── Dockerfile                            ← Feature 8
└── docker-compose.yml                    ← Feature 8
```

### Files NOT to Modify

```
backend/main.py                 (Only add new routes, preserve old)
backend/api/routes_embed.py     (LEAVE UNCHANGED)
backend/api/routes_detect.py    (LEAVE UNCHANGED)
backend/api/routes_generate.py  (LEAVE UNCHANGED)
backend/api/routes_attack.py    (LEAVE UNCHANGED)
backend/services/watermark_encoder.py   (LEAVE UNCHANGED)
backend/services/watermark_decoder.py   (LEAVE UNCHANGED)
backend/services/semantic_detector.py   (LEAVE UNCHANGED)
backend/services/feature_extractor.py   (LEAVE UNCHANGED)
backend/services/image_generator.py     (LEAVE UNCHANGED)
backend/services/attacks.py             (LEAVE UNCHANGED)
```

---

## Summary: What's Preserved

✅ **All existing endpoints work identically:**
- `/detect` - Same response format
- `/embed` - Same response format
- `/generate` - Same functionality
- `/attack` - Same attacks (plus optional new ones)
- `/health` - Same response

✅ **All existing services work unchanged:**
- watermark_encoder
- watermark_decoder
- semantic_detector
- feature_extractor
- image_generator

✅ **All existing imports work:**
```python
from services.watermark_encoder import build_signature
from services.watermark_decoder import detect_watermark
from services.semantic_detector import SemanticDetector
# All these work exactly as before
```

---

## Summary: What's New

🆕 **New detection methods:**
- `/forensics/detect-advanced` - AI forensics
- `/explain-prediction` - Visual explanations
- `/detect-platform` - Platform detection

🆕 **New services:**
- Forensic detector (CNN, frequency, ELA, GAN, texture)
- Explainability engine (Grad-CAM, heatmaps)
- Cross-platform detector (6+ AI platforms)
- Authenticity reporter (enterprise reports)

🆕 **New infrastructure:**
- Docker deployment
- Redis caching
- Celery async tasks
- Security middleware
- Monitoring/metrics

🆕 **All optional and disabled by default:**
```python
FORENSIC_DETECTION_ENABLED=false  # Can enable later
EXPLAINABILITY_ENABLED=false      # Can enable later
CROSS_PLATFORM_ENABLED=false      # Can enable later
```

---

## Next: Getting Started

**Choose your starting point:**

1. **Quick Start** → Run existing system first
   - `cd backend && pip install -r requirements.txt && uvicorn main:app --reload`
   - Verify `/detect` and `/embed` work
   - ✓ This proves nothing broke

2. **Add Feature 1** → Implement forensic detector
   - Create `services/forensic_detector.py`
   - Add `api/routes_forensics.py`
   - Enable in config: `FORENSIC_DETECTION_ENABLED=true`
   - Test with `POST /forensics/detect-advanced`
   - ✓ New feature works alongside old ones

3. **Gradual Rollout** → Enable features one by one
   - Week 1: Feature 1 (forensics)
   - Week 2: Feature 2 (explainability)
   - Week 3: Feature 3 (cross-platform)
   - Week 4+: Features 4-9

---

**Status:** Ready to implement  
**Complexity:** Medium (8 weeks total)  
**Breaking Changes:** None (100% backward compatible)  
**Time Investment:** Minimal (feature flags reduce risk)
