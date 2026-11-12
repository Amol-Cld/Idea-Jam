"use client";

import { useEffect, useMemo, useState } from "react";

type DetectResult = { detected: boolean; confidence: number };

type ManipulationRisk = "low" | "medium" | "high";

type DetectAdvancedResult = {
  watermark_detected: boolean;
  watermark_confidence: number;
  ai_generated_probability: number;
  forensic_confidence: number;
  manipulation_risk: ManipulationRisk;
  authenticity_score: number;
  detection_methods: {
    cnn: number;
    frequency: number;
    compression: number;
    texture: number;
  };
};

function toObjectUrl(blob: Blob) {
  return URL.createObjectURL(blob);
}

export default function Home() {
  const [embedFile, setEmbedFile] = useState<File | null>(null);
  const [detectFile, setDetectFile] = useState<File | null>(null);
  const [forensicsFile, setForensicsFile] = useState<File | null>(null);
  const [embedPreviewUrl, setEmbedPreviewUrl] = useState<string | null>(null);
  const [generatedPreviewUrl, setGeneratedPreviewUrl] = useState<string | null>(null);
  const [detectResult, setDetectResult] = useState<DetectResult | null>(null);
  const [forensicsResult, setForensicsResult] = useState<DetectAdvancedResult | null>(null);
  const [healthStatus, setHealthStatus] = useState("Checking backend health...");
  const [prompt, setPrompt] = useState("A futuristic city skyline at sunrise");
  const [pendingAction, setPendingAction] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const busy = useMemo(() => pendingAction !== null, [pendingAction]);

  useEffect(() => {
    let disposed = false;
    (async () => {
      try {
        const response = await fetch("/api/health");
        const payload = (await response.json()) as { status?: string; detail?: string };
        if (!disposed && response.ok && payload.status === "ok") {
          setHealthStatus("Backend connected");
          return;
        }
        if (!disposed) {
          setHealthStatus(payload.detail ?? "Backend unavailable");
        }
      } catch {
        if (!disposed) {
          setHealthStatus("Backend unavailable");
        }
      }
    })();
    return () => {
      disposed = true;
    };
  }, []);

  const embedSourcePreviewUrl = useMemo(() => {
    if (!embedFile) return null;
    return URL.createObjectURL(embedFile);
  }, [embedFile]);

  const detectSourcePreviewUrl = useMemo(() => {
    if (!detectFile) return null;
    return URL.createObjectURL(detectFile);
  }, [detectFile]);

  const forensicsSourcePreviewUrl = useMemo(() => {
    if (!forensicsFile) return null;
    return URL.createObjectURL(forensicsFile);
  }, [forensicsFile]);

  useEffect(() => {
    return () => {
      if (embedSourcePreviewUrl) {
        URL.revokeObjectURL(embedSourcePreviewUrl);
      }
    };
  }, [embedSourcePreviewUrl]);

  useEffect(() => {
    return () => {
      if (detectSourcePreviewUrl) {
        URL.revokeObjectURL(detectSourcePreviewUrl);
      }
    };
  }, [detectSourcePreviewUrl]);

  useEffect(() => {
    return () => {
      if (forensicsSourcePreviewUrl) {
        URL.revokeObjectURL(forensicsSourcePreviewUrl);
      }
    };
  }, [forensicsSourcePreviewUrl]);

  useEffect(() => {
    return () => {
      if (generatedPreviewUrl) {
        URL.revokeObjectURL(generatedPreviewUrl);
      }
    };
  }, [generatedPreviewUrl]);

  useEffect(() => {
    return () => {
      if (embedPreviewUrl) {
        URL.revokeObjectURL(embedPreviewUrl);
      }
    };
  }, [embedPreviewUrl]);

  async function handleDetect() {
    if (!detectFile) {
      setError("Please upload an image first.");
      return;
    }

    setPendingAction("Detecting watermark");
    setError(null);
    try {
      const formData = new FormData();
      formData.set("image", detectFile);
      const response = await fetch("/api/detect", { method: "POST", body: formData });
      const payload = (await response.json()) as DetectResult & { detail?: string };
      if (!response.ok) {
        throw new Error(payload.detail ?? "Detection failed.");
      }
      setDetectResult({
        detected: Boolean(payload.detected),
        confidence: Number(payload.confidence),
      });
    } catch (actionError) {
      setError(actionError instanceof Error ? actionError.message : "Unexpected error.");
    } finally {
      setPendingAction(null);
    }
  }

  async function handleForensicsScan() {
    if (!forensicsFile) {
      setError("Please upload an image for forensic analysis.");
      return;
    }

    setPendingAction("Running forensic analysis");
    setError(null);
    try {
      const formData = new FormData();
      formData.set("image", forensicsFile);
      const response = await fetch("/api/detect-advanced", { method: "POST", body: formData });
      const payload = (await response.json()) as DetectAdvancedResult & { detail?: string };
      if (!response.ok) {
        throw new Error(payload.detail ?? "Forensic analysis failed.");
      }
      setForensicsResult({
        watermark_detected: Boolean(payload.watermark_detected),
        watermark_confidence: Number(payload.watermark_confidence),
        ai_generated_probability: Number(payload.ai_generated_probability),
        forensic_confidence: Number(payload.forensic_confidence),
        manipulation_risk: payload.manipulation_risk,
        authenticity_score: Number(payload.authenticity_score),
        detection_methods: {
          cnn: Number(payload.detection_methods?.cnn ?? 0),
          frequency: Number(payload.detection_methods?.frequency ?? 0),
          compression: Number(payload.detection_methods?.compression ?? 0),
          texture: Number(payload.detection_methods?.texture ?? 0),
        },
      });
    } catch (actionError) {
      setError(actionError instanceof Error ? actionError.message : "Unexpected error.");
    } finally {
      setPendingAction(null);
    }
  }

  async function handleGenerate() {
    if (!prompt.trim()) {
      setError("Prompt cannot be empty.");
      return;
    }

    setPendingAction("Generating watermarked image");
    setError(null);
    try {
      const response = await fetch("/api/generate", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ prompt }),
      });

      if (!response.ok) {
        const payload = (await response.json().catch(() => ({}))) as { detail?: string };
        throw new Error(payload.detail ?? "Generation failed.");
      }

      const blob = await response.blob();
      if (generatedPreviewUrl) URL.revokeObjectURL(generatedPreviewUrl);
      setGeneratedPreviewUrl(toObjectUrl(blob));
    } catch (actionError) {
      setError(actionError instanceof Error ? actionError.message : "Unexpected error.");
    } finally {
      setPendingAction(null);
    }
  }

  async function handleEmbed() {
    if (!embedFile) {
      setError("Please upload an image first.");
      return;
    }

    setPendingAction("Embedding watermark");
    setError(null);
    try {
      const formData = new FormData();
      formData.set("image", embedFile);

      const response = await fetch("/api/embed", { method: "POST", body: formData });
      if (!response.ok) {
        const payload = (await response.json().catch(() => ({}))) as { detail?: string };
        throw new Error(payload.detail ?? "Embedding failed.");
      }

      const blob = await response.blob();
      if (embedPreviewUrl) URL.revokeObjectURL(embedPreviewUrl);
      setEmbedPreviewUrl(toObjectUrl(blob));
    } catch (actionError) {
      setError(actionError instanceof Error ? actionError.message : "Unexpected error.");
    } finally {
      setPendingAction(null);
    }
  }

  return (
    <div className="mx-auto w-full max-w-7xl px-6 py-10">
      <main className="space-y-8">
        <section className="overflow-hidden rounded-4xl border border-white/60 bg-white/85 p-8 shadow-[0_20px_80px_rgba(15,23,42,0.12)] backdrop-blur">
          <div className="flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-3xl">
              <div className="inline-flex items-center rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-xs font-semibold uppercase tracking-[0.22em] text-indigo-700">
                AI image generation with built-in watermarking
              </div>
              <h1 className="mt-4 text-4xl font-semibold tracking-tight text-zinc-950 sm:text-5xl">
                SAW - SEMANTIC AWARE WATERMARKING 
              </h1>
              <p className="mt-4 max-w-2xl text-base leading-7 text-zinc-600">Invisible protection, Indestructible proof</p>
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <StatusCard label="Generate" value="Watermarked by default" />
              <StatusCard label="Detect" value="Confidence-based scan" />
              <StatusCard label="Forensics" value="Hybrid authenticity scan" />
              <StatusCard label="Backend" value={healthStatus} />
            </div>
          </div>
        </section>

        <section className="overflow-hidden rounded-4xl border border-indigo-100 bg-linear-to-br from-indigo-50 via-white to-cyan-50 p-6 shadow-[0_20px_60px_rgba(79,70,229,0.10)]">
          <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-2xl">
              <SectionEyebrow>Primary Flow</SectionEyebrow>
              <h2 className="mt-2 text-2xl font-semibold text-zinc-950">Generate a Watermarked Image</h2>
              <p className="mt-2 text-sm leading-6 text-zinc-600">
                Enter a prompt and the backend will generate an image with the watermark embedded before it is
                returned.
              </p>
            </div>
            <div className="rounded-2xl border border-white/70 bg-white/80 px-4 py-3 text-sm text-zinc-600 shadow-sm">
              Invisible watermarking is applied automatically to generated outputs.
            </div>
          </div>
          <div className="mt-5 flex flex-col gap-3 md:flex-row">
            <input
              value={prompt}
              onChange={(event) => setPrompt(event.target.value)}
              placeholder="Enter a prompt to search"
              className="w-full rounded-2xl border border-white bg-white px-5 py-4 text-sm text-black shadow-sm outline-none ring-0 transition focus:border-indigo-300 focus:shadow-[0_0_0_4px_rgba(99,102,241,0.12)]"
            />
            <button
              type="button"
              disabled={busy}
              onClick={handleGenerate}
              className="rounded-2xl bg-zinc-950 px-6 py-4 text-sm font-medium text-white shadow-lg shadow-zinc-950/15 transition hover:bg-zinc-800 disabled:opacity-60"
            >
              Generate Watermarked Image
            </button>
          </div>
          {generatedPreviewUrl && (
            <div className="mt-6">
              <div className="mb-3 flex justify-end">
                <a
                  href={generatedPreviewUrl}
                  download="saw-generated-watermarked.png"
                  className="rounded-xl bg-emerald-600 px-4 py-2 text-sm font-medium text-white shadow-md shadow-emerald-600/20 transition hover:bg-emerald-500"
                >
                  Download Image
                </a>
              </div>
              <ImageCard
                title="Generated Watermarked Output"
                src={generatedPreviewUrl}
                alt="Generated watermarked image preview"
              />
            </div>
          )}
        </section>

        <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <div className="rounded-4xl border border-white/70 bg-white/90 p-6 shadow-[0_16px_50px_rgba(15,23,42,0.08)] backdrop-blur">
            <SectionEyebrow>Manual Watermarking</SectionEyebrow>
            <h2 className="mt-2 text-2xl font-semibold text-zinc-950">Embed Watermark in Uploaded Image</h2>
            <p className="mt-2 text-sm leading-6 text-zinc-600">
              Upload any image and embed the watermark manually when you want to test your own input.
            </p>
            <label htmlFor="embed-image" className="mt-5 block text-sm font-medium text-zinc-700">
              Upload image
            </label>
            <input
              id="embed-image"
              type="file"
              accept="image/*"
              className="mt-2 block w-full rounded-2xl border border-dashed border-zinc-300 bg-zinc-50 px-3 py-3 text-sm text-black file:mr-3 file:rounded-xl file:border-0 file:bg-zinc-950 file:px-4 file:py-2.5 file:text-white"
              onChange={(event) => {
                setEmbedFile(event.target.files?.[0] ?? null);
                if (embedPreviewUrl) {
                  URL.revokeObjectURL(embedPreviewUrl);
                  setEmbedPreviewUrl(null);
                }
              }}
            />
            <button
              type="button"
              disabled={busy}
              onClick={handleEmbed}
              className="mt-4 rounded-2xl bg-indigo-600 px-5 py-3 text-sm font-medium text-white shadow-lg shadow-indigo-600/20 transition hover:bg-indigo-500 disabled:opacity-60"
            >
              Embed Watermark
            </button>
            <div className="mt-5 grid grid-cols-1 gap-4">
              {embedSourcePreviewUrl && (
                <ImageCard title="Uploaded Source" src={embedSourcePreviewUrl} alt="Uploaded source preview" />
              )}
              {embedPreviewUrl && (
                <ImageCard title="Embedded Output" src={embedPreviewUrl} alt="Embedded image preview" />
              )}
            </div>
          </div>

          <div className="rounded-4xl border border-white/70 bg-white/90 p-6 shadow-[0_16px_50px_rgba(15,23,42,0.08)] backdrop-blur">
            <SectionEyebrow>Verification</SectionEyebrow>
            <h2 className="mt-2 text-2xl font-semibold text-zinc-950">Detect Watermark</h2>
            <p className="mt-2 text-sm leading-6 text-zinc-600">
              Upload an image to check whether the watermark is present and see the confidence score.
            </p>
            <label htmlFor="detect-image" className="mt-5 block text-sm font-medium text-zinc-700">
              Upload image
            </label>
            <input
              id="detect-image"
              type="file"
              accept="image/*"
              className="mt-2 block w-full rounded-2xl border border-dashed border-zinc-300 bg-zinc-50 px-3 py-3 text-sm text-black file:mr-3 file:rounded-xl file:border-0 file:bg-zinc-800 file:px-4 file:py-2.5 file:text-white"
              onChange={(event) => {
                setDetectFile(event.target.files?.[0] ?? null);
                setDetectResult(null);
              }}
            />
            <button
              type="button"
              disabled={busy}
              onClick={handleDetect}
              className="mt-4 rounded-2xl bg-cyan-600 px-5 py-3 text-sm font-medium text-white shadow-lg shadow-cyan-600/20 transition hover:bg-cyan-500 disabled:opacity-60"
            >
              Detect Watermark
            </button>
            {detectResult && (
              <div className="mt-4 rounded-2xl border border-emerald-100 bg-emerald-50/70 p-4 text-sm text-zinc-700">
                <p>
                  Result:{" "}
                  <span className="font-semibold">{detectResult.detected ? "Watermark detected" : "Not detected"}</span>
                </p>
                <p className="mt-1">Confidence: {detectResult.confidence.toFixed(4)}</p>
              </div>
            )}
            <div className="mt-5">
              {detectSourcePreviewUrl && (
                <ImageCard title="Detection Input" src={detectSourcePreviewUrl} alt="Detection input preview" />
              )}
            </div>
          </div>
        </section>

        <section className="overflow-hidden rounded-4xl border border-violet-100 bg-linear-to-br from-violet-50 via-white to-fuchsia-50 p-6 shadow-[0_20px_60px_rgba(124,58,237,0.10)]">
          <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-2xl">
              <SectionEyebrow>Forensic Analysis</SectionEyebrow>
              <h2 className="mt-2 text-2xl font-semibold text-zinc-950">Full Authenticity Scan</h2>
              <p className="mt-2 text-sm leading-6 text-zinc-600">
                Combines watermark detection with AI forensics to produce an authenticity score,
                manipulation risk level, and per-method breakdown.
              </p>
            </div>
            <div className="rounded-2xl border border-white/70 bg-white/80 px-4 py-3 text-sm text-zinc-600 shadow-sm">
              Watermark + CNN, frequency, compression, and texture analysis.
            </div>
          </div>

          <label htmlFor="forensics-image" className="mt-5 block text-sm font-medium text-zinc-700">
            Upload image
          </label>
          <input
            id="forensics-image"
            type="file"
            accept="image/*"
            className="mt-2 block w-full rounded-2xl border border-dashed border-violet-200 bg-white px-3 py-3 text-sm text-black file:mr-3 file:rounded-xl file:border-0 file:bg-violet-700 file:px-4 file:py-2.5 file:text-white"
            onChange={(event) => {
              setForensicsFile(event.target.files?.[0] ?? null);
              setForensicsResult(null);
            }}
          />
          <button
            type="button"
            disabled={busy}
            onClick={handleForensicsScan}
            className="mt-4 rounded-2xl bg-violet-700 px-5 py-3 text-sm font-medium text-white shadow-lg shadow-violet-700/20 transition hover:bg-violet-600 disabled:opacity-60"
          >
            Run Full Authenticity Scan
          </button>

          {forensicsResult && (
            <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-[240px_1fr]">
              <div className="flex flex-col items-center justify-center rounded-3xl border border-white/70 bg-white/90 p-6 shadow-sm">
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-zinc-500">Authenticity Score</p>
                <p
                  className={`mt-3 text-5xl font-semibold tabular-nums ${authenticityScoreColor(forensicsResult.authenticity_score)}`}
                >
                  {forensicsResult.authenticity_score}
                </p>
                <p className="mt-1 text-sm text-zinc-500">out of 100</p>
                <RiskBadge risk={forensicsResult.manipulation_risk} className="mt-4" />
              </div>

              <div className="space-y-4">
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <MetricCard
                    label="Watermark"
                    value={forensicsResult.watermark_detected ? "Detected" : "Not detected"}
                    detail={`Confidence ${(forensicsResult.watermark_confidence * 100).toFixed(1)}%`}
                    accent={forensicsResult.watermark_detected ? "emerald" : "zinc"}
                  />
                  <MetricCard
                    label="AI Generated"
                    value={`${(forensicsResult.ai_generated_probability * 100).toFixed(1)}%`}
                    detail={`Forensic confidence ${(forensicsResult.forensic_confidence * 100).toFixed(1)}%`}
                    accent={
                      forensicsResult.ai_generated_probability > 0.6
                        ? "red"
                        : forensicsResult.ai_generated_probability > 0.4
                          ? "amber"
                          : "emerald"
                    }
                  />
                </div>

                <div className="rounded-3xl border border-white/70 bg-white/90 p-5 shadow-sm">
                  <p className="text-sm font-medium text-zinc-800">Detection Methods</p>
                  <p className="mt-1 text-xs text-zinc-500">Higher values suggest stronger AI-generation signals.</p>
                  <div className="mt-4 space-y-3">
                    <MethodBar label="CNN" value={forensicsResult.detection_methods.cnn} />
                    <MethodBar label="Frequency" value={forensicsResult.detection_methods.frequency} />
                    <MethodBar label="Compression" value={forensicsResult.detection_methods.compression} />
                    <MethodBar label="Texture" value={forensicsResult.detection_methods.texture} />
                  </div>
                </div>
              </div>
            </div>
          )}

          {forensicsSourcePreviewUrl && (
            <div className="mt-6">
              <ImageCard title="Forensics Input" src={forensicsSourcePreviewUrl} alt="Forensics input preview" />
            </div>
          )}
        </section>

        {(pendingAction || error) && (
          <section className="rounded-3xl border border-white/70 bg-white/90 p-5 shadow-[0_12px_40px_rgba(15,23,42,0.08)]">
            {pendingAction && <p className="text-sm font-medium text-zinc-700">{pendingAction}...</p>}
            {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
          </section>
        )}
      </main>
    </div>
  );
}

