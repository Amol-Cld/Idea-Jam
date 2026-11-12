from __future__ import annotations

from threading import Lock

import torch
from PIL import Image


class ImageGenerator:
    _instance: ImageGenerator | None = None
    _init_lock = Lock()

    def __new__(cls) -> ImageGenerator:
        with cls._init_lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._model_loaded = False
                cls._instance._load_lock = Lock()
        return cls._instance

    def _ensure_model_loaded(self) -> None:
        if self._model_loaded:
            return

        with self._load_lock:
            if self._model_loaded:
                return
            self._load_model()
            self._model_loaded = True

    def _load_model(self) -> None:
        from diffusers import StableDiffusionPipeline

        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        torch_dtype = torch.float16 if self.device == "cuda" else torch.float32

        self.pipe = StableDiffusionPipeline.from_pretrained(
            "runwayml/stable-diffusion-v1-5",
            torch_dtype=torch_dtype,
            use_safetensors=True,
        )
        self.pipe.enable_attention_slicing()

        if self.device == "cuda":
            if hasattr(self.pipe, "enable_model_cpu_offload"):
                try:
                    self.pipe.enable_model_cpu_offload()
                except Exception:
                    self.pipe = self.pipe.to("cuda")
            else:
                self.pipe = self.pipe.to("cuda")

        try:
            self.pipe("warmup", num_inference_steps=1)
        except Exception:
            pass

    def generate(self, prompt: str) -> Image.Image:
        cleaned_prompt = (prompt or "").strip()
        if not cleaned_prompt:
            raise ValueError("Prompt cannot be empty.")

        self._ensure_model_loaded()

        generator = torch.Generator(device=self.device).manual_seed(42)

        with torch.inference_mode():
            if self.device == "cuda":
                with torch.autocast("cuda"):
                    result = self.pipe(
                        prompt=cleaned_prompt,
                        num_inference_steps=25,
                        guidance_scale=7.5,
                        height=512,
                        width=512,
                        generator=generator,
                    )
            else:
                result = self.pipe(
                    prompt=cleaned_prompt,
                    num_inference_steps=25,
                    guidance_scale=7.5,
                    height=512,
                    width=512,
                    generator=generator,
                )

        return result.images[0]
