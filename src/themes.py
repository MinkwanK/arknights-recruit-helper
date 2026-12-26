"""Curated non-cliche UI themes for ArknightsRecruitHelper."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ThemeSpec:
    key: str
    name: str
    bg: str
    card_bg: str
    card_border: str
    input_bg: str
    input_border: str
    btn_bg: str
    btn_border: str
    btn_hover_bg: str
    btn_hover_border: str
    btn_fg: str
    primary_bg: str
    primary_hover_bg: str
    primary_fg: str
    stop_bg: str
    stop_hover_bg: str
    stop_fg: str
    pill_on_bg: str
    pill_on_fg: str
    pill_on_border: str
    text_main: str
    text_sub: str
    text_muted: str
    slider_track: str
    slider_fill: str
    slider_handle: str
    divider: str
    # Rarity card styles: (bar_color, card_bg, badge_bg, badge_fg, time_bg, time_fg, chip_bg, chip_fg, chip_border, op_star_colors)
    rarity_6: tuple[str, str, str, str, str, str, str, str, str]
    rarity_5: tuple[str, str, str, str, str, str, str, str, str]
    rarity_4: tuple[str, str, str, str, str, str, str, str, str]
    rarity_1: tuple[str, str, str, str, str, str, str, str, str]
    star_colors: dict[int, str]
    op_name_fg: str


THEMES: dict[str, ThemeSpec] = {
    "paper_light": ThemeSpec(
        key="paper_light",
        name="페이퍼 라이트",
        bg="#F4F2EC",
        card_bg="#FFFFFF",
        card_border="#E2DFD6",
        input_bg="#FAF9F5",
        input_border="#D6D2C7",
        btn_bg="#F0EDE5",
        btn_border="#D4CFC2",
        btn_hover_bg="#E5E1D6",
        btn_hover_border="#18181B",
        btn_fg="#18181B",
        primary_bg="#18181B",
        primary_hover_bg="#2E2E34",
        primary_fg="#FFFFFF",
        stop_bg="#DC2626",
        stop_hover_bg="#B91C1C",
        stop_fg="#FFFFFF",
        pill_on_bg="#18181B",
        pill_on_fg="#FFFFFF",
        pill_on_border="#18181B",
        text_main="#18181B",
        text_sub="#52525B",
        text_muted="#71717A",
        slider_track="#DCD8CE",
        slider_fill="#18181B",
        slider_handle="#18181B",
        divider="#E2DFD6",
        rarity_6=("#D97706", "#FFFBEB", "#D97706", "#FFFFFF", "#FEF3C7", "#92400E", "#FFFFFF", "#18181B", "#D97706"),
        rarity_5=("#EA580C", "#FFF7ED", "#EA580C", "#FFFFFF", "#FFEDD5", "#9A3412", "#FFFFFF", "#18181B", "#EA580C"),
        rarity_4=("#7E22CE", "#FAF5FF", "#7E22CE", "#FFFFFF", "#F3E8FF", "#6B21A8", "#FFFFFF", "#18181B", "#9333EA"),
        rarity_1=("#0E7490", "#ECFEFF", "#0E7490", "#FFFFFF", "#CFFAFE", "#155E75", "#FFFFFF", "#18181B", "#0891B2"),
        star_colors={6: "#B45309", 5: "#C2410C", 4: "#7E22CE", 1: "#0E7490"},
        op_name_fg="#18181B",
    ),
    "rhodes_gold": ThemeSpec(
        key="rhodes_gold",
        name="앰버 골드",
        bg="#101012",
        card_bg="#18181B",
        card_border="#2A2A30",
        input_bg="#121215",
        input_border="#32323A",
        btn_bg="#222227",
        btn_border="#383842",
        btn_hover_bg="#2C2C33",
        btn_hover_border="#EAB308",
        btn_fg="#F4F4F5",
        primary_bg="#EAB308",
        primary_hover_bg="#FACC15",
        primary_fg="#101012",
        stop_bg="#DC2626",
        stop_hover_bg="#B91C1C",
        stop_fg="#FFFFFF",
        pill_on_bg="#EAB308",
        pill_on_fg="#101012",
        pill_on_border="#EAB308",
        text_main="#FAFAFA",
        text_sub="#A1A1AA",
        text_muted="#71717A",
        slider_track="#2E2E36",
        slider_fill="#EAB308",
        slider_handle="#FEF08A",
        divider="#24242A",
        rarity_6=("#F59E0B", "#211C13", "#F59E0B", "#101012", "#352811", "#FDE68A", "#14120E", "#FFFFFF", "#D97706"),
        rarity_5=("#F97316", "#211914", "#F97316", "#101012", "#362213", "#FED7AA", "#14110F", "#FFFFFF", "#EA580C"),
        rarity_4=("#A855F7", "#1C1724", "#A855F7", "#FFFFFF", "#2D1E42", "#E9D5FF", "#131018", "#FFFFFF", "#9333EA"),
        rarity_1=("#14B8A6", "#121E1E", "#14B8A6", "#0D1717", "#153231", "#99F6E4", "#0E1515", "#FFFFFF", "#0D9488"),
        star_colors={6: "#FBBF24", 5: "#FB923C", 4: "#C084FC", 1: "#2DD4BF"},
        op_name_fg="#F4F4F5",
    ),
    "tactical_olive": ThemeSpec(
        key="tactical_olive",
        name="올리브 다크",
        bg="#111411",
        card_bg="#191E19",
        card_border="#2D362C",
        input_bg="#131713",
        input_border="#354034",
        btn_bg="#232A22",
        btn_border="#3B4739",
        btn_hover_bg="#2E372D",
        btn_hover_border="#D4C299",
        btn_fg="#ECEEE9",
        primary_bg="#D4C299",
        primary_hover_bg="#E3D3AE",
        primary_fg="#131713",
        stop_bg="#C84630",
        stop_hover_bg="#A83825",
        stop_fg="#FFFFFF",
        pill_on_bg="#8FA986",
        pill_on_fg="#111411",
        pill_on_border="#8FA986",
        text_main="#F0F2EC",
        text_sub="#9CA698",
        text_muted="#737D70",
        slider_track="#2F382E",
        slider_fill="#D4C299",
        slider_handle="#F2E7CC",
        divider="#273026",
        rarity_6=("#E5B84B", "#212116", "#E5B84B", "#111411", "#332E18", "#F7E29C", "#151712", "#FFFFFF", "#C99A32"),
        rarity_5=("#E07A47", "#231B16", "#E07A47", "#111411", "#36251B", "#FCD0B6", "#161412", "#FFFFFF", "#C86232"),
        rarity_4=("#A584D6", "#1D1A24", "#A584D6", "#111411", "#2E253D", "#E2D4F8", "#15131A", "#FFFFFF", "#8B69BE"),
        rarity_1=("#5FB3A2", "#15211E", "#5FB3A2", "#111411", "#1B332E", "#BCEAE0", "#111816", "#FFFFFF", "#479988"),
        star_colors={6: "#F2C96B", 5: "#F09365", 4: "#BFA2EB", 1: "#75CBB9"},
        op_name_fg="#ECEEE9",
    ),
    "espresso_coral": ThemeSpec(
        key="espresso_coral",
        name="에스프레소",
        bg="#141010",
        card_bg="#1D1717",
        card_border="#342A2A",
        input_bg="#161111",
        input_border="#3E3232",
        btn_bg="#282020",
        btn_border="#453737",
        btn_hover_bg="#342A2A",
        btn_hover_border="#E87A5D",
        btn_fg="#F5EFEA",
        primary_bg="#E87A5D",
        primary_hover_bg="#F28F74",
        primary_fg="#141010",
        stop_bg="#B91C1C",
        stop_hover_bg="#991B1B",
        stop_fg="#FFFFFF",
        pill_on_bg="#F2E5D7",
        pill_on_fg="#141010",
        pill_on_border="#F2E5D7",
        text_main="#FAF5F0",
        text_sub="#B2A29B",
        text_muted="#82726C",
        slider_track="#382D2D",
        slider_fill="#E87A5D",
        slider_handle="#F9D2C7",
        divider="#2D2323",
        rarity_6=("#F2B84B", "#261E14", "#F2B84B", "#141010", "#3B2D17", "#FDE4A8", "#181410", "#FFFFFF", "#D99B2B"),
        rarity_5=("#E87A5D", "#271A17", "#E87A5D", "#141010", "#3D231C", "#FFD2C5", "#191312", "#FFFFFF", "#CC5F43"),
        rarity_4=("#C084D8", "#231926", "#C084D8", "#141010", "#36233D", "#F0D4FA", "#18121A", "#FFFFFF", "#A366BC"),
        rarity_1=("#5CC2C2", "#162222", "#5CC2C2", "#141010", "#1E3636", "#C2F2F2", "#121818", "#FFFFFF", "#43A6A6"),
        star_colors={6: "#F7CA6D", 5: "#F5947B", 4: "#D4A0EA", 1: "#7BD8D8"},
        op_name_fg="#F5EFEA",
    ),
}


def build_stylesheet(t: ThemeSpec) -> str:
    return f"""
