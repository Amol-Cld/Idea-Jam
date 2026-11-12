import hashlib
from typing import List, NamedTuple, Tuple

import cv2
import numpy as np


# --- Payload layout ---
LOGICAL_BIT_LENGTH = 64
SYNC_BIT_LENGTH = 16
ECC_BIT_LENGTH = 16
CODED_BIT_LENGTH = LOGICAL_BIT_LENGTH + ECC_BIT_LENGTH

# --- Tiled DCT embed (Phase B) ---
BLOCK_SIZE = 8
DCT_COEFF_MIN = 1
DCT_COEFF_MAX = 5
DEFAULT_EMBED_ALPHA = 5.0
SYNC_ALPHA_MULTIPLIER = 1.5
DEFAULT_REDUNDANCY = 6
# --- Phase C: adaptive strength + geometric detect views ---
ALPHA_MIN_RATIO = 0.70
ALPHA_MAX_RATIO = 1.50
FLAT_VARIANCE = 35.0
HIGH_EDGE_MEAN = 55.0
DETECT_GEOMETRIC_SCALES = (1.0, 0.92, 1.08)
BIT_LENGTH = LOGICAL_BIT_LENGTH


class EmbedSlot(NamedTuple):
    bit_index: int
    block_y: int
    block_x: int
    coeff_y: int
    coeff_x: int


def image_to_bytes(image_bgr: np.ndarray, ext: str = ".png") -> bytes:
    ok, encoded = cv2.imencode(ext, image_bgr)
    if not ok:
        raise ValueError("Failed to encode image.")
    return encoded.tobytes()


def build_signature(embedding: np.ndarray, secret_key: str) -> str:
    vector = np.asarray(embedding, dtype=np.float32).flatten()
    if vector.size == 0:
        raise ValueError("Embedding is empty or invalid.")

    norm = float(np.linalg.norm(vector))
    if norm > 0:
        vector = vector / norm

    sampled_indices = np.linspace(0, vector.size - 1, LOGICAL_BIT_LENGTH, dtype=int)
    sampled_values = vector[sampled_indices]
    adaptive_threshold = float(np.mean(sampled_values) + (len(secret_key) % 3 - 1) * 0.01)
    bits = [1 if value >= adaptive_threshold else 0 for value in sampled_values]

    packed = bytearray()
    for start in range(0, LOGICAL_BIT_LENGTH, 8):
        byte_value = 0
        for bit in bits[start : start + 8]:
            byte_value = (byte_value << 1) | bit
        packed.append(byte_value)
    return packed.hex()


def signature_to_bits(signature: str) -> List[int]:
    raw = bytes.fromhex(signature)
    bits: List[int] = []
    for byte in raw:
        for shift in range(7, -1, -1):
            bits.append((byte >> shift) & 1)
    return bits


def build_sync_bits(secret_key: str) -> List[int]:
    digest = hashlib.sha256(secret_key.encode()).hexdigest()
    return signature_to_bits(digest)[:SYNC_BIT_LENGTH]


def build_payload_bits(embedding_signature: str, secret_key: str) -> List[int]:
    sync = build_sync_bits(secret_key)
    semantic = signature_to_bits(embedding_signature)
    return sync + semantic[: LOGICAL_BIT_LENGTH - SYNC_BIT_LENGTH]


def _bits_to_bytes(bits: List[int]) -> bytes:
    packed = bytearray()
    for start in range(0, len(bits), 8):
        byte_value = 0
        for bit in bits[start : start + 8]:
            byte_value = (byte_value << 1) | bit
        packed.append(byte_value)
    return bytes(packed)


def _bytes_to_bits(data: bytes) -> List[int]:
    bits: List[int] = []
    for byte in data:
        for shift in range(7, -1, -1):
            bits.append((byte >> shift) & 1)
    return bits


