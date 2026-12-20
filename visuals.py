from __future__ import annotations

import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

STYLES = {
    "neon": {"top": (14, 8, 40), "bottom": (4, 30, 58), "accent": (120, 60, 255), "grid": (0, 220, 255), "sun": (255, 80, 160)},
    "sunset": {"top": (24, 6, 40), "bottom": (90, 20, 40), "accent": (255, 90, 60), "grid": (255, 160, 60), "sun": (255, 200, 90)},
    "matrix": {"top": (2, 14, 8), "bottom": (4, 34, 20), "accent": (0, 255, 120), "grid": (0, 200, 90), "sun": (0, 255, 160)},
    "ice": {"top": (6, 10, 32), "bottom": (10, 40, 70), "accent": (60, 160, 255), "grid": (120, 220, 255), "sun": (80, 200, 255)},
    "arcade": {"top": (18, 6, 26), "bottom": (44, 10, 50), "accent": (255, 60, 160), "grid": (255, 100, 220), "sun": (255, 120, 60)},
}


def _lerp(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def make_background(style_name: str, seed: int, size=(2160, 3840)) -> Image.Image:
    st = STYLES.get(style_name, STYLES["neon"])
    W, H = size
    rng = random.Random(seed)

    top = np.array(st["top"], dtype=np.float32)
    bot = np.array(st["bottom"], dtype=np.float32)
    t = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    grad = top[None, :] * (1.0 - t) + bot[None, :] * t
    arr = np.repeat(grad[:, None, :], W, axis=1)
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")

    horizon = int(H * 0.60)

    sun_r = int(W * 0.30)
    cx = W // 2 + rng.randint(-int(W * 0.12), int(W * 0.12))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([cx - sun_r, horizon - sun_r, cx + sun_r, horizon + sun_r], fill=st["sun"])
    glow = glow.filter(ImageFilter.GaussianBlur(sun_r * 0.5))
    base = np.asarray(img).astype(np.float32)
    gl = np.asarray(glow).astype(np.float32)
    img = Image.fromarray(np.maximum(base, gl * 0.8).clip(0, 255).astype(np.uint8), "RGB")

    d = ImageDraw.Draw(img)
    for _ in range(rng.randint(70, 130)):
        x = rng.randint(0, W)
        y = rng.randint(0, horizon - 80)
        r = rng.choice([2, 3, 4, 5, 6])
        col = _lerp((255, 255, 255), st["grid"], rng.random() * 0.5)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    lines = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lines)
    vx, vy = W // 2, horizon
    n_v = 14
    for i in range(-n_v, n_v + 1):
        x_bottom = W // 2 + i * (W // n_v)
        ld.line([(vx, vy), (x_bottom, H)], fill=st["grid"] + (170,), width=6)
    for k in range(1, 12):
        yy = vy + (H - vy) * (k / 11) ** 2.2
        ld.line([(0, yy), (W, yy)], fill=st["grid"] + (150,), width=6)

    glow_lines = lines.filter(ImageFilter.GaussianBlur(16))
    img = Image.alpha_composite(img.convert("RGBA"), glow_lines).convert("RGB")
    img = Image.alpha_composite(img.convert("RGBA"), lines).convert("RGB")

    px = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(px)
    for _ in range(rng.randint(8, 16)):
        x = rng.randint(0, W)
        y = rng.randint(0, H)
        s = rng.choice([18, 26, 34, 48])
        col = st["accent"] + (rng.randint(40, 110),)
        pd.rectangle([x, y, x + s, y + s], fill=col)
    img = Image.alpha_composite(img.convert("RGBA"), px).convert("RGB")

    xs = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    ys = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    vig = np.clip(1.25 - 0.45 * (xs * xs + ys * ys), 0.45, 1.0)[..., None]
    arr = np.asarray(img).astype(np.float32) * vig
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGB")