QWidget {{
    background-color: {t.bg};
    color: {t.text_main};
    font-family: "Malgun Gothic", "Segoe UI", sans-serif;
    font-size: 12px;
}}
QToolTip {{
    background-color: {t.card_bg};
    color: {t.text_main};
    border: 1px solid {t.card_border};
    border-radius: 6px;
    padding: 5px 8px;
}}
QFrame#panelCard, QFrame#headerCard {{
    background-color: {t.card_bg};
    border: 1px solid {t.card_border};
    border-radius: 10px;
}}
QComboBox {{
    background-color: {t.input_bg};
    border: 1px solid {t.input_border};
    border-radius: 7px;
    padding: 6px 10px;
    color: {t.text_main};
    font-size: 12px;
}}
QComboBox:hover {{
    border-color: {t.btn_hover_border};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox QAbstractItemView {{
    background-color: {t.card_bg};
    border: 1px solid {t.card_border};
    border-radius: 6px;
    selection-background-color: {t.primary_bg};
    selection-color: {t.primary_fg};
    color: {t.text_main};
    padding: 4px;
    outline: none;
}}
QPushButton {{
    background-color: {t.btn_bg};
    border: 1px solid {t.btn_border};
    border-radius: 7px;
    padding: 6px 11px;
    color: {t.btn_fg};
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: {t.btn_hover_bg};
    border-color: {t.btn_hover_border};
}}
QPushButton#primaryBtn {{
    background-color: {t.primary_bg};
    border: 1px solid {t.primary_bg};
    color: {t.primary_fg};
    font-size: 13px;
    font-weight: 800;
    border-radius: 8px;
}}
QPushButton#primaryBtn:hover {{
    background-color: {t.primary_hover_bg};
    border-color: {t.primary_hover_bg};
}}
QPushButton#stopBtn {{
    background-color: {t.stop_bg};
    border: 1px solid {t.stop_bg};
    color: {t.stop_fg};
    font-size: 13px;
    font-weight: 800;
    border-radius: 8px;
}}
QPushButton#stopBtn:hover {{
    background-color: {t.stop_hover_bg};
}}
QPushButton#togglePill {{
    background-color: {t.btn_bg};
    border: 1px solid {t.btn_border};
    border-radius: 13px;
    padding: 3px 10px;
    font-size: 11px;
    color: {t.text_sub};
}}
QPushButton#togglePill:checked {{
    background-color: {t.pill_on_bg};
    border-color: {t.pill_on_border};
    color: {t.pill_on_fg};
    font-weight: 700;
}}
QPushButton#ghostBtn {{
    background-color: transparent;
    border: 1px solid {t.btn_border};
    border-radius: 6px;
    padding: 3px 8px;
    font-size: 11px;
    color: {t.text_sub};
}}
QPushButton#ghostBtn:hover {{
    background-color: {t.btn_hover_bg};
    color: {t.text_main};
    border-color: {t.btn_hover_border};
}}
QSlider::groove:horizontal {{
    height: 4px;
    background: {t.slider_track};
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: {t.slider_fill};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {t.slider_handle};
    border: 2px solid {t.bg};
    width: 12px;
    height: 12px;
    margin: -5px 0;
    border-radius: 7px;
}}
QScrollArea {{
    border: none;
    background-color: transparent;
}}
QScrollBar:vertical {{
    background: {t.bg};
    width: 6px;
    border-radius: 3px;
    margin: 2px 0;
}}
QScrollBar::handle:vertical {{
    background: {t.btn_border};
    border-radius: 3px;
    min-height: 28px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}
"""
