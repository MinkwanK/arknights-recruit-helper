"""Fuzzy matcher converting raw Korean OCR text boxes into canonical Arknights tags."""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Iterable, Sequence

# Common OCR misreads / spacing variations mapped directly to canonical KR tag names
TAG_ALIASES: dict[str, str] = {
    "고급특별채용": "고급 특별 채용",
    "고급특별채용!": "고급 특별 채용",
    "고급 특별채용": "고급 특별 채용",
    "고급특별 채용": "고급 특별 채용",
    "특별채용": "특별 채용",
    "코스트+": "코스트+",
    "코스트 +": "코스트+",
    "코스트": "코스트+",
    "코스트회복": "코스트+",
    "범위공격": "범위공격",
    "범위 공격": "범위공격",
    "강제이동": "강제이동",
    "강제 이동": "강제이동",
    "쾌속부활": "쾌속부활",
    "쾌속 부활": "쾌속부활",
    "스페셜리스트": "스페셜리스트",
    "스페셜리스드": "스페셜리스트",
    "스폐셜리스트": "스페셜리스트",
    "스나이퍼": "스나이퍼",
    "스나이피": "스나이퍼",
    "디펜더": "디펜더",
    "디팬더": "디펜더",
    "디버프": "디버프",
    "디버브": "디버프",
    "약화": "디버프",
    "서포터": "서포터",
    "서포더": "서포터",
    "캐스터": "캐스터",
    "케스터": "캐스터",
    "뱅가드": "뱅가드",
    "방가드": "뱅가드",
    "생존형": "생존형",
    "방어형": "방어형",
    "제어형": "제어형",
    "근거리": "근거리",
    "원거리": "원거리",
    "힐링": "힐링",
    "힐링형": "힐링",
    "딜러": "딜러",
    "누커": "누커",
    "감속": "감속",
    "지원": "지원",
    "소환": "소환",
    "신입": "신입",
    "로봇": "로봇",
    "원소": "원소",
    "메딕": "메딕",
    "가드": "가드",
}


def _normalize(text: str) -> str:
    # Keep Hangul, ASCII alphanumeric, and '+'
    cleaned = re.sub(r"[^가-힣a-zA-Z0-9+]", "", text)
    return cleaned.strip()


class TagMatcher:
    """Maps OCR text detections to canonical Arknights recruitment tags."""

    def __init__(self, canonical_tags: Sequence[str]) -> None:
        self.canonical_tags = list(canonical_tags)
        self._norm_to_canonical: dict[str, str] = {}
        for tag in self.canonical_tags:
            self._norm_to_canonical[_normalize(tag)] = tag
        for alias, target in TAG_ALIASES.items():
            if target in self.canonical_tags:
                self._norm_to_canonical[_normalize(alias)] = target

        # Longer normalized tags first (so '고급특별채용' takes precedence over '특별채용')
        self._sorted_norm_keys = sorted(
            self._norm_to_canonical.keys(), key=len, reverse=True
        )

    def match_single(self, raw_text: str) -> str | None:
        """Match a single OCR box text to one canonical tag, or None if not a tag."""
        norm = _normalize(raw_text)
        if not norm or len(norm) > 12:
            # Recruitment tags are short (2~7 chars); ignore long UI sentences
            return None

        # 1. Exact normalized match (includes aliases)
        if norm in self._norm_to_canonical:
            return self._norm_to_canonical[norm]

        # 2. Fuzzy match only for tags >= 3 chars (prevents false positives on 2-char UI words)
        best_tag: str | None = None
        best_score = 0.0
        for norm_key in self._sorted_norm_keys:
            if len(norm_key) < 3:
                continue
            # Require similar length to avoid matching unrelated substrings
            if abs(len(norm) - len(norm_key)) > 1:
                continue
            ratio = SequenceMatcher(None, norm, norm_key).ratio()
            if ratio > best_score:
                best_score = ratio
                best_tag = self._norm_to_canonical[norm_key]

        threshold = 0.72 if len(norm) >= 4 else 0.66
        if best_tag and best_score >= threshold:
            return best_tag
        return None

    def extract_tags(
        self,
        ocr_items: Iterable[tuple[str, float, tuple[float, float, float, float] | None]],
        min_score: float = 0.45,
        max_tags: int = 5,
    ) -> list[str]:
        """Extract up to 5 canonical recruitment tags from OCR detections.

        Each item is (text, confidence, bbox_xyxy_or_None).
        If bounding boxes are provided, prefers tags clustered together (the tag button grid)
        and preserves reading order (top-to-bottom, left-to-right).
        """
        candidates: list[tuple[str, float, tuple[float, float, float, float] | None]] = []
        for text, score, bbox in ocr_items:
            if score < min_score:
                continue
            matched = self.match_single(text)
            if matched:
                candidates.append((matched, score, bbox))

        if not candidates:
            return []

        # Sort by reading order if bboxes exist (row bucket, then x)
        if all(c[2] is not None for c in candidates):
            # Cluster into rows using height heuristic (~35px tolerance)
            candidates.sort(key=lambda c: (round(c[2][1] / 35.0), c[2][0]))  # type: ignore[index]

        tags: list[str] = []
        for tag, _score, _bbox in candidates:
            if tag not in tags:
                tags.append(tag)
            if len(tags) >= max_tags:
                break
        return tags
