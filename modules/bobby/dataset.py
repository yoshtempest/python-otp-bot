"""Dataset do BobbyFischer: captura de recortes e mutações para treino."""

from __future__ import annotations

import contextlib
import json
import random
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

import config as cfg
from modules.bobby import model
from modules.bobby.positions import from_config
from modules.calibration import usable_crop
from modules.capture.capture import ScreenCapture

ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = ROOT / "captcha" / "dataset"
RAW_DIR = DATASET_DIR / "raw"
MUTATIONS_DIR = DATASET_DIR / "mutations"
MANIFEST_FILE = DATASET_DIR / "manifest.json"
TARGET_COUNT = 10


def _ensure_dirs() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    MUTATIONS_DIR.mkdir(parents=True, exist_ok=True)


def raw_files() -> list[Path]:
    if not RAW_DIR.is_dir():
        return []
    return sorted([p for p in RAW_DIR.iterdir() if p.suffix.lower() == ".png"])


def mutation_files() -> list[Path]:
    if not MUTATIONS_DIR.is_dir():
        return []
    return sorted([p for p in MUTATIONS_DIR.iterdir() if p.suffix.lower() == ".png"])


def status(capture: ScreenCapture | None = None) -> dict[str, Any]:
    own = capture is None
    cap = capture or ScreenCapture()
    try:
        positions = from_config(cfg)
        region = positions.challenge
        raw = raw_files()
        old_visible = False
        old_margin: float | None = None
        score = None
        detail = "Área do desafio não calibrada."
        model_info = model.info()
        model_available = model_info.get("available", False)
        model_decision: bool | None = None
        image = None
        if region is not None:
            image = cap.grab(region)
            no_tpl = cap.load_template(cfg.BOBBY_NO_CAPTCHA_TEMPLATE)
            with_tpl = cap.load_template(cfg.BOBBY_WITH_CAPTCHA_TEMPLATE)
            if no_tpl is not None and with_tpl is not None:
                # compara por diferença média (mesma lógica do detector)
                def diff(a, b):
                    if a.shape[:2] != b.shape[:2]:
                        b = cv2.resize(b, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA)
                    if a.shape != b.shape:
                        return None
                    return float(np.mean(cv2.absdiff(a, b)))
                no_score = diff(image, no_tpl)
                with_score = diff(image, with_tpl)
                score = {"no": no_score, "with": with_score}
                if no_score is not None and with_score is not None:
                    margin = float(cfg.BOBBY_CAPTCHA_MATCH_MARGIN)
                    old_visible = (with_score + margin) < no_score
                    old_margin = abs(no_score - with_score)
                    detail = f"dif sem={no_score:.2f} dif com={with_score:.2f} margem={margin:.2f}"
                else:
                    detail = "Templates incompatíveis com a região."
            else:
                tpl = cap.load_template(cfg.BOBBY_CAPTCHA_TEMPLATE)
                if tpl is None:
                    detail = "Templates de captcha não encontrados."
                else:
                    found = cap.find_template(image, tpl, cfg.BOBBY_CAPTCHA_THRESHOLD)
                    old_visible = found is not None
                    detail = "Template legado usado (no/with ausentes)."
            model_decision = model.classify(image)
        visible = model.resolve(model_decision, old_visible, old_margin)
        if model_available:
            if model_decision is None:
                detail += " | modelo: incerto (detector antigo)"
            else:
                detail += f" | modelo: {'com captcha' if model_decision else 'sem captcha'}"
        return {
            "visible": visible,
            "old_visible": old_visible,
            "model_visible": model_decision,
            "region": list(region) if region else None,
            "count": len(raw),
            "mutations_count": len(mutation_files()),
            "target": TARGET_COUNT,
            "ready_for_mutations": len(raw) >= TARGET_COUNT,
            "detail": detail,
            "score": score,
            "model": model_info,
            "raw_dir": str(RAW_DIR),
            "mutations_dir": str(MUTATIONS_DIR),
        }
    finally:
        if own:
            close = getattr(cap, "close", None)
            if callable(close):
                with contextlib.suppress(Exception):
                    close()

def capture_crop(capture: ScreenCapture | None = None) -> dict[str, Any]:
    _ensure_dirs()
    own = capture is None
    cap = capture or ScreenCapture()
    try:
        positions = from_config(cfg)
        region = positions.challenge
        if region is None:
            raise ValueError("Área do desafio do BobbyFischer não calibrada (BOBBY_CHALLENGE_REGION).")
        image = cap.grab(region)
        if not usable_crop(image):
            raise ValueError("Recorte vazio/quase uniforme. Verifique se o jogo está visível na região calibrada.")
        stamp = time.strftime("%Y%m%d-%H%M%S")
        ms = int((time.time() % 1) * 1000)
        name = f"bobby_{stamp}-{ms:03d}.png"
        path = RAW_DIR / name
        # não sobrescrever
        i = 1
        while path.exists():
            path = RAW_DIR / f"bobby_{stamp}-{ms:03d}_{i}.png"
            i += 1
        if not cv2.imwrite(str(path), image):
            raise ValueError(f"Falha ao salvar recorte em {path}.")
        raw = raw_files()
        result = {
            "saved": name if path.name == name else path.name,
            "path": str(path),
            "count": len(raw),
            "target": TARGET_COUNT,
            "ready_for_mutations": len(raw) >= TARGET_COUNT,
        }
        if len(raw) >= TARGET_COUNT:
            result["mutations"] = generate_mutations()
        return result
    finally:
        if own:
            close = getattr(cap, "close", None)
            if callable(close):
                with contextlib.suppress(Exception):
                    close()


