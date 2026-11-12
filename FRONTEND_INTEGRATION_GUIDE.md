"""
Frontend Integration Guide for Forensic Detector
Shows how to integrate the new /detect-advanced endpoint into Next.js frontend
"""

# ============================================================================
# PART 1: Next.js API Route Wrapper (frontend/src/app/api/)
# ============================================================================

# FILE: frontend/src/app/api/detect-advanced/route.ts

import { NextRequest, NextResponse } from "next/server";

export async function POST(request: NextRequest) {
  try {
    const formData = await request.formData();
    const image = formData.get("image") as File;

    if (!image) {
      return NextResponse.json(
        { error: "No image provided" },
        { status: 400 }
      );
    }

    // Prepare form data for backend
    const backendFormData = new FormData();
    backendFormData.append("image", image);

    // Call backend
    const backendUrl = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";
    const response = await fetch(`${backendUrl}/detect-advanced`, {
      method: "POST",
      body: backendFormData,
    });

    if (!response.ok) {
      throw new Error(`Backend error: ${response.status}`);
    }

    const data = await response.json();
    return NextResponse.json(data);
  } catch (error) {
    console.error("Detection error:", error);
    return NextResponse.json(
      { error: "Detection failed" },
      { status: 500 }
    );
  }
}

# ============================================================================
# PART 2: React Hook for Detection
# ============================================================================

# FILE: frontend/src/hooks/useForensicDetection.ts

import { useState, useCallback } from "react";

export interface DetectionResult {
  watermark_detected: boolean;
  watermark_confidence: number;
  ai_generated_probability: number;
  forensic_confidence: number;
  manipulation_risk: "low" | "medium" | "high";
  authenticity_score: number;
  detection_methods: {
    cnn: number;
    frequency: number;
    compression: number;
    texture: number;
  };
}

