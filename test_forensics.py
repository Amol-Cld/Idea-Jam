#!/usr/bin/env python3
"""
Quick Testing Script for Forensic Detector
Run this after starting the backend to verify implementation
"""

import requests
import json
from pathlib import Path
import sys


BASE_URL = "http://localhost:8000"


def test_hybrid_detection(image_path: str) -> dict:
    """Test hybrid detection endpoint."""
    print(f"\n{'='*60}")
    print(f"Testing: POST /detect-advanced")
    print(f"Image: {image_path}")
    print(f"{'='*60}")

    try:
        with open(image_path, "rb") as f:
            response = requests.post(
                f"{BASE_URL}/detect-advanced",
                files={"image": f},
                timeout=30,
            )

        if response.status_code == 200:
            result = response.json()
            print("\n✅ Response received successfully!")
            print("\nResults:")
            print(f"  • Watermark Detected: {result['watermark_detected']}")
            print(f"  • Watermark Confidence: {result['watermark_confidence']:.2f}")
            print(f"  • AI Generated Probability: {result['ai_generated_probability']:.2f}")
            print(f"  • Forensic Confidence: {result['forensic_confidence']:.2f}")
            print(f"  • Manipulation Risk: {result['manipulation_risk']}")
            print(f"  • Authenticity Score: {result['authenticity_score']}/100")

            print("\nDetection Methods (Individual Scores):")
            for method, score in result["detection_methods"].items():
                print(f"  • {method.upper()}: {score:.2f}")

            return result
        else:
            print(f"\n❌ Error: {response.status_code}")
            print(response.text)
            return None

    except Exception as e:
        print(f"\n❌ Exception: {e}")
        return None


def test_forensics_only(image_path: str) -> dict:
    """Test forensics-only endpoint."""
    print(f"\n{'='*60}")
    print(f"Testing: POST /forensics/analyze")
    print(f"Image: {image_path}")
    print(f"{'='*60}")

    try:
        with open(image_path, "rb") as f:
            response = requests.post(
                f"{BASE_URL}/forensics/analyze",
                files={"image": f},
                timeout=30,
            )

        if response.status_code == 200:
            result = response.json()
            print("\n✅ Response received successfully!")
            print("\nResults:")
            print(f"  • AI Generated Probability: {result['ai_generated_probability']:.2f}")
            print(f"  • Confidence Score: {result['confidence_score']:.2f}")
            print(f"  • Risk Level: {result['risk_level']}")

            print("\nDetection Methods:")
            for method, score in result["detection_methods"].items():
                print(f"  • {method.upper()}: {score:.2f}")

            return result
        else:
            print(f"\n❌ Error: {response.status_code}")
            print(response.text)
            return None

    except Exception as e:
        print(f"\n❌ Exception: {e}")
        return None


def test_old_detect_endpoint(image_path: str) -> dict:
    """Verify backward compatibility: old /detect endpoint still works."""
    print(f"\n{'='*60}")
    print(f"Testing: POST /detect (Original - Backward Compatibility)")
    print(f"Image: {image_path}")
    print(f"{'='*60}")

    try:
        with open(image_path, "rb") as f:
            response = requests.post(
                f"{BASE_URL}/detect",
                files={"image": f},
                timeout=30,
            )

        if response.status_code == 200:
            result = response.json()
            print("\n✅ Original endpoint still works!")
            print(f"  • Detected: {result['detected']}")
            print(f"  • Confidence: {result['confidence']:.2f}")
            print("\n✅ Backward Compatibility: VERIFIED")
            return result
        else:
            print(f"\n❌ Error: {response.status_code}")
            print(response.text)
            return None

    except Exception as e:
        print(f"\n❌ Exception: {e}")
        return None


def test_health_endpoint() -> bool:
    """Check if backend is running."""
    print(f"\n{'='*60}")
    print("Checking backend health...")
    print(f"{'='*60}")

    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            print("✅ Backend is running!")
            return True
        else:
            print(f"❌ Backend returned: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cannot reach backend: {e}")
        print("\nMake sure to start the backend first:")
        print("  cd backend")
        print("  python -m uvicorn main:app --reload")
        return False


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("FORENSIC DETECTOR - TESTING SUITE")
    print("="*60)

    # Check if backend is running
    if not test_health_endpoint():
        sys.exit(1)

    # Find test image
    test_images = list(Path(".").glob("**/*.jpg")) + list(Path(".").glob("**/*.png"))

    if not test_images:
        print("\n⚠️  No test images found in current directory")
        print("Please provide a test image path as argument:")
        print("  python test_forensics.py path/to/image.jpg")
        sys.exit(1)

    test_image = str(test_images[0])
    print(f"\nUsing test image: {test_image}")

    # Run tests
    print("\n" + "="*60)
    print("RUNNING TESTS")
    print("="*60)

    # Test 1: Old endpoint (backward compatibility)
    old_result = test_old_detect_endpoint(test_image)

    # Test 2: Pure forensics
    forensics_result = test_forensics_only(test_image)

    # Test 3: Hybrid detection
    hybrid_result = test_hybrid_detection(test_image)

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    if old_result:
        print("✅ Old /detect endpoint: WORKING")
    else:
        print("❌ Old /detect endpoint: FAILED")

    if forensics_result:
        print("✅ New /forensics/analyze endpoint: WORKING")
    else:
        print("❌ New /forensics/analyze endpoint: FAILED")

    if hybrid_result:
        print("✅ New /detect-advanced endpoint: WORKING")
    else:
        print("❌ New /detect-advanced endpoint: FAILED")

    print("\n" + "="*60)
    if old_result and forensics_result and hybrid_result:
        print("✅ ALL TESTS PASSED - Implementation successful!")
        print("="*60)
    else:
        print("⚠️  Some tests failed - see details above")
        print("="*60)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        # Use provided image path
        test_image = sys.argv[1]
        if not Path(test_image).exists():
            print(f"❌ Image not found: {test_image}")
            sys.exit(1)

        print("\n" + "="*60)
        print("FORENSIC DETECTOR - TESTING SUITE")
        print("="*60)

        if test_health_endpoint():
            print("\n" + "="*60)
            print("RUNNING TESTS")
            print("="*60)
            test_old_detect_endpoint(test_image)
            test_forensics_only(test_image)
            test_hybrid_detection(test_image)
    else:
        main()
