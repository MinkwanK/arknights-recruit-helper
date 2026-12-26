"""End-to-end offline automated tests for KR / EN / JP / CN solvers, OCR, and settings."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.ocr_engine import LocalMultiLangOCR
from src.settings import AppSettings, load_settings, save_settings
from src.solver import RecruitSolver
from src.tag_matcher import TagMatcher

FONT_CANDIDATES = {
    "kr": ["C:/Windows/Fonts/malgunbd.ttf", "C:/Windows/Fonts/malgun.ttf"],
    "en": ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/malgunbd.ttf"],
    "jp": ["C:/Windows/Fonts/meiryob.ttc", "C:/Windows/Fonts/YuGothB.ttc", "C:/Windows/Fonts/msgothic.ttc"],
    "cn": ["C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/msyh.ttc"],
}


def pick_font(lang: str, size: int) -> ImageFont.FreeTypeFont:
    for p in FONT_CANDIDATES[lang]:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", size)


def make_mock_screen(tags: list[str], lang: str) -> np.ndarray:
    """Render a realistic Arknights-style dark recruitment tag UI screenshot (BGR)."""
    img = Image.new("RGB", (1280, 720), (34, 37, 42))
    draw = ImageDraw.Draw(img)

    font = pick_font(lang, 22 if lang == "en" else 24)
    coords = [
        (230, 365, 450, 422),
        (470, 365, 690, 422),
        (710, 365, 930, 422),
        (230, 442, 450, 499),
        (470, 442, 690, 499),
    ]

    for tag, (x1, y1, x2, y2) in zip(tags, coords):
        is_special = any(k in tag for k in ("특별", "Operator", "エリート", "资深"))
        bg = (49, 49, 49)
        fg = (255, 210, 80) if is_special else (245, 245, 245)
        draw.rectangle([x1, y1, x2, y2], fill=bg, outline=(90, 95, 102), width=2)
        bbox = draw.textbbox((0, 0), tag, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = x1 + (x2 - x1 - tw) // 2
        ty = y1 + (y2 - y1 - th) // 2 - 2
        draw.text((tx, ty), tag, fill=fg, font=font)

    return np.array(img)[:, :, ::-1].copy()


def test_solvers_all_servers() -> None:
    counts: dict[str, int] = {}
    for lang in ("kr", "en", "jp", "cn"):
        solver = RecruitSolver(lang=lang)
        counts[lang] = len(solver.operators)
        assert len(solver.operators) >= 148, f"{lang} too few operators: {len(solver.operators)}"
        assert len(solver.all_tags) >= 28, f"{lang} too few tags: {len(solver.all_tags)}"

    # CN server is ~6 months ahead and should have more recruitable operators than KR/EN/JP
    assert counts["cn"] > counts["kr"], f"Expected CN > KR pool: {counts}"

    # KR checks
    kr = RecruitSolver("kr")
    assert any(c.category == "5star" and set(c.tags) == {"힐링", "딜러"} for c in kr.solve(["힐링", "딜러", "가드", "근거리", "스나이퍼"]))
    assert any(c.category == "6star" for c in kr.solve(["고급 특별 채용", "디펜더", "힐링", "가드", "딜러"]))
    assert any(c.category == "robot" for c in kr.solve(["로봇", "가드", "근거리", "딜러", "스나이퍼"]))

    # EN checks
    en = RecruitSolver("en")
    assert any(c.category == "6star" for c in en.solve(["Top Operator", "Defender", "Healing", "Guard", "DPS"]))
    assert any(c.category == "4star" and c.tags == ("Fast-Redeploy",) for c in en.solve(["Fast-Redeploy", "Guard", "Melee", "DPS", "Sniper"]))
    assert any(c.category == "robot" for c in en.solve(["Robot", "Sniper", "Ranged", "Guard", "Melee"]))

    # JP checks
    jp = RecruitSolver("jp")
    assert any(c.category == "6star" for c in jp.solve(["上級エリート", "重装", "治療", "前衛", "火力"]))
    assert any(c.category == "4star" and c.tags == ("高速再配置",) for c in jp.solve(["高速再配置", "前衛", "近距離", "火力", "狙撃"]))
    assert any(c.category == "robot" for c in jp.solve(["ロボット", "前衛", "近距離", "火力", "狙撃"]))

    # CN checks
    cn = RecruitSolver("cn")
    assert any(c.category == "6star" for c in cn.solve(["高级资深干员", "重装", "治疗", "近卫", "输出"]))
    assert any(c.category == "4star" and c.tags == ("快速复活",) for c in cn.solve(["快速复活", "近卫", "近战位", "输出", "狙击"]))
    assert any(c.category == "robot" for c in cn.solve(["支援机械", "近卫", "近战位", "输出", "狙击"]))

    print(f"[PASS] All 4 server solvers passed! Pool sizes={counts}")


def test_settings_roundtrip() -> None:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "settings.json"
        saved = AppSettings(
            language="jp",
            theme="rhodes_gold",
            opacity=88,
            include_robots=False,
            always_on_top=False,
            capture_mode="roi",
            roi=[100, 200, 500, 250],
            window_pos=[300, 150],
        )
        save_settings(saved, path=p)
        loaded = load_settings(path=p)
        assert loaded == saved.normalized(), f"Settings mismatch: {loaded} vs {saved}"
    print("[PASS] Settings persistence roundtrip passed!")


def test_offline_ocr_all_4_languages() -> None:
    ocr = LocalMultiLangOCR()

    cases = [
        ("kr", ["고급 특별 채용", "힐링", "쾌속부활", "코스트+", "로봇"]),
        ("en", ["Top Operator", "Crowd-Control", "Fast-Redeploy", "DP-Recovery", "Robot"]),
        ("jp", ["上級エリート", "強制移動", "高速再配置", "COST回復", "ロボット"]),
        ("cn", ["高级资深干员", "控场", "快速复活", "费用回复", "支援机械"]),
    ]

    for lang, expected in cases:
        solver = RecruitSolver(lang=lang)
        matcher = TagMatcher(solver.all_tags, lang=lang)
        mock_img = make_mock_screen(expected, lang)
        boxes, elapsed_ms = ocr.recognize(mock_img, lang=lang)
        detected = matcher.extract_tags([(b.text, b.score, b.bbox) for b in boxes])
        combos = solver.solve(detected)
        print(
            f"[{lang.upper()}] detected={detected} ({elapsed_ms:.0f}ms), combos={len(combos)}"
        )
        assert set(detected) == set(expected), (
            f"[{lang}] Mismatch! expected={expected}, detected={detected}, raw={[b.text for b in boxes]}"
        )
        assert len(combos) > 0

    print("[PASS] Offline 4-language (KR/EN/JP/CN) RapidOCR end-to-end tests passed!")


if __name__ == "__main__":
    test_solvers_all_servers()
    test_settings_roundtrip()
    test_offline_ocr_all_4_languages()
