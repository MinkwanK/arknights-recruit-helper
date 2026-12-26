"""Fetch official Arknights recruitment data for KR, EN, JP, and CN servers."""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

SERVERS = {
    "kr": {
        "label": "KR (한국 서버)",
        "source": "Kengxxiao/ArknightsGameData_YoStar (ko_KR)",
        "base_urls": [
            "https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData_YoStar/main/ko_KR/gamedata/excel",
            "https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData_YoStar/master/ko_KR/gamedata/excel",
        ],
        "professions": {
            "PIONEER": "뱅가드",
            "WARRIOR": "가드",
            "TANK": "디펜더",
            "SNIPER": "스나이퍼",
            "CASTER": "캐스터",
            "MEDIC": "메딕",
            "SUPPORT": "서포터",
            "SPECIAL": "스페셜리스트",
        },
        "positions": {"MELEE": "근거리", "RANGED": "원거리"},
        "name_aliases": {"샤미르": "샤마르"},
    },
    "en": {
        "label": "EN (Global Server)",
        "source": "Kengxxiao/ArknightsGameData_YoStar (en_US)",
        "base_urls": [
            "https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData_YoStar/main/en_US/gamedata/excel",
            "https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData_YoStar/master/en_US/gamedata/excel",
        ],
        "professions": {
            "PIONEER": "Vanguard",
            "WARRIOR": "Guard",
            "TANK": "Defender",
            "SNIPER": "Sniper",
            "CASTER": "Caster",
            "MEDIC": "Medic",
            "SUPPORT": "Supporter",
            "SPECIAL": "Specialist",
        },
        "positions": {"MELEE": "Melee", "RANGED": "Ranged"},
        "name_aliases": {"Justice Knight": "'Justice Knight'"},
    },
    "jp": {
        "label": "JP (日本サーバー)",
        "source": "Kengxxiao/ArknightsGameData_YoStar (ja_JP)",
        "base_urls": [
            "https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData_YoStar/main/ja_JP/gamedata/excel",
            "https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData_YoStar/master/ja_JP/gamedata/excel",
        ],
        "professions": {
            "PIONEER": "先鋒",
            "WARRIOR": "前衛",
            "TANK": "重装",
            "SNIPER": "狙撃",
            "CASTER": "術師",
            "MEDIC": "医療",
            "SUPPORT": "補助",
            "SPECIAL": "特殊",
        },
        "positions": {"MELEE": "近距離", "RANGED": "遠距離"},
        "name_aliases": {},
    },
    "cn": {
        "label": "CN (国服)",
        "source": "Kengxxiao/ArknightsGameData (zh_CN)",
        "base_urls": [
            "https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData/master/zh_CN/gamedata/excel",
            "https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData/main/zh_CN/gamedata/excel",
        ],
        "professions": {
            "PIONEER": "先锋",
            "WARRIOR": "近卫",
            "TANK": "重装",
            "SNIPER": "狙击",
            "CASTER": "术师",
            "MEDIC": "医疗",
            "SUPPORT": "辅助",
            "SPECIAL": "特种",
        },
        "positions": {"MELEE": "近战位", "RANGED": "远程位"},
        "name_aliases": {},
    },
}

# Official Arknights tagIds in gacha_table.json (consistent across KR/EN/JP/CN)
TAG_ID_TOP = 11
TAG_ID_SENIOR = 14
TAG_ID_STARTER = 17
TAG_ID_ROBOT = 28


def download_json(base_urls: list[str], filename: str) -> dict:
    last_err: Exception | None = None
    for base in base_urls:
        url = f"{base}/{filename}"
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "ArknightsRecruitHelper/2.0"},
            )
            with urllib.request.urlopen(req, timeout=40) as resp:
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