function SectionEyebrow({ children }: { children: React.ReactNode }) {
  return (
    <p className="text-xs font-semibold uppercase tracking-[0.22em] text-zinc-500">
      {children}
    </p>
  );
}

function StatusCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-white/70 bg-white/90 px-4 py-3 shadow-sm">
      <p className="text-xs font-semibold uppercase tracking-[0.18em] text-zinc-500">{label}</p>
      <p className="mt-2 text-sm font-medium text-zinc-900">{value}</p>
    </div>
  );
}

function ImageCard({ title, src, alt }: { title: string; src: string; alt: string }) {
  return (
    <div className="overflow-hidden rounded-3xl border border-white/70 bg-white shadow-[0_16px_40px_rgba(15,23,42,0.08)]">
      <div className="border-b border-zinc-100 bg-zinc-50/80 px-4 py-3 text-sm font-medium text-zinc-800">{title}</div>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={src} alt={alt} className="h-auto w-full bg-zinc-50 object-contain" />
    </div>
  );
}

function authenticityScoreColor(score: number) {
  if (score >= 75) return "text-emerald-600";
  if (score >= 50) return "text-amber-600";
  return "text-red-600";
}

function RiskBadge({ risk, className = "" }: { risk: ManipulationRisk; className?: string }) {
  const styles: Record<ManipulationRisk, string> = {
    low: "border-emerald-200 bg-emerald-50 text-emerald-700",
    medium: "border-amber-200 bg-amber-50 text-amber-700",
    high: "border-red-200 bg-red-50 text-red-700",
  };
  const labels: Record<ManipulationRisk, string> = {
    low: "Low manipulation risk",
    medium: "Medium manipulation risk",
    high: "High manipulation risk",
  };
  return (
    <span
      className={`inline-flex rounded-full border px-3 py-1 text-xs font-semibold uppercase tracking-wide ${styles[risk]} ${className}`}
    >
      {labels[risk]}
    </span>
  );
}