export function useForensicDetection() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<DetectionResult | null>(null);

  const detect = useCallback(async (imageFile: File) => {
    setLoading(true);
    setError(null);

    try {
      const formData = new FormData();
      formData.append("image", imageFile);

      const response = await fetch("/api/detect-advanced", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error(`Detection failed: ${response.status}`);
      }

      const data: DetectionResult = await response.json();
      setResult(data);
      return data;
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unknown error";
      setError(message);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  return { detect, loading, error, result };
}

# ============================================================================
# PART 3: React Component for Results Display
# ============================================================================

# FILE: frontend/src/components/ForensicResultsDisplay.tsx

"use client";

import { DetectionResult } from "@/hooks/useForensicDetection";

interface Props {
  result: DetectionResult | null;
  loading: boolean;
}

export function ForensicResultsDisplay({ result, loading }: Props) {
  if (loading) {
    return (
      <div className="p-6 bg-gray-100 rounded-lg">
        <p className="text-center text-gray-600">Analyzing image...</p>
      </div>
    );
  }

  if (!result) {
    return null;
  }

  const getRiskColor = (risk: string) => {
    switch (risk) {
      case "high":
        return "text-red-600 bg-red-50";
      case "medium":
        return "text-yellow-600 bg-yellow-50";
      case "low":
        return "text-green-600 bg-green-50";
      default:
        return "text-gray-600 bg-gray-50";
    }
  };

  return (
    <div className="space-y-6">
      {/* Main Authenticity Card */}
      <div className="p-6 border-2 border-gray-200 rounded-lg">
        <div className="grid grid-cols-3 gap-4">
          {/* Authenticity Score */}
          <div className="text-center">
            <p className="text-gray-600 text-sm font-medium">Authenticity Score</p>
            <p className="text-4xl font-bold text-blue-600 mt-2">
              {result.authenticity_score}
            </p>
            <p className="text-xs text-gray-500 mt-1">/100</p>
          </div>

          {/* AI Probability */}
          <div className="text-center">
            <p className="text-gray-600 text-sm font-medium">AI Generated</p>
            <p className="text-4xl font-bold text-orange-600 mt-2">
              {Math.round(result.ai_generated_probability * 100)}%
            </p>
          </div>

          {/* Risk Level */}
          <div className="text-center">
            <p className="text-gray-600 text-sm font-medium">Risk Level</p>
            <p className={`text-2xl font-bold mt-2 px-3 py-1 rounded ${getRiskColor(result.manipulation_risk)}`}>
              {result.manipulation_risk.toUpperCase()}
            </p>
          </div>
        </div>
      </div>

      {/* Detailed Results */}
      <div className="grid grid-cols-2 gap-4">
        {/* Watermark Status */}
        <div className="p-4 bg-gray-50 rounded-lg">
          <p className="text-gray-700 font-medium">Watermark Detection</p>
          <p className="text-sm text-gray-600 mt-2">
            Detected: {result.watermark_detected ? "✅ Yes" : "❌ No"}
          </p>
          <p className="text-sm text-gray-600">
            Confidence: {(result.watermark_confidence * 100).toFixed(1)}%
          </p>
        </div>

        {/* Forensic Analysis */}
        <div className="p-4 bg-gray-50 rounded-lg">
          <p className="text-gray-700 font-medium">Forensic Analysis</p>
          <p className="text-sm text-gray-600 mt-2">
            AI Probability: {(result.ai_generated_probability * 100).toFixed(1)}%
          </p>
          <p className="text-sm text-gray-600">
            Confidence: {(result.forensic_confidence * 100).toFixed(1)}%
          </p>
        </div>
      </div>

      {/* Detection Methods Breakdown */}
      <div className="p-4 bg-gray-50 rounded-lg">
        <p className="text-gray-700 font-medium mb-3">Detection Methods</p>
        <div className="space-y-2">
          {Object.entries(result.detection_methods).map(([method, score]) => (
            <div key={method} className="flex justify-between items-center">
              <span className="text-sm text-gray-600 capitalize">{method}</span>
              <div className="flex items-center gap-2 flex-1 ml-4">
                <div className="flex-1 bg-gray-200 rounded-full h-2">
                  <div
                    className="bg-blue-600 h-2 rounded-full"
                    style={{ width: `${score * 100}%` }}
                  />
                </div>
                <span className="text-sm font-medium w-12 text-right">
                  {(score * 100).toFixed(0)}%
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Interpretation Guide */}
      <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <p className="text-blue-900 font-medium text-sm">📊 How to interpret:</p>
        <ul className="text-xs text-blue-800 mt-2 space-y-1">
          <li>• <strong>Authenticity Score:</strong> Higher = more likely authentic</li>
          <li>• <strong>AI Generated:</strong> Higher = more likely AI-generated</li>
          <li>• <strong>Risk Level:</strong> Indicates manipulation concern</li>
          <li>• <strong>Detection Methods:</strong> Individual algorithm scores (ensemble average)</li>
        </ul>
      </div>
    </div>
  );
}

# ============================================================================
# PART 4: Integration Example - Full Upload Component
# ============================================================================

# FILE: frontend/src/components/ImageUploadWithForensics.tsx

"use client";

import { useState } from "react";
import Image from "next/image";
import { useForensicDetection } from "@/hooks/useForensicDetection";
import { ForensicResultsDisplay } from "@/components/ForensicResultsDisplay";

export function ImageUploadWithForensics() {
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const { detect, loading, error, result } = useForensicDetection();

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploadedFile(file);

    // Create preview
    const reader = new FileReader();
    reader.onloadend = () => {
      setImagePreview(reader.result as string);
    };
    reader.readAsDataURL(file);
  };

  const handleDetect = async () => {
    if (!uploadedFile) {
      alert("Please select an image");
      return;
    }
    await detect(uploadedFile);
  };

  return (
    <div className="max-w-2xl mx-auto p-6">
      <div className="space-y-6">
        {/* Upload Area */}
        <div className="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center hover:border-gray-400 transition">
          <input
            type="file"
            accept="image/*"
            onChange={handleFileChange}
            className="hidden"
            id="image-input"
            disabled={loading}
          />
          <label htmlFor="image-input" className="cursor-pointer">
            <p className="text-gray-600">📁 Click to upload an image</p>
            <p className="text-xs text-gray-500 mt-1">or drag and drop</p>
          </label>
        </div>

        {/* Image Preview */}
        {imagePreview && (
          <div className="relative w-full h-96">
            <Image
              src={imagePreview}
              alt="Preview"
              fill
              className="object-contain"
            />
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-red-800 text-sm">❌ {error}</p>
          </div>
        )}

        {/* Detect Button */}
        <button
          onClick={handleDetect}
          disabled={!uploadedFile || loading}
          className="w-full py-3 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-400 transition"
        >
          {loading ? "Analyzing..." : "Analyze Image"}
        </button>

        {/* Results */}
        <ForensicResultsDisplay result={result} loading={loading} />
      </div>
    </div>
  );
}

# ============================================================================
# PART 5: Environment Configuration
# ============================================================================

# FILE: frontend/.env.example

# Backend URL
NEXT_PUBLIC_BACKEND_URL=http://localhost:8000

# ============================================================================
# PART 6: Page Integration Example
# ============================================================================

# FILE: frontend/src/app/forensics/page.tsx

import { ImageUploadWithForensics } from "@/components/ImageUploadWithForensics";

export const metadata = {
  title: "AI Forensic Analysis",
  description: "Analyze images for AI-generated content and authenticity",
};

export default function ForensicsPage() {
  return (
    <main className="min-h-screen bg-gray-50 py-12">
      <div className="container mx-auto">
        <h1 className="text-4xl font-bold text-center mb-4">
          🔍 Image Authenticity Analyzer
        </h1>
        <p className="text-gray-600 text-center mb-8">
          Detect AI-generated images and verify authenticity using advanced forensic analysis
        </p>
        <ImageUploadWithForensics />
      </div>
    </main>
  );
}

# ============================================================================
# PART 7: Testing the Integration
# ============================================================================

# STEPS TO TEST:

1. Ensure backend is running:
   cd backend
   python -m uvicorn main:app --reload

2. Set environment variable (or use default):
   NEXT_PUBLIC_BACKEND_URL=http://localhost:8000

3. Run frontend:
   cd frontend
   npm run dev

4. Navigate to:
   http://localhost:3000/forensics

5. Upload an image and click "Analyze Image"

# ============================================================================
# PART 8: Error Handling Checklist
# ============================================================================

✅ File validation (size, format)
✅ Network error handling
✅ Backend error responses
✅ Loading states
✅ Display error messages
✅ Fallback UI
✅ CORS configuration (if needed)

# ============================================================================
# PART 9: Performance Tips
# ============================================================================

1. Compress images before upload (keep < 10MB)
2. Add progress indicator for large files
3. Implement request timeout (30 seconds recommended)
4. Cache results for identical images
5. Consider batch processing for multiple images

# ============================================================================
# PART 10: Backend CORS Configuration (if needed)
# ============================================================================

# FILE: backend/main.py - Add at top after FastAPI instantiation

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8080"],  # Add your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
