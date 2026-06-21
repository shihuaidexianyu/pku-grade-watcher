"""
Grade color helpers based on PkuCuipy/gpa-simulator's score coloring rules.
"""

from dataclasses import dataclass
import math
from typing import Optional


@dataclass(frozen=True)
class HSLColor:
    h: float
    s: float
    l: float

    def css(self) -> str:
        return f"hsl({_format_number(self.h)},{_format_number(self.s)}%,{_format_number(self.l)}%)"


@dataclass(frozen=True)
class GradeColorStyle:
    base_color: str
    background: str
    proportion: float
    is_rainbow: bool = False

    def inline_background_style(self) -> str:
        style = f"background:{self.background};"
        if self.is_rainbow:
            style += "background-size:1800px 200px;"
            style += "animation:rainbow-moving 5s linear infinite;"
        return style


HSL_100 = HSLColor(h=90, s=100, l=70)
HSL_60 = HSLColor(h=-20, s=90, l=60)
HSL_P = HSLColor(h=218, s=20, l=85)
HSL_F = HSLColor(h=-10, s=50, l=50)

PASS_LIKE_GRADES = {"P", "W", "I", "EX", "合格", "通过"}
FAIL_LIKE_GRADES = {"F", "NP", "不合格", "未通过"}

RAINBOW_BACKGROUND = (
    "linear-gradient(-45deg,"
    "#c5fcc5,#ffd1d1,#d1d1ff,#c5fcc5,#ffd1d1,#d1d1ff,"
    "#c5fcc5,#ffd1d1,#d1d1ff,#c5fcc5,#ffd1d1,#d1d1ff,#c5fcc5)"
)


def grade_color_style(grade: object) -> GradeColorStyle:
    """Return the GPA-simulator-style background for a course grade."""
    normalized = _normalize_grade(grade)

    if normalized in FAIL_LIKE_GRADES:
        return _solid_style(HSL_F, proportion=100.0)

    if normalized in PASS_LIKE_GRADES:
        return _solid_style(HSL_P, proportion=100.0)

    score = _parse_score(grade)
    if score is None:
        return _solid_style(HSL_P, proportion=100.0)

    if score < 60:
        return _solid_style(HSL_F, proportion=100.0)

    if math.isclose(score, 100.0):
        return GradeColorStyle(
            base_color=HSL_100.css(),
            background=RAINBOW_BACKGROUND,
            proportion=100.0,
            is_rainbow=True,
        )

    if score > 100:
        return _solid_style(HSL_P, proportion=100.0)

    proportion = _score_to_proportion(score)
    hsl = _interpolate_hsl(proportion / 100.0)
    base_color = hsl.css()
    fade_color = HSLColor(h=hsl.h, s=hsl.s * 0.8, l=hsl.l * 1.1).css()
    progress = _format_number(proportion)

    return GradeColorStyle(
        base_color=base_color,
        background=(
            "linear-gradient(to right,"
            f"{base_color} 0%,"
            f"{base_color} {progress}%,"
            f"{fade_color} {progress}%)"
        ),
        proportion=proportion,
        is_rainbow=False,
    )


def _solid_style(hsl: HSLColor, proportion: float) -> GradeColorStyle:
    base_color = hsl.css()
    return GradeColorStyle(
        base_color=base_color,
        background=base_color,
        proportion=proportion,
        is_rainbow=False,
    )


def _interpolate_hsl(proportion: float) -> HSLColor:
    return HSLColor(
        h=proportion * HSL_100.h + (1 - proportion) * HSL_60.h,
        s=proportion * HSL_100.s + (1 - proportion) * HSL_60.s,
        l=proportion * HSL_100.l + (1 - proportion) * HSL_60.l,
    )


def _score_to_proportion(score: float) -> float:
    gpa = 4.0 - 3.0 * ((100.0 - score) ** 2) / 1600.0
    return 100.0 * (gpa - 1.0) / 3.0


def _parse_score(grade: object) -> Optional[float]:
    if grade is None:
        return None
    try:
        score = float(str(grade).strip())
    except ValueError:
        return None
    if not math.isfinite(score):
        return None
    return score


def _normalize_grade(grade: object) -> str:
    if grade is None:
        return ""
    return str(grade).strip().upper()


def _format_number(value: float) -> str:
    return f"{value:.3f}".rstrip("0").rstrip(".")
