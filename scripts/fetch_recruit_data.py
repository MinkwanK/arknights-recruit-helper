"""Fetch official Arknights KR recruitment data from ArknightsGameData_YoStar."""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

BASE_URLS = [
    "https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData_YoStar/main/ko_KR/gamedata/excel",
    "https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData_YoStar/master/ko_KR/gamedata/excel",
]

PROFESSION_KR = {
    "PIONEER": "뱅가드",
    "WARRIOR": "가드",
    "TANK": "디펜더",
    "SNIPER": "스나이퍼",
    "CASTER": "캐스터",
    "MEDIC": "메딕",
    "SUPPORT": "서포터",
    "SPECIAL": "스페셜리스트",
}

POSITION_KR = {
    "MELEE": "근거리",
    "RANGED": "원거리",
}


def download_json(filename: str) -> dict:
    last_err: Exception | None = None
    for base in BASE_URLS:
        url = f"{base}/{filename}"
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "ArknightsRecruitHelper/1.0"},
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"Failed to download {filename}: {last_err}")


def parse_rarity(raw_rarity: str | int) -> int:
    if isinstance(raw_rarity, int):
        return raw_rarity + 1 if raw_rarity <= 5 else raw_rarity
    m = re.search(r"(\d+)", str(raw_rarity))
    if not m:
        raise ValueError(f"Unexpected rarity format: {raw_rarity}")
    return int(m.group(1))


NAME_ALIASES = {
    "샤미르": "샤마르",
}


def parse_recruit_detail(recruit_detail: str) -> set[str]:
    """Extract recruitable operator names from gacha_table['recruitDetail']."""
    # Strip rich text tags like <@rc.eml>...</> and normalize separators
    cleaned = re.sub(r"<[^>]+>", "", recruit_detail)
    cleaned = cleaned.replace("\\n", "\n")

    names: set[str] = set()
    in_pool_section = False
    for raw_line in cleaned.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if "★" in line:
            in_pool_section = True
            # Sometimes names appear on the same line after ★6, or on subsequent lines
            after_star = re.sub(r"^.*?★+\s*\d*\s*", "", line).strip()
            if after_star and "/" in after_star:
                for part in after_star.split("/"):
                    n = part.strip()
                    if n:
                        names.add(NAME_ALIASES.get(n, n))
            continue
        if in_pool_section:
            if line.startswith("-") or "주의" in line or "확률" in line:
                continue
            for part in line.split("/"):
                n = part.strip()
                if n and len(n) <= 30:
                    names.add(NAME_ALIASES.get(n, n))
    return names


def build_db() -> dict:
    gacha_table = download_json("gacha_table.json")
    char_table = download_json("character_table.json")

    raw_tags = gacha_table.get("gachaTags", [])
    tags = [t["tagName"].strip() for t in raw_tags if t.get("tagName")]
    # Identify special qualification tags dynamically from gachaTags
    tag_set = set(tags)
    top_op_tag = next((t for t in tags if "고급" in t and "채용" in t), "고급 특별 채용")
    senior_op_tag = next((t for t in tags if "고급" not in t and "특별" in t and "채용" in t), "특별 채용")
    starter_tag = next((t for t in tags if "신입" in t), "신입")
    robot_tag = next((t for t in tags if "로봇" in t), "로봇")

    recruit_detail = gacha_table.get("recruitDetail", "")
    recruitable_names = parse_recruit_detail(recruit_detail)

    operators: list[dict] = []
    seen_names: set[str] = set()

    for char_id, info in char_table.items():
        if not char_id.startswith("char_"):
            continue
        name = (info.get("name") or "").strip()
        if not name or name not in recruitable_names or name in seen_names:
            continue
        if info.get("isNotObtainable"):
            continue

        rarity = parse_rarity(info.get("rarity", "TIER_1"))
        profession = PROFESSION_KR.get(info.get("profession", ""), "")
        position = POSITION_KR.get(info.get("position", ""), "")
        trait_tags = [t.strip() for t in (info.get("tagList") or []) if t and t.strip()]

        op_tags: list[str] = []
        if position:
            op_tags.append(position)
        if profession:
            op_tags.append(profession)
        for t in trait_tags:
            if t not in op_tags:
                op_tags.append(t)

        if rarity == 6 and top_op_tag not in op_tags:
            op_tags.append(top_op_tag)
        elif rarity == 5 and senior_op_tag not in op_tags:
            op_tags.append(senior_op_tag)
        elif rarity == 2 and starter_tag not in op_tags:
            op_tags.append(starter_tag)
        elif rarity == 1 and robot_tag not in op_tags:
            op_tags.append(robot_tag)

        # Ensure all op tags exist in canonical tag list
        for t in op_tags:
            if t not in tag_set:
                tags.append(t)
                tag_set.add(t)

        operators.append(
            {
                "id": char_id,
                "name": name,
                "rarity": rarity,
                "profession": profession,
                "position": position,
                "tags": op_tags,
            }
        )
        seen_names.add(name)

    operators.sort(key=lambda o: (-o["rarity"], o["name"]))
    missing = sorted(recruitable_names - seen_names)
    used_tags = {t for op in operators for t in op["tags"]}
    active_tags = [t for t in tags if t in used_tags]

    return {
        "source": "Kengxxiao/ArknightsGameData_YoStar (ko_KR)",
        "special_tags": {
            "top_operator": top_op_tag,
            "senior_operator": senior_op_tag,
            "starter": starter_tag,
            "robot": robot_tag,
        },
        "tags": active_tags,
        "operators": operators,
        "unmatched_names": missing,
    }


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    out_path = root / "data" / "recruit_db.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    db = build_db()
    out_path.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(db['operators'])} operators and {len(db['tags'])} tags to {out_path}")
    print(f"Special tags: {db['special_tags']}")
    print(f"Tags: {db['tags']}")
    if db["unmatched_names"]:
        print(f"Unmatched names ({len(db['unmatched_names'])}): {db['unmatched_names']}")


if __name__ == "__main__":
    main()
