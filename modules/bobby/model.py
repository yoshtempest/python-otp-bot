"""Modelo leve do BobbyFischer: kNN sobre recortes rotulados do dataset.

O dataset traz exemplos positivos (recortes com o captcha visível) e as
mutações geradas a partir deles. Os negativos vêm dos templates sem captcha e
de recortes da captura de tela do jogo sem o popup. O modelo aprende por
exemplos (sem rede neural): extrai uma miniatura em tons de cinza + grade de
cor e guarda as referências em ``model.npz``. Quando o modelo fica incerto, o
detector antigo por template assume.
"""

from __future__ import annotations

import json
import os
import random
import threading
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

import config as cfg

FEATURE_SIZE = 48
COLOR_GRID = 8
K_NEIGHBORS = 5
MODEL_VERSION = 1
CROP_COUNT = 30
MIN_THRESHOLD = 0.35
MAX_THRESHOLD = 1.0

_CACHE: dict[str, Any] = {"path": None, "mtime": None, "model": None}
_CACHE_LOCK = threading.Lock()


def model_path() -> Path:
    """Caminho do modelo treinado (configurável em ``config/bobby.py``)."""
    configured = getattr(cfg, "BOBBY_DATASET_MODEL_FILE", "") or ""
    if configured:
        return Path(configured)
    return Path(__file__).resolve().parents[2] / "captcha" / "dataset" / "model.npz"


