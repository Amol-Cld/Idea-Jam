import cv2
import numpy as np


def attack_crop(image_bgr: np.ndarray, keep_ratio: float = 0.8) -> np.ndarray:
    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Input image is empty or invalid.")

    h, w = image_bgr.shape[:2]
    if h < 2 or w < 2:
        return image_bgr.copy()

    crop_h = max(1, int(h * keep_ratio))
    crop_w = max(1, int(w * keep_ratio))
    y1 = max(0, (h - crop_h) // 2)
    x1 = max(0, (w - crop_w) // 2)
    cropped = image_bgr[y1 : y1 + crop_h, x1 : x1 + crop_w]
    return cv2.resize(cropped, (w, h), interpolation=cv2.INTER_LINEAR)


def attack_compress(image_bgr: np.ndarray, jpeg_quality: int = 30) -> np.ndarray:
    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Input image is empty or invalid.")

    quality = int(np.clip(jpeg_quality, 1, 100))
    ok, encoded = cv2.imencode(".jpg", image_bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise ValueError("JPEG compression failed.")
    decoded = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
    if decoded is None:
        raise ValueError("JPEG decompression failed.")
    return decoded


def attack_noise(image_bgr: np.ndarray, sigma: float = 10.0) -> np.ndarray:
    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Input image is empty or invalid.")

    noise = np.random.normal(0.0, sigma, image_bgr.shape).astype(np.float32)
    noisy = image_bgr.astype(np.float32) + noise
    return np.clip(noisy, 0, 255).astype(np.uint8)


def attack_resize(image_bgr: np.ndarray, scale: float = 0.75) -> np.ndarray:
    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Input image is empty or invalid.")

    h, w = image_bgr.shape[:2]
    scale = float(np.clip(scale, 0.25, 1.5))
    new_w = max(8, int(w * scale))
    new_h = max(8, int(h * scale))
    resized = cv2.resize(image_bgr, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    return cv2.resize(resized, (w, h), interpolation=cv2.INTER_LINEAR)


def attack_rotate(image_bgr: np.ndarray, angle: float = 8.0) -> np.ndarray:
    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Input image is empty or invalid.")

    h, w = image_bgr.shape[:2]
    center = (w / 2.0, h / 2.0)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        image_bgr,
        matrix,
        (w, h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REFLECT101,
    )
    return rotated


def attack_blur(image_bgr: np.ndarray, kernel_size: int = 5) -> np.ndarray:
    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Input image is empty or invalid.")

    k = int(kernel_size)
    if k % 2 == 0:
        k += 1
    k = max(3, k)
    return cv2.GaussianBlur(image_bgr, (k, k), 0)


def attack_brightness(image_bgr: np.ndarray, delta: int = 25) -> np.ndarray:
    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Input image is empty or invalid.")

    adjusted = image_bgr.astype(np.int16) + int(delta)
    return np.clip(adjusted, 0, 255).astype(np.uint8)


ATTACK_HANDLERS = {
    "crop": lambda image: attack_crop(image),
    "compress": lambda image: attack_compress(image, jpeg_quality=30),
    "noise": lambda image: attack_noise(image),
    "resize": lambda image: attack_resize(image, scale=0.75),
    "rotate": lambda image: attack_rotate(image, angle=8.0),
    "blur": lambda image: attack_blur(image, kernel_size=5),
    "brightness": lambda image: attack_brightness(image, delta=25),
}

ATTACK_TYPES = tuple(ATTACK_HANDLERS.keys())