def mutate(image: np.ndarray, rng: random.Random) -> list[tuple[str, np.ndarray]]:
    h, w = image.shape[:2]
    out: list[tuple[str, np.ndarray]] = []
    def add(name, img):
        if img is None or img.size == 0:
            return
        if img.shape[0] != h or img.shape[1] != w:
            img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
        out.append((name, img))

    add("orig", image.copy())
    # brilho/contraste
    for alpha, beta, tag in [(1.15, 10, "bright"), (0.85, -10, "dark"), (1.25, 0, "contrast")]:
        add(tag, cv2.convertScaleAbs(image, alpha=alpha, beta=beta))
    # blur leve
    add("blur", cv2.GaussianBlur(image, (3, 3), 0))
    # sharpen
    kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)
    add("sharp", cv2.filter2D(image, -1, kernel))
    # ruído
    noise = rng.normalvariate(0, 6)
    noisy = np.clip(image.astype(np.float32) + rng.randrange(-6, 7), 0, 255).astype(np.uint8)
    # ruído gaussiano real
    g = np.zeros_like(image, dtype=np.int16)
    cv2.randn(g, 0, 8)
    add("noise", np.clip(image.astype(np.int16) + g, 0, 255).astype(np.uint8))
    del noise, noisy
    # shift pequeno
    dx = rng.choice([-2, -1, 1, 2])
    dy = rng.choice([-2, -1, 1, 2])
    m = np.float32([[1, 0, dx], [0, 1, dy]])
    add(f"shift_{dx}_{dy}", cv2.warpAffine(image, m, (w, h), borderMode=cv2.BORDER_REFLECT_101))
    # escala leve + crop central
    for scale, tag in [(1.04, "zoomin"), (0.96, "zoomout")]:
        nh, nw = max(2, int(h * scale)), max(2, int(w * scale))
        resized = cv2.resize(image, (nw, nh), interpolation=cv2.INTER_LINEAR)
        if scale >= 1.0:
            y0 = (nh - h) // 2
            x0 = (nw - w) // 2
            add(tag, resized[y0:y0 + h, x0:x0 + w])
        else:
            canvas = np.full_like(image, 0)
            y0 = (h - nh) // 2
            x0 = (w - nw) // 2
            canvas[y0:y0 + nh, x0:x0 + nw] = resized
            # preencher bordas por reflexão simples
            padded = cv2.copyMakeBorder(resized, y0, h - nh - y0, x0, w - nw - x0, cv2.BORDER_REFLECT_101)
            add(tag, padded)
    # espelho horizontal (pode ajudar robustez; rótulo visual continua captcha)
    add("flip_h", cv2.flip(image, 1))
    # jitter de cor
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV).astype(np.int16)
    hsv[..., 1] = np.clip(hsv[..., 1] + rng.randint(-12, 12), 0, 255)
    hsv[..., 2] = np.clip(hsv[..., 2] + rng.randint(-10, 10), 0, 255)
    add("hsv", cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR))
    # erosão/dilatação leve
    k = np.ones((2, 2), np.uint8)
    add("erode", cv2.erode(image, k, iterations=1))
    add("dilate", cv2.dilate(image, k, iterations=1))
    return out


def generate_mutations(limit_per_image: int | None = None) -> dict[str, Any]:
    _ensure_dirs()
    raws = raw_files()
    rng = random.Random(42)
    created = 0
    files: list[str] = []
    for src in raws:
        image = cv2.imread(str(src))
        if image is None or image.size == 0:
            continue
        muts = mutate(image, rng)
        if limit_per_image is not None:
            muts = muts[: max(1, int(limit_per_image))]
        stem = src.stem
        for tag, mutated in muts:
            name = f"{stem}__{tag}.png"
            path = MUTATIONS_DIR / name
            # não sobrescrever se já existe com mesmo conteúdo esperado; mas seguro manter
            if path.exists():
                continue
            if cv2.imwrite(str(path), mutated):
                created += 1
                files.append(name)
    manifest = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "raw_count": len(raws),
        "mutations_created": created,
        "mutations_total": len([p for p in MUTATIONS_DIR.glob('*.png')]),
        "target": TARGET_COUNT,
    }
    MANIFEST_FILE.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest["files"] = files[:50]
    manifest["mutations_dir"] = str(MUTATIONS_DIR)
    return manifest