def encode_payload_with_ecc(logical_bits: List[int], secret_key: str) -> List[int]:
    """Append keyed checksum bits for error detection after majority voting."""
    if len(logical_bits) != LOGICAL_BIT_LENGTH:
        raise ValueError(f"Expected {LOGICAL_BIT_LENGTH} logical bits.")

    payload_bytes = _bits_to_bytes(logical_bits)
    digest = hashlib.sha256(payload_bytes + secret_key.encode()).digest()
    ecc_bits = _bytes_to_bits(digest[: ECC_BIT_LENGTH // 8])[:ECC_BIT_LENGTH]
    return logical_bits + ecc_bits


def ecc_match_score(coded_bits: List[int], secret_key: str) -> float:
    if len(coded_bits) < CODED_BIT_LENGTH:
        return 0.0
    logical = coded_bits[:LOGICAL_BIT_LENGTH]
    expected = encode_payload_with_ecc(logical, secret_key)[LOGICAL_BIT_LENGTH:]
    actual = coded_bits[LOGICAL_BIT_LENGTH:CODED_BIT_LENGTH]
    return float(np.mean([1.0 if a == b else 0.0 for a, b in zip(actual, expected)]))


def _schedule_seed(secret_key: str, width: int, height: int) -> int:
    token = f"{secret_key}:phase-b:{width}x{height}"
    return int(hashlib.sha256(token.encode()).hexdigest()[:16], 16)


def _low_freq_coefficients() -> List[Tuple[int, int]]:
    return [
        (y, x)
        for y in range(DCT_COEFF_MIN, DCT_COEFF_MAX + 1)
        for x in range(DCT_COEFF_MIN, DCT_COEFF_MAX + 1)
    ]


def build_embed_schedule(
    width: int,
    height: int,
    coded_bit_count: int,
    redundancy: int,
    secret_key: str,
) -> List[EmbedSlot]:
    """
    Keyed pseudo-random spread: each coded bit is embedded in `redundancy`
    distinct 8x8 blocks at low-frequency DCT indices.
    """
    blocks_x = max(1, width // BLOCK_SIZE)
    blocks_y = max(1, height // BLOCK_SIZE)
    num_blocks = blocks_x * blocks_y
    total_slots = coded_bit_count * redundancy

    rng = np.random.default_rng(_schedule_seed(secret_key, width, height))
    block_ids = rng.permutation(num_blocks)
    if total_slots > num_blocks:
        block_ids = np.resize(block_ids, total_slots)

    coefficients = _low_freq_coefficients()
    coeff_ids = rng.integers(0, len(coefficients), size=total_slots)

    schedule: List[EmbedSlot] = []
    for slot in range(total_slots):
        bit_index = slot // redundancy
        block_id = int(block_ids[slot])
        block_y = block_id // blocks_x
        block_x = block_id % blocks_x
        coeff_y, coeff_x = coefficients[int(coeff_ids[slot])]
        schedule.append(EmbedSlot(bit_index, block_y, block_x, coeff_y, coeff_x))
    return schedule


def _embed_strength(alpha: float, bit_index: int) -> float:
    if bit_index < SYNC_BIT_LENGTH:
        return alpha * SYNC_ALPHA_MULTIPLIER
    return alpha


def _modify_dct_coeff(value: float, bit: int, strength: float) -> float:
    if bit == 1:
        return abs(value) + strength
    return -abs(value) - strength


def _compute_block_alpha_weights(luminance: np.ndarray) -> np.ndarray:
    """Texture-aware alpha multipliers: stronger in textured blocks, weaker on flat/edge-heavy blocks."""
    height, width = luminance.shape
    blocks_y = max(1, height // BLOCK_SIZE)
    blocks_x = max(1, width // BLOCK_SIZE)
    weights = np.ones((blocks_y, blocks_x), dtype=np.float32)

    for block_y in range(blocks_y):
        y0 = block_y * BLOCK_SIZE
        y1 = min(height, y0 + BLOCK_SIZE)
        for block_x in range(blocks_x):
            x0 = block_x * BLOCK_SIZE
            x1 = min(width, x0 + BLOCK_SIZE)
            block = luminance[y0:y1, x0:x1]
            if block.size == 0:
                continue

            variance = float(np.var(block))
            gx = cv2.Sobel(block, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(block, cv2.CV_32F, 0, 1, ksize=3)
            edge_mean = float(np.mean(np.hypot(gx, gy)))

            if edge_mean >= HIGH_EDGE_MEAN:
                weights[block_y, block_x] = ALPHA_MIN_RATIO
            elif variance <= FLAT_VARIANCE:
                weights[block_y, block_x] = 0.85
            else:
                texture = float(np.clip(variance / 450.0, 0.0, 1.0))
                weights[block_y, block_x] = ALPHA_MIN_RATIO + texture * (ALPHA_MAX_RATIO - ALPHA_MIN_RATIO)

    return weights


def _embed_bits_tiled(
    luminance: np.ndarray,
    coded_bits: List[int],
    schedule: List[EmbedSlot],
    alpha: float,
    block_weights: np.ndarray | None = None,
) -> np.ndarray:
    output = luminance.copy()
    height, width = output.shape
    blocks_x = width // BLOCK_SIZE
    blocks_y = height // BLOCK_SIZE

    for slot in schedule:
        if slot.block_y >= blocks_y or slot.block_x >= blocks_x:
            continue

        bit = coded_bits[slot.bit_index]
        strength = _embed_strength(alpha, slot.bit_index)
        if block_weights is not None:
            strength *= float(block_weights[slot.block_y, slot.block_x])

        y0 = slot.block_y * BLOCK_SIZE
        x0 = slot.block_x * BLOCK_SIZE
        block = output[y0 : y0 + BLOCK_SIZE, x0 : x0 + BLOCK_SIZE]
        if block.shape[0] != BLOCK_SIZE or block.shape[1] != BLOCK_SIZE:
            continue

        dct = cv2.dct(block)
        dct[slot.coeff_y, slot.coeff_x] = _modify_dct_coeff(
            float(dct[slot.coeff_y, slot.coeff_x]),
            bit,
            strength,
        )
        output[y0 : y0 + BLOCK_SIZE, x0 : x0 + BLOCK_SIZE] = cv2.idct(dct)

    return output


def _extract_soft_votes_tiled(
    luminance: np.ndarray,
    schedule: List[EmbedSlot],
    coded_bit_count: int,
    alpha: float,
) -> List[float]:
    height, width = luminance.shape
    blocks_x = width // BLOCK_SIZE
    blocks_y = height // BLOCK_SIZE
    value_weights: List[List[Tuple[float, float]]] = [[] for _ in range(coded_bit_count)]

    for slot in schedule:
        if slot.block_y >= blocks_y or slot.block_x >= blocks_x:
            continue

        y0 = slot.block_y * BLOCK_SIZE
        x0 = slot.block_x * BLOCK_SIZE
        block = luminance[y0 : y0 + BLOCK_SIZE, x0 : x0 + BLOCK_SIZE]
        if block.shape[0] != BLOCK_SIZE or block.shape[1] != BLOCK_SIZE:
            continue

        dct = cv2.dct(block.astype(np.float32))
        coeff_val = float(dct[slot.coeff_y, slot.coeff_x])
        expected_strength = _embed_strength(alpha, slot.bit_index)
        weight = 0.2 + float(np.clip(abs(coeff_val) / (expected_strength + 1e-6), 0.0, 2.5))
        value_weights[slot.bit_index].append((coeff_val, weight))

    soft_votes: List[float] = []
    for samples in value_weights:
        if not samples:
            soft_votes.append(0.0)
            continue
        values = np.array([value for value, _ in samples], dtype=np.float32)
        weights = np.array([weight for _, weight in samples], dtype=np.float32)
        soft_votes.append(float(np.sum(values * weights) / np.sum(weights)))
    return soft_votes


def soft_votes_to_bits(soft_votes: List[float]) -> List[int]:
    return [1 if value > 0 else 0 for value in soft_votes]


def embed_watermark_tiled(
    image_bgr: np.ndarray,
    coded_bits: List[int],
    secret_key: str,
    alpha: float = DEFAULT_EMBED_ALPHA,
    redundancy: int = DEFAULT_REDUNDANCY,
) -> np.ndarray:
    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Input image is empty or invalid.")
    if len(coded_bits) != CODED_BIT_LENGTH:
        raise ValueError(f"Expected {CODED_BIT_LENGTH} coded bits.")

    height, width = image_bgr.shape[:2]
    schedule = build_embed_schedule(width, height, len(coded_bits), redundancy, secret_key)

    output = image_bgr.copy()
    ycrcb = cv2.cvtColor(output, cv2.COLOR_BGR2YCrCb)
    luminance = ycrcb[:, :, 0].astype(np.float32)
    block_weights = _compute_block_alpha_weights(luminance)
    marked_luminance = _embed_bits_tiled(luminance, coded_bits, schedule, alpha, block_weights)
    ycrcb[:, :, 0] = np.clip(marked_luminance, 0, 255).astype(np.uint8)
    return cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)


def _resize_to_original(image_bgr: np.ndarray, scale: float) -> np.ndarray:
    height, width = image_bgr.shape[:2]
    if scale == 1.0:
        return image_bgr

    scaled_height = max(BLOCK_SIZE * 4, int(round(height * scale)))
    scaled_width = max(BLOCK_SIZE * 4, int(round(width * scale)))
    resized = cv2.resize(image_bgr, (scaled_width, scaled_height), interpolation=cv2.INTER_LINEAR)
    return cv2.resize(resized, (width, height), interpolation=cv2.INTER_LINEAR)


def _denoise_luminance_view(image_bgr: np.ndarray) -> np.ndarray:
    ycrcb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2YCrCb)
    luminance = ycrcb[:, :, 0].astype(np.float32)
    smoothed = cv2.bilateralFilter(luminance, d=5, sigmaColor=12, sigmaSpace=12)
    output = image_bgr.copy()
    ycrcb_out = cv2.cvtColor(output, cv2.COLOR_BGR2YCrCb)
    ycrcb_out[:, :, 0] = np.clip(smoothed, 0, 255).astype(np.uint8)
    return cv2.cvtColor(ycrcb_out, cv2.COLOR_YCrCb2BGR)


def _extract_from_image(
    image_bgr: np.ndarray,
    secret_key: str,
    redundancy: int,
    alpha: float,
) -> Tuple[List[int], List[float]]:
    height, width = image_bgr.shape[:2]
    schedule = build_embed_schedule(width, height, CODED_BIT_LENGTH, redundancy, secret_key)
    ycrcb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2YCrCb)
    luminance = ycrcb[:, :, 0].astype(np.float32)
    soft_votes = _extract_soft_votes_tiled(luminance, schedule, CODED_BIT_LENGTH, alpha)
    return soft_votes_to_bits(soft_votes), soft_votes


def extract_coded_bits_tiled(
    image_bgr: np.ndarray,
    secret_key: str,
    redundancy: int = DEFAULT_REDUNDANCY,
    alpha: float = DEFAULT_EMBED_ALPHA,
) -> Tuple[List[int], List[float]]:
    return _extract_from_image(image_bgr, secret_key, redundancy, alpha)


def extract_coded_bits_multiview(
    image_bgr: np.ndarray,
    secret_key: str,
    redundancy: int = DEFAULT_REDUNDANCY,
    alpha: float = DEFAULT_EMBED_ALPHA,
) -> List[Tuple[List[int], List[float]]]:
    """Geometric + denoised views for robust detection (Phase C)."""
    views: List[Tuple[List[int], List[float]]] = []

    for scale in DETECT_GEOMETRIC_SCALES:
        view_image = _resize_to_original(image_bgr, scale)
        views.append(_extract_from_image(view_image, secret_key, redundancy, alpha))

    views.append(_extract_from_image(_denoise_luminance_view(image_bgr), secret_key, redundancy, alpha))
    return views


# --- Legacy helpers (semantic ROI carriers retained for compatibility) ---


def _clip_bbox(
    bbox: Tuple[int, int, int, int],
    width: int,
    height: int,
) -> Tuple[int, int, int, int]:
    x1, y1, x2, y2 = bbox
    x1 = int(np.clip(x1, 0, max(width - 1, 0)))
    y1 = int(np.clip(y1, 0, max(height - 1, 0)))
    x2 = int(np.clip(x2, x1 + 1, width))
    y2 = int(np.clip(y2, y1 + 1, height))
    return x1, y1, x2, y2


def watermark_carrier_bboxes(
    image_shape: Tuple[int, int, int],
    base_bbox: Tuple[int, int, int, int],
) -> List[Tuple[int, int, int, int]]:
    height, width = image_shape[:2]
    x1, y1, x2, y2 = _clip_bbox(base_bbox, width, height)
    box_width = max(1, x2 - x1)
    box_height = max(1, y2 - y1)
    center_x = x1 + box_width / 2.0
    center_y = y1 + box_height / 2.0

    candidates = [(x1, y1, x2, y2)]
    layouts = [
        (0.84, 0.84, 0.0, 0.0),
        (0.82, 0.82, -0.08, 0.0),
        (0.82, 0.82, 0.08, 0.0),
        (0.82, 0.82, 0.0, -0.08),
        (0.82, 0.82, 0.0, 0.08),
    ]
    for scale_x, scale_y, shift_x, shift_y in layouts:
        half_width = box_width * scale_x / 2.0
        half_height = box_height * scale_y / 2.0
        shifted_center_x = center_x + box_width * shift_x
        shifted_center_y = center_y + box_height * shift_y
        candidate = (
            int(round(shifted_center_x - half_width)),
            int(round(shifted_center_y - half_height)),
            int(round(shifted_center_x + half_width)),
            int(round(shifted_center_y + half_height)),
        )
        candidates.append(_clip_bbox(candidate, width, height))

    unique_boxes: List[Tuple[int, int, int, int]] = []
    seen = set()
    for candidate in candidates:
        clipped = _clip_bbox(candidate, width, height)
        if clipped in seen:
            continue
        cx1, cy1, cx2, cy2 = clipped
        if (cx2 - cx1) < 32 or (cy2 - cy1) < 32:
            continue
        seen.add(clipped)
        unique_boxes.append(clipped)
    return unique_boxes


def embed_watermark(
    image_bgr: np.ndarray,
    bbox: Tuple[int, int, int, int],
    signature: str,
    secret_key: str,
    alpha: float = DEFAULT_EMBED_ALPHA,
    redundancy: int = DEFAULT_REDUNDANCY,
) -> np.ndarray:
    """Embed watermark across the full image using tiled DCT + ECC payload."""
    del bbox  # semantic bbox is used upstream for signature generation only
    logical_bits = build_payload_bits(signature, secret_key)
    coded_bits = encode_payload_with_ecc(logical_bits, secret_key)
    return embed_watermark_tiled(
        image_bgr,
        coded_bits,
        secret_key,
        alpha=alpha,
        redundancy=redundancy,
    )
