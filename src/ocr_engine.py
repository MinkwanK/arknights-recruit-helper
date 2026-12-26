"""Offline Multi-Language RapidOCR (ONNX) wrapper supporting KR, EN, JP, and CN."""

from __future__ import annotations

import time
from dataclasses import dataclass

import cv2
import numpy as np
from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR

from src.paths import get_model_path


@dataclass(frozen=True)
class OcrBox:
    text: str
    score: float
    bbox: tuple[float, float, float, float]  # (x1, y1, x2, y2)


class LocalMultiLangOCR:
    """Runs bundled ONNX detection + language-specific recognition 100% offline.

    - KR uses korean_PP-OCRv5_rec_mobile.onnx
    - EN / JP / CN share PP-OCRv6_rec_small.onnx (multilingual CJK + Latin model)
    """

    def __init__(self) -> None:
        self._det_path = get_model_path("ch_PP-OCRv5_det_mobile.onnx")
        self._kr_rec_path = get_model_path("korean_PP-OCRv5_rec_mobile.onnx")
        self._multi_rec_path = get_model_path("PP-OCRv6_rec_small.onnx")

        if not self._det_path.exists():
            raise FileNotFoundError(f"Missing detection model: {self._det_path}")
        if not self._kr_rec_path.exists():
            raise FileNotFoundError(f"Missing Korean recognition model: {self._kr_rec_path}")
        if not self._multi_rec_path.exists():
            raise FileNotFoundError(f"Missing multilingual recognition model: {self._multi_rec_path}")

        self._engines: dict[str, RapidOCR] = {}

    def _get_engine(self, lang: str) -> RapidOCR:
        engine_key = "kr" if lang == "kr" else "multi"
        if engine_key in self._engines:
            return self._engines[engine_key]

        if engine_key == "kr":
            engine = RapidOCR(
                params={
                    "Global.use_det": True,
                    "Global.use_cls": False,
                    "Global.use_rec": True,
                    "Global.text_score": 0.45,
                    "Det.ocr_version": OCRVersion.PPOCRV5,
                    "Det.model_type": ModelType.MOBILE,
                    "Det.model_path": str(self._det_path),
                    "Det.limit_side_len": 960,
                    "Det.box_thresh": 0.45,
                    "Det.unclip_ratio": 1.6,
                    "Rec.ocr_version": OCRVersion.PPOCRV5,
                    "Rec.lang_type": LangRec.KOREAN,
                    "Rec.model_type": ModelType.MOBILE,
                    "Rec.model_path": str(self._kr_rec_path),
                }
            )
        else:
            engine = RapidOCR(
                params={
                    "Global.use_det": True,
                    "Global.use_cls": False,
                    "Global.use_rec": True,
                    "Global.text_score": 0.45,
                    "Det.ocr_version": OCRVersion.PPOCRV5,
                    "Det.model_type": ModelType.MOBILE,
                    "Det.model_path": str(self._det_path),
                    "Det.limit_side_len": 960,
                    "Det.box_thresh": 0.45,
                    "Det.unclip_ratio": 1.6,
                    "Rec.ocr_version": OCRVersion.PPOCRV6,
                    "Rec.lang_type": LangRec.CH,
                    "Rec.model_type": ModelType.SMALL,
                    "Rec.model_path": str(self._multi_rec_path),
                }
            )

        self._engines[engine_key] = engine
        return engine

    def warmup(self, lang: str = "kr") -> None:
        self._get_engine(lang)

    def recognize(self, bgr_image: np.ndarray, lang: str = "kr") -> tuple[list[OcrBox], float]:
        """Run offline OCR for the specified language. Returns (boxes, elapsed_ms)."""
        t0 = time.perf_counter()
        engine = self._get_engine(lang)

        img = bgr_image
        h, w = img.shape[:2]
        if w > 1600:
            scale = 1600.0 / w
            img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
        elif w < 420 and h < 220:
            img = cv2.resize(img, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)

        result = engine(img, use_det=True, use_cls=False, use_rec=True)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        boxes_out: list[OcrBox] = []
        if result is None or not getattr(result, "txts", None):
            return boxes_out, elapsed_ms

        txts = result.txts or []
        scores = result.scores or []
        polys = result.boxes if getattr(result, "boxes", None) is not None else []

        for idx, txt in enumerate(txts):
            score = float(scores[idx]) if idx < len(scores) else 0.0
            if idx < len(polys):
                poly = np.asarray(polys[idx], dtype=np.float32)
                x1 = float(np.min(poly[:, 0]))
                y1 = float(np.min(poly[:, 1]))
                x2 = float(np.max(poly[:, 0]))
                y2 = float(np.max(poly[:, 1]))
                bbox = (x1, y1, x2, y2)
            else:
                bbox = (0.0, 0.0, 0.0, 0.0)
            boxes_out.append(OcrBox(text=str(txt), score=score, bbox=bbox))

        return boxes_out, elapsed_ms


# Backwards compatibility alias
LocalKoreanOCR = LocalMultiLangOCR