function MetricCard({
  label,
  value,
  detail,
  accent,
}: {
  label: string;
  value: string;
  detail: string;
  accent: "emerald" | "amber" | "red" | "zinc";
}) {
  const accentStyles = {
    emerald: "border-emerald-100 bg-emerald-50/60",
    amber: "border-amber-100 bg-amber-50/60",
    red: "border-red-100 bg-red-50/60",
    zinc: "border-zinc-100 bg-zinc-50/60",
  };
  return (
    <div className={`rounded-2xl border p-4 ${accentStyles[accent]}`}>
      <p className="text-xs font-semibold uppercase tracking-[0.16em] text-zinc-500">{label}</p>
      <p className="mt-2 text-lg font-semibold text-zinc-900">{value}</p>
      <p className="mt-1 text-xs text-zinc-600">{detail}</p>
    </div>
  );
}

function MethodBar({ label, value }: { label: string; value: number }) {
  const percent = Math.round(Math.min(1, Math.max(0, value)) * 100);
  return (
    <div>
      <div className="mb-1 flex items-center justify-between text-xs text-zinc-600">
        <span className="font-medium text-zinc-700">{label}</span>
        <span className="tabular-nums">{percent}%</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-zinc-100">
        <div
          className="h-full rounded-full bg-violet-500 transition-all"
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  );
}
