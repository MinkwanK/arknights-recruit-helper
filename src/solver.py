"""Arknights multi-server (KR / EN / JP / CN) recruitment DB loader and exact solver."""

from __future__ import annotations

import json
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from typing import Iterable

from src.i18n import tr
from src.paths import get_data_path


@dataclass(frozen=True)
class Operator:
    id: str
    name: str
    rarity: int
    profession: str
    position: str
    tags: frozenset[str]
    exclusive: bool = False


@dataclass(frozen=True)
class ComboResult:
    tags: tuple[str, ...]
    min_rarity: int
    max_rarity: int
    recommended_time: str
    category: str  # "6star", "5star", "4star", "robot"
    operators: tuple[Operator, ...]

    @property
    def has_exclusive_4plus(self) -> bool:
        return any(op.exclusive and op.rarity >= 4 for op in self.operators)


class RecruitSolver:
    """Computes guaranteed 4★+, 5★+, 6★, and 1★ Robot combinations for a specific server."""

    def __init__(self, lang: str = "kr", db_path: Path | None = None) -> None:
        self.lang = lang
        if db_path is not None:
            path = db_path
        else:
            candidate = get_data_path(f"recruit_db_{lang}.json")
            path = candidate if candidate.exists() else get_data_path("recruit_db.json")

        raw = json.loads(path.read_text(encoding="utf-8"))
        self.server: str = raw.get("server", lang)

        special = raw["special_tags"]
        self.top_op_tag: str = special["top_operator"]
        self.senior_op_tag: str = special["senior_operator"]
        self.starter_tag: str = special["starter"]
        self.robot_tag: str = special["robot"]

        self.all_tags: tuple[str, ...] = tuple(raw["tags"])
        self.operators: tuple[Operator, ...] = tuple(
            Operator(
                id=item["id"],
                name=item["name"],
                rarity=int(item["rarity"]),
                profession=item["profession"],
                position=item["position"],
                tags=frozenset(item["tags"]),
                exclusive=bool(item.get("exclusive", False)),
            )
            for item in raw["operators"]
        )

    def _match_operators(self, subset: tuple[str, ...]) -> list[Operator]:
        """Return operators matching all tags in subset under Arknights rules."""
        subset_set = set(subset)
        has_top = self.top_op_tag in subset_set
        has_robot = self.robot_tag in subset_set
        has_starter = self.starter_tag in subset_set

        matched: list[Operator] = []
        for op in self.operators:
            if op.rarity == 6 and not has_top:
                continue
            if not subset_set.issubset(op.tags):
                continue
            if not has_robot and not has_starter and op.rarity <= 2:
                continue
            matched.append(op)

        matched.sort(key=lambda o: (-o.rarity, o.name))
        return matched

    def solve(
        self,
        detected_tags: Iterable[str],
        include_robots: bool = True,
        min_guaranteed_rarity: int = 4,
    ) -> list[ComboResult]:
        """Evaluate all 1..3-tag combinations and return guaranteed high-rarity combos."""
        valid_tag_set = set(self.all_tags)
        unique_tags: list[str] = []
        for t in detected_tags:
            if t in valid_tag_set and t not in unique_tags:
                unique_tags.append(t)

        if not unique_tags:
            return []

        time_9h = tr(self.lang, "time_9h")
        time_350 = tr(self.lang, "time_350")

        results: list[ComboResult] = []
        max_k = min(3, len(unique_tags))
        for k in range(1, max_k + 1):
            for subset in combinations(unique_tags, k):
                has_robot = self.robot_tag in subset
                has_starter = self.starter_tag in subset
                if has_starter:
                    continue

                matched = self._match_operators(subset)
                if not matched:
                    continue

                if has_robot:
                    if not include_robots:
                        continue
                    robots = [o for o in matched if o.rarity == 1]
                    if robots and len(robots) == len(matched):
                        results.append(
                            ComboResult(
                                tags=subset,
                                min_rarity=1,
                                max_rarity=1,
                                recommended_time=time_350,
                                category="robot",
                                operators=tuple(robots),
                            )
                        )
                    continue

                min_r = min(o.rarity for o in matched)
                max_r = max(o.rarity for o in matched)
                if min_r < min_guaranteed_rarity:
                    continue

                if min_r >= 6:
                    category = "6star"
                elif min_r == 5:
                    category = "5star"
                else:
                    category = "4star"

                results.append(
                    ComboResult(
                        tags=subset,
                        min_rarity=min_r,
                        max_rarity=max_r,
                        recommended_time=time_9h,
                        category=category,
                        operators=tuple(matched),
                    )
                )

        # Keep minimal tag sets for each exact operator pool
        pruned: list[ComboResult] = []
        by_op_ids: dict[tuple[str, tuple[str, ...]], list[ComboResult]] = {}
        for res in results:
            key = (res.category, tuple(o.id for o in res.operators))
            by_op_ids.setdefault(key, []).append(res)

        for group in by_op_ids.values():
            group.sort(key=lambda r: len(r.tags))
            min_len = len(group[0].tags)
            for r in group:
                if len(r.tags) == min_len:
                    pruned.append(r)

        def sort_key(r: ComboResult) -> tuple:
            cat_rank = {"6star": 0, "5star": 1, "4star": 2, "robot": 3}[r.category]
            avg_r = sum(o.rarity for o in r.operators) / len(r.operators)
            return (cat_rank, -r.min_rarity, -r.max_rarity, -avg_r, len(r.tags), len(r.operators))

        pruned.sort(key=sort_key)
        return pruned