def extract_features(image: np.ndarray) -> np.ndarray:
    """Miniatura (cinza + grade de cor) normalizada em [0, 1]."""
    if image.ndim == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    bgr = cv2.resize(image, (FEATURE_SIZE, FEATURE_SIZE), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    color = cv2.resize(bgr, (COLOR_GRID, COLOR_GRID), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    return np.concatenate([gray.ravel(), color.ravel()]).astype(np.float32)


def _read_image(path: Path) -> np.ndarray | None:
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None or image.size == 0:
        return None
    return image


def _mean_knn(refs: np.ndarray, query: np.ndarray, k: int = K_NEIGHBORS) -> float:
    if refs.shape[0] == 0:
        return float("inf")
    diff = refs - query
    dists = np.sqrt(np.sum(diff * diff, axis=1))
    kk = min(max(1, int(k)), dists.shape[0])
    nearest = np.partition(dists, kk - 1)[:kk]
    return float(np.mean(nearest))


def _score_masks(refs: np.ndarray, labels: np.ndarray, query: np.ndarray, k: int) -> tuple[float, float]:
    pos = refs[labels == 1]
    neg = refs[labels == 0]
    return _mean_knn(pos, query, k), _mean_knn(neg, query, k)


def _metrics_from_arrays(
    pos_refs: np.ndarray,
    neg_refs: np.ndarray,
    pos_sources: list[str],
    raw_sources: list[str],
    raw_features: list[np.ndarray],
) -> tuple[dict[str, Any], float, float]:
    """Validação leave-one-source-out nas imagens raw e nos negativos."""
    k = K_NEIGHBORS
    raw_rows: list[tuple[float, float, float]] = []
    for stem, feat in zip(raw_sources, raw_features, strict=False):
        keep = np.array([src != stem for src in pos_sources], dtype=bool)
        train_pos = pos_refs[keep]
        if train_pos.shape[0] == 0:
            continue
        pd = _mean_knn(train_pos, feat, k)
        nd = _mean_knn(neg_refs, feat, k)
        raw_rows.append((pd, nd, nd - pd))

    neg_rows: list[tuple[float, float, float]] = []
    for i in range(neg_refs.shape[0]):
        train_neg = np.delete(neg_refs, i, axis=0)
        feat = neg_refs[i]
        pd = _mean_knn(pos_refs, feat, k)
        nd = _mean_knn(train_neg, feat, k)
        neg_rows.append((pd, nd, nd - pd))

    pos_min = min((row[2] for row in raw_rows), default=0.0)
    neg_max = max((row[2] for row in neg_rows), default=0.0)
    bound = min(pos_min, -neg_max)
    threshold = float(np.clip(bound * 0.5, MIN_THRESHOLD, MAX_THRESHOLD)) if bound > 0 else 0.5
    pos_pd_max = max((row[0] for row in raw_rows), default=0.0)
    pos_limit = float(pos_pd_max * 1.25) if pos_pd_max > 0 else float("inf")

    raw_correct = sum(1 for pd, _nd, margin in raw_rows if margin > threshold and pd <= pos_limit)
    neg_correct = sum(1 for _pd, _nd, margin in neg_rows if margin <= threshold)
    raw_total = len(raw_rows)
    neg_total = len(neg_rows)
    total = raw_total + neg_total
    metrics = {
        "raw_total": raw_total,
        "raw_correct": raw_correct,
        "raw_accuracy": round(raw_correct / raw_total, 4) if raw_total else None,
        "raw_margin_min": round(pos_min, 4),
        "raw_pd_max": round(pos_pd_max, 4),
        "neg_total": neg_total,
        "neg_correct": neg_correct,
        "neg_accuracy": round(neg_correct / neg_total, 4) if neg_total else None,
        "neg_margin_max": round(neg_max, 4),
        "accuracy": round((raw_correct + neg_correct) / total, 4) if total else None,
    }
    return metrics, threshold, pos_limit


def _negative_features() -> list[np.ndarray]:
    from modules.bobby import dataset

    neg_feats: list[np.ndarray] = []
    no_path = Path(cfg.BOBBY_NO_CAPTCHA_TEMPLATE)
    no_img = _read_image(no_path) if no_path.is_file() else None
    if no_img is not None:
        neg_feats.append(extract_features(no_img))
        rng = random.Random(42)
        for _tag, mutated in dataset.mutate(no_img, rng):
            neg_feats.append(extract_features(mutated))

    full_path = Path(cfg.ROOT) / "captcha" / "imgs" / "thrash" / "no_captcha.png"
    full = _read_image(full_path) if full_path.is_file() else None
    if full is not None:
        h, w = full.shape[:2]
        raws = dataset.raw_files()
        sample = _read_image(raws[0]) if raws else None
        if sample is not None:
            cw, ch = sample.shape[1], sample.shape[0]
        else:
            cw, ch = 220, 218
        cw, ch = min(cw, w), min(ch, h)
        rng = random.Random(7)
        for _ in range(CROP_COUNT):
            x = rng.randrange(0, max(1, w - cw + 1))
            y = rng.randrange(0, max(1, h - ch + 1))
            crop = full[y:y + ch, x:x + cw]
            if crop.size == 0:
                continue
            neg_feats.append(extract_features(crop))
    return neg_feats


def build() -> dict[str, Any]:
    """Treina o kNN com o dataset atual, salva ``model.npz`` e retorna o resumo."""
    from modules.bobby import dataset

    raws = dataset.raw_files()
    mutations = dataset.mutation_files()

    pos_feats: list[np.ndarray] = []
    pos_sources: list[str] = []
    raw_sources: list[str] = []
    raw_features: list[np.ndarray] = []
    for path in raws:
        image = _read_image(path)
        if image is None:
            continue
        feat = extract_features(image)
        pos_feats.append(feat)
        pos_sources.append(path.stem)
        raw_sources.append(path.stem)
        raw_features.append(feat)

    for path in mutations:
        image = _read_image(path)
        if image is None:
            continue
        feat = extract_features(image)
        pos_feats.append(feat)
        pos_sources.append(path.stem.split("__")[0])

    with_path = Path(cfg.BOBBY_WITH_CAPTCHA_TEMPLATE)
    if with_path.is_file():
        image = _read_image(with_path)
        if image is not None:
            pos_feats.append(extract_features(image))
            pos_sources.append("template_with")

    if not raw_features:
        raise ValueError("Nenhum recorte válido em captcha/dataset/raw. Capture imagens do captcha antes de treinar.")
    if not pos_feats:
        raise ValueError("Nenhuma imagem positiva disponível para treinar o modelo.")

    neg_feats = _negative_features()
    if not neg_feats:
        raise ValueError("Nenhuma imagem negativa disponível (template no_captcha ausente).")

    pos_arr = np.stack(pos_feats).astype(np.float32)
    neg_arr = np.stack(neg_feats).astype(np.float32)
    all_feats = np.concatenate([pos_arr, neg_arr], axis=0)
    labels = np.concatenate([
        np.ones(pos_arr.shape[0], dtype=np.int8),
        np.zeros(neg_arr.shape[0], dtype=np.int8),
    ])

    metrics, threshold, pos_limit = _metrics_from_arrays(pos_arr, neg_arr, pos_sources, raw_sources, raw_features)
    created_at = time.strftime("%Y-%m-%d %H:%M:%S")
    target = model_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.stem + ".tmp.npz")
    np.savez_compressed(
        tmp,
        version=np.array(MODEL_VERSION, dtype=np.int32),
        refs=all_feats,
        labels=labels,
        size=np.array(FEATURE_SIZE, dtype=np.int32),
        k=np.array(K_NEIGHBORS, dtype=np.int32),
        threshold=np.array(threshold, dtype=np.float32),
        pos_limit=np.array(pos_limit, dtype=np.float32),
        created_at=np.array(created_at),
        metrics=np.array(json.dumps(metrics, ensure_ascii=False)),
    )
    os.replace(tmp, target)
    with _CACHE_LOCK:
        _CACHE.update({"path": None, "mtime": None, "model": None})
    return info()


def load() -> dict[str, Any] | None:
    """Carrega o modelo salvo (com cache por caminho/modificação)."""
    path = model_path()
    try:
        stat = path.stat()
    except OSError:
        return None
    lock_key = (str(path), stat.st_mtime_ns)
    with _CACHE_LOCK:
        if _CACHE["model"] is not None and (_CACHE["path"], _CACHE["mtime"]) == lock_key:
            return _CACHE["model"]
    try:
        with np.load(path, allow_pickle=False) as data:
            refs = np.asarray(data["refs"], dtype=np.float32)
            labels = np.asarray(data["labels"], dtype=np.int8)
            model = {
                "version": int(data["version"]) if "version" in data else 1,
                "refs": refs,
                "labels": labels,
                "pos_refs": refs[labels == 1],
                "neg_refs": refs[labels == 0],
                "size": int(data["size"]),
                "k": int(data["k"]),
                "threshold": float(data["threshold"]),
                "pos_limit": float(data["pos_limit"]),
                "created_at": str(data["created_at"].item()),
                "metrics": json.loads(str(data["metrics"].item())),
            }
    except (OSError, ValueError, KeyError):
        return None
    with _CACHE_LOCK:
        _CACHE.update({"path": lock_key[0], "mtime": lock_key[1], "model": model})
    return model


def info() -> dict[str, Any]:
    """Resumo do modelo para a interface (sem expor as referências)."""
    path = model_path()
    enabled = bool(getattr(cfg, "BOBBY_DATASET_MODEL_ENABLED", True))
    model = load()
    if model is None:
        return {
            "available": False,
            "enabled": enabled,
            "path": str(path),
            "detail": "Modelo não treinado.",
        }
    metrics = model.get("metrics", {})
    return {
        "available": True,
        "enabled": enabled,
        "path": str(path),
        "created_at": model.get("created_at"),
        "threshold": round(float(model.get("threshold", 0.0)), 4),
        "pos_limit": round(float(model.get("pos_limit", 0.0)), 4),
        "pos_count": int(model["pos_refs"].shape[0]),
        "neg_count": int(model["neg_refs"].shape[0]),
        "accuracy": metrics.get("accuracy"),
        "raw_accuracy": metrics.get("raw_accuracy"),
        "neg_accuracy": metrics.get("neg_accuracy"),
        "raw_total": metrics.get("raw_total"),
        "neg_total": metrics.get("neg_total"),
        "pos_margin_min": metrics.get("raw_margin_min"),
        "neg_margin_max": metrics.get("neg_margin_max"),
        "detail": f"Modelo treinado em {model.get('created_at')}.",
    }


def classify(image: np.ndarray) -> bool | None:
    """Classifica o recorte; ``None`` quando o modelo está ausente ou incerto."""
    if not bool(getattr(cfg, "BOBBY_DATASET_MODEL_ENABLED", True)):
        return None
    model = load()
    if model is None:
        return None
    try:
        feat = extract_features(image)
    except cv2.error:
        return None
    k = int(model["k"])
    pd = _mean_knn(model["pos_refs"], feat, k)
    nd = _mean_knn(model["neg_refs"], feat, k)
    if not np.isfinite(pd) or not np.isfinite(nd):
        return None
    margin = nd - pd
    if pd > float(model["pos_limit"]):
        return None
    threshold = float(model["threshold"])
    if margin > threshold:
        return True
    if margin < -threshold:
        return False
    return None


def resolve(model_decision: bool | None, old_visible: bool, old_confidence: float | None = None) -> bool:
    """Combina modelo e detector antigo; em discordância forte mantém o antigo."""
    if model_decision is None:
        return old_visible
    if model_decision == old_visible:
        return model_decision
    strong = float(getattr(cfg, "BOBBY_CAPTCHA_MATCH_MARGIN", 2.0)) * 2.0
    if old_confidence is not None and old_confidence >= strong:
        return old_visible
    return model_decision
