"""Multi-language (KR / EN / JP / CN) fuzzy tag matcher for Arknights OCR output."""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Iterable, Sequence

# Language-specific OCR misread aliases -> canonical in-game tag names
LANG_ALIASES: dict[str, dict[str, str]] = {
    "kr": {
        "고급특별채용": "고급 특별 채용",
        "특별채용": "특별 채용",
        "코스트": "코스트+",
        "코스트회복": "코스트+",
        "스페셜리스드": "스페셜리스트",
        "스폐셜리스트": "스페셜리스트",
        "스나이피": "스나이퍼",
        "디팬더": "디펜더",
        "디버브": "디버프",
        "약화": "디버프",
        "서포더": "서포터",
        "케스터": "캐스터",
        "방가드": "뱅가드",
        "힐링형": "힐링",
    },
    "en": {
        "topoperator": "Top Operator",
        "senioroperator": "Senior Operator",
        "crowdcontrol": "Crowd-Control",
        "fastredeploy": "Fast-Redeploy",
        "dprecovery": "DP-Recovery",
        "dprecover": "DP-Recovery",
        "a0e": "AoE",
        "aoe": "AoE",
        "dps": "DPS",
        "debuff": "Debuff",
        "shift": "Shift",
        "slow": "Slow",
        "summon": "Summon",
        "elemental": "Elemental",
        "robot": "Robot",
        "starter": "Starter",
    },
    "jp": {
        "cost回復": "COST回復",
        "c0st回復": "COST回復",
        "コスト回復": "COST回復",
        "上級エリ一ト": "上級エリート",
        "エリ一ト": "エリート",
        "ロボツト": "ロボット",
        "ヒ一ル": "治療",
        "範囲攻撃": "範囲攻撃",
        "強制移動": "強制移動",
        "高速再配置": "高速再配置",
        "火力": "火力",
    },
    "cn": {
        "高级资深干员": "高级资深干员",
        "资深干员": "资深干员",
        "支援机械": "支援机械",
        "费用回复": "费用回复",
        "快速复活": "快速复活",
        "位移": "位移",
        "控场": "控场",
        "爆发": "爆发",
        "群攻": "群攻",
        "削弱": "削弱",
        "元素": "元素",
    },
}


def _normalize(text: str) -> str:
    # Keep Hangul, Latin, digits, '+', Hiragana, Katakana, CJK Unified Ideographs; strip spaces/hyphens/punct
    cleaned = re.sub(r"[^가-힣a-zA-Z0-9+\u3040-\u30ff\u4e00-\u9fff]", "", text)
    return cleaned.lower().strip()


class TagMatcher:
    """Maps OCR text detections to canonical server recruitment tags."""

    def __init__(self, canonical_tags: Sequence[str], lang: str = "kr") -> None:
        self.lang = lang
        self.canonical_tags = list(canonical_tags)
        self._norm_to_canonical: dict[str, str] = {}

        for tag in self.canonical_tags:
            self._norm_to_canonical[_normalize(tag)] = tag

        for alias, target in LANG_ALIASES.get(lang, {}).items():
            if target in self.canonical_tags:
                self._norm_to_canonical[_normalize(alias)] = target

        # Longer normalized keys first so '고급특별채용'/'高级资深干员'/'上級エリート' win over shorter substrings
        self._sorted_norm_keys = sorted(
            self._norm_to_canonical.keys(), key=len, reverse=True
        )
        self._max_norm_len = max((len(k) for k in self._sorted_norm_keys), default=12) + 3

    def match_single(self, raw_text: str) -> str | None:
        """Match a single OCR box text to one canonical tag, or None if not a tag."""
        norm = _normalize(raw_text)
        if not norm or len(norm) > self._max_norm_len:
            return None

        # 1. Exact normalized match
        if norm in self._norm_to_canonical:
            return self._norm_to_canonical[norm]

        # 2. Fuzzy match (skip very short 2-char CJK/KR words to prevent false matches)
        min_fuzzy_len = 4 if self.lang == "en" else 3
        if len(norm) < min_fuzzy_len:
            return None

        best_tag: str | None = None
        best_score = 0.0
        max_len_diff = 2 if self.lang == "en" else 1
        for norm_key in self._sorted_norm_keys:
            if len(norm_key) < min_fuzzy_len:
                continue
            if abs(len(norm) - len(norm_key)) > max_len_diff:
                continue
            ratio = SequenceMatcher(None, norm, norm_key).ratio()
            if ratio > best_score:
                best_score = ratio
                best_tag = self._norm_to_canonical[norm_key]

        threshold = 0.78 if self.lang == "en" else (0.72 if len(norm) >= 4 else 0.66)
        if best_tag and best_score >= threshold:
            return best_tag
        return None

    def extract_tags(
        self,
        ocr_items: Iterable[tuple[str, float, tuple[float, float, float, float] | None]],
        min_score: float = 0.45,
        max_tags: int = 5,
    ) -> list[str]:
        """Extract up to 5 canonical recruitment tags in reading order."""
        candidates: list[tuple[str, float, tuple[float, float, float, float] | None]] = []
        for text, score, bbox in ocr_items:
            if score < min_score:
                continue
            matched = self.match_single(text)
            if matched:
                candidates.append((matched, score, bbox))

        if not candidates:
            return []

        if all(c[2] is not None for c in candidates):
            candidates.sort(key=lambda c: (round(c[2][1] / 35.0), c[2][0]))  # type: ignore[index]

        tags: list[str] = []
        for tag, _score, _bbox in candidates:
            if tag not in tags:
                tags.append(tag)
            if len(tags) >= max_tags:
                break
        return tags
