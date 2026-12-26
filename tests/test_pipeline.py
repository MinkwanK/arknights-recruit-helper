"""End-to-end automated tests for solver logic, tag matching, and offline RapidOCR."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.ocr_engine import LocalKoreanOCR
from src.solver import RecruitSolver
from src.tag_matcher import TagMatcher


def make_arknights_mock_screen(tags: list[str]) -> np.ndarray:
    """Render a realistic Arknights-style dark recruitment tag UI screenshot (BGR)."""
    img = Image.new("RGB", (1280, 720), (34, 37, 42))
    draw = ImageDraw.Draw(img)

    font_path = Path("C:/Windows/Fonts/malgunbd.ttf")
    if not font_path.exists():
        font_path = Path("C:/Windows/Fonts/malgun.ttf")
    font = ImageFont.truetype(str(font_path), 24)
    title_font = ImageFont.truetype(str(font_path), 20)

    # Distractor header text like the actual recruitment screen
    draw.text((120, 80), "공개모집", fill=(210, 215, 220), font=title_font)
    draw.text((120, 310), "직군/성향 태그 (최대 3개 선택)", fill=(160, 165, 175), font=title_font)

    # 2 rows of dark-gray buttons (3 on top, 2 on bottom) matching Arknights layout
    coords = [
        (260, 365, 450, 420),
        (475, 365, 665, 420),
        (690, 365, 880, 420),
        (260, 440, 450, 495),
        (475, 440, 665, 495),
    ]

    for tag, (x1, y1, x2, y2) in zip(tags, coords):
        is_special = "특별" in tag
        bg = (49, 49, 49)
        fg = (255, 210, 80) if is_special else (245, 245, 245)
        draw.rectangle([x1, y1, x2, y2], fill=bg, outline=(90, 95, 102), width=2)
        bbox = draw.textbbox((0, 0), tag, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = x1 + (x2 - x1 - tw) // 2
        ty = y1 + (y2 - y1 - th) // 2 - 2
        draw.text((tx, ty), tag, fill=fg, font=font)

    # Convert RGB -> BGR
    return np.array(img)[:, :, ::-1].copy()


def test_solver() -> None:
    solver = RecruitSolver()
    assert len(solver.operators) >= 140, f"Too few operators: {len(solver.operators)}"

    # 1. 근거리 + 힐링 includes 3★ 스팟 so NOT 4★ guaranteed; 힐링 + 딜러 IS 5★ guaranteed (나이트메어)!
    combos = solver.solve(["근거리", "힐링", "가드", "스나이퍼", "딜러"])
    tag_sets = [set(c.tags) for c in combos]
    assert {"근거리", "힐링"} not in tag_sets, "3★ 스팟 makes 근거리+힐링 not 4★ guaranteed"
    assert {"힐링", "딜러"} in tag_sets, f"Missing 힐링+딜러: {combos}"
    hd = next(c for c in combos if set(c.tags) == {"힐링", "딜러"})
    assert hd.min_rarity == 5
    assert all(o.rarity < 6 for o in hd.operators), "6★ should not appear without 고급 특별 채용"

    # 1b. 쾌속부활 / 강제이동 -> 4★ guaranteed
    combos4 = solver.solve(["쾌속부활", "강제이동", "근거리", "가드", "딜러"])
    assert any(c.tags == ("쾌속부활",) and c.min_rarity == 4 for c in combos4)
    assert any(c.tags == ("강제이동",) and c.min_rarity == 4 for c in combos4)

    # 2. 고급 특별 채용 -> 6★ guaranteed
    combos6 = solver.solve(["고급 특별 채용", "디펜더", "힐링", "가드", "범위공격"])
    assert combos6 and combos6[0].category == "6star"
    assert any(o.name == "사리아" for o in combos6[0].operators)

    # 3. 지원 alone at 9:00 -> 4★+ guaranteed (1★ excluded at 9:00)
    combos_sup = solver.solve(["지원", "뱅가드", "원거리", "딜러", "스나이퍼"])
    assert any(c.tags == ("지원",) and c.min_rarity >= 4 for c in combos_sup)
    assert any(set(c.tags) == {"지원", "뱅가드"} and c.min_rarity >= 5 for c in combos_sup)

    # 4. 로봇 -> 1★ robot combo at 3:50
    combos_bot = solver.solve(["로봇", "스나이퍼", "가드", "근거리", "딜러"], include_robots=True)
    assert any(c.category == "robot" and c.recommended_time == "3시간 50분" for c in combos_bot)

    # 5. All common tags -> no 4★+ guaranteed
    combos_none = solver.solve(["가드", "근거리", "딜러", "원거리", "스나이퍼"])
    assert combos_none == [], f"Expected empty, got: {combos_none}"
    print("[PASS] Solver tests passed!")


def test_offline_ocr_end_to_end() -> None:
    solver = RecruitSolver()
    matcher = TagMatcher(solver.all_tags)
    ocr = LocalKoreanOCR()

    test_cases = [
        ["근거리", "힐링", "쾌속부활", "코스트+", "스페셜리스트"],
        ["고급 특별 채용", "디버프", "강제이동", "원소", "로봇"],
        ["특별 채용", "제어형", "누커", "소환", "범위공격"],
    ]

    for expected in test_cases:
        mock_img = make_arknights_mock_screen(expected)
        boxes, elapsed_ms = ocr.recognize(mock_img)
        detected = matcher.extract_tags([(b.text, b.score, b.bbox) for b in boxes])
        combos = solver.solve(detected)
        print(f"Case {expected} -> detected={detected} ({elapsed_ms:.0f}ms), combos={len(combos)}")
        assert set(detected) == set(expected), f"Mismatch! expected={expected}, detected={detected}, raw={[b.text for b in boxes]}"
        assert len(combos) > 0

    print("[PASS] Offline Korean RapidOCR end-to-end tests passed!")


if __name__ == "__main__":
    test_solver()
    test_offline_ocr_end_to_end()