def parse_recruit_detail(
    recruit_detail: str, name_aliases: dict[str, str]
) -> tuple[set[str], set[str]]:
    """Extract (all_recruitable_names, exclusive_names) from gacha_table['recruitDetail'].

    Operators wrapped in <@rc.eml>...</> are officially recruitment-exclusive (e.g., Indra, Vulcan, Estelle).
    """
    exclusive_names: set[str] = set()
    for match in re.findall(r"<@rc\.eml>([^<]+)</>", recruit_detail):
        for part in match.split("/"):
            n = part.strip()
            if n:
                exclusive_names.add(name_aliases.get(n, n))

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
            after_star = re.sub(r"^.*?★+\s*\d*\s*", "", line).strip()
            if after_star and "/" in after_star:
                for part in after_star.split("/"):
                    n = part.strip()
                    if n:
                        names.add(name_aliases.get(n, n))
            continue
        if in_pool_section:
            if line.startswith("-") or line.startswith("※") or line.startswith("*") or "公開求人でのみ" in line:
                continue
            if "/" not in line and len(line) > 30:
                continue
            for part in line.split("/"):
                n = part.strip()
                if n and len(n) <= 35:
                    names.add(name_aliases.get(n, n))
    return names, exclusive_names


def build_server_db(server_key: str) -> dict:
    cfg = SERVERS[server_key]
    gacha_table = download_json(cfg["base_urls"], "gacha_table.json")
    char_table = download_json(cfg["base_urls"], "character_table.json")

    raw_tags = gacha_table.get("gachaTags", [])
    tag_by_id = {int(t["tagId"]): t["tagName"].strip() for t in raw_tags if t.get("tagName")}
    tags = [t["tagName"].strip() for t in raw_tags if t.get("tagName")]
    tag_set = set(tags)

    top_op_tag = tag_by_id[TAG_ID_TOP]
    senior_op_tag = tag_by_id[TAG_ID_SENIOR]
    starter_tag = tag_by_id[TAG_ID_STARTER]
    robot_tag = tag_by_id[TAG_ID_ROBOT]

    recruit_detail = gacha_table.get("recruitDetail", "")
    recruitable_names, exclusive_names = parse_recruit_detail(recruit_detail, cfg["name_aliases"])
    recruitable_lower = {n.lower(): n for n in recruitable_names}
    exclusive_lower = {n.lower() for n in exclusive_names}

    operators: list[dict] = []
    seen_names: set[str] = set()
    matched_recruit_names: set[str] = set()

    for char_id, info in char_table.items():
        if not char_id.startswith("char_"):
            continue
        name = (info.get("name") or "").strip()
        if not name or name in seen_names:
            continue

        matched_key = None
        if name in recruitable_names:
            matched_key = name
        elif name.lower() in recruitable_lower:
            matched_key = recruitable_lower[name.lower()]
        if not matched_key:
            continue
        if info.get("isNotObtainable"):
            continue

        rarity = parse_rarity(info.get("rarity", "TIER_1"))
        profession = cfg["professions"].get(info.get("profession", ""), "")
        position = cfg["positions"].get(info.get("position", ""), "")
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

        for t in op_tags:
            if t not in tag_set:
                tags.append(t)
                tag_set.add(t)

        is_exclusive = (
            matched_key in exclusive_names
            or name.lower() in exclusive_lower
            or rarity == 1
        )
        operators.append(
            {
                "id": char_id,
                "name": name,
                "rarity": rarity,
                "profession": profession,
                "position": position,
                "exclusive": is_exclusive,
                "tags": op_tags,
            }
        )
        seen_names.add(name)
        matched_recruit_names.add(matched_key)

    operators.sort(key=lambda o: (-o["rarity"], o["name"]))
    missing = sorted(recruitable_names - matched_recruit_names)
    used_tags = {t for op in operators for t in op["tags"]}
    active_tags = [t for t in tags if t in used_tags]

    return {
        "server": server_key,
        "source": cfg["source"],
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
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    for server_key in ("kr", "en", "jp", "cn"):
        db = build_server_db(server_key)
        out_path = data_dir / f"recruit_db_{server_key}.json"
        out_path.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
        excl_45 = [o["name"] for o in db["operators"] if o.get("exclusive") and o["rarity"] >= 4]
        print(
            f"[{server_key.upper()}] Saved {len(db['operators'])} operators, {len(db['tags'])} tags "
            f"(4★+ exclusive={excl_45}, unmatched={db['unmatched_names']})"
        )


if __name__ == "__main__":
    main()
