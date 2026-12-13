import argparse
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIGNATURES = ROOT / "signatures"
SVG_NS = "http://www.w3.org/2000/svg"

# Profile content
TITLE = "MI77-LAB"
MOTTO = "The conceptual, the abstract, and the executable."
DESCRIPTION = (
    # "Software engineering, computational systems "
    "Computation, and the art of composition."
)
PRINCIPLES = (
    "Abstraction", "Composition", "Implementation",
    "Optimization", "Architecture",
)
ECOSYSTEM = (
    "Python", "SQL",
    "Polars", "pandas",
    "NumPy", "SciPy", "Numba",
    "Keras", "PyTorch", "TensorFlow",
    "SQLAlchemy",
)
SIGNATURE = "— mirabelleding"
SIGNATURE_FONT = "Georgia, serif"
SIGNATURE_SIZE = 17
SIGNATURE_WEIGHT = 400
SIGNATURE_ITALIC = True
SIGNATURE_COLOR = "#DFC0E3"
FOOTER = "mirabelleding@MI77-LAB"
FOOTER_SIZE = 16
FOOTER_COLOR = "#A4A4A4"
FOOTER_WEIGHT = 400
FOOTER_GAP = 24

# MI77 palette
BACKGROUND = "#1a1a1a"
BORDER = "#3a343d"
DIVIDER = "#38333c"
PURPLE = "#c4a6fe"
PINK = "#ffb2da"
KEYWORD = "#f0a6ca"
TITLE_START = "#c3a5ff"
FOREGROUND = "#ffe5f8"
BODY = "#d7d3dc"
SEPARATOR = "#817889"
CARD = "#201e22"
CARD_BORDER = "#37313b"
CARD_TITLE = "#f5e8f5"
CARD_TEXT = "#c7c2cb"
BADGE = "#27232c"
BADGE_BORDER = "#403746"
BADGE_PURPLE = "#d3baff"
PRINCIPLES_GRADIENT = (
    (0.0, "#AF87FF"),
    (0.7, "#F0A6CA"),
    (1.0, "#F790C5"),
)

# Kirakira effects
ENABLE_KIRAKIRA = True
TITLE_GLOW = True
CARD_GLOW = True
GLINT_ANIMATION = True
TITLE_GLOW_BLUR = 3.0
TITLE_GLOW_OPACITY = 0.25
CARD_GLOW_BLUR = 2.8
CARD_GLOW_OPACITY = 0.30
GLINT_COLOR = "#fff2fa"
GLINT_THRESHOLD = 0.45
GLINT_RADIUS = 5.5
GLINT_GAIN = 9.0
GLINT_OPACITY = 0.92

# Normalized positions on the title's glyph bounds, not the canvas.
# Only bright pixels inside these windows produce a glint.
TITLE_HIGHLIGHTS = ((0.022, 0.08), (0.95, 0.13))
TITLE_WINDOW = (0.022, 0.13)
# Card accent bar endpoints; indices are zero-based.
CARD_HIGHLIGHTS = frozenset({0, 3})

# Geometry and typography
WIDTH = 1024
MARGIN = 48
BANNER_MARGIN = 24
BANNER_TRIM = 170  # In original banner viewBox units
SIGNATURE_GAP = 49
SIGNATURE_INSET = 18
SECTION_GAP = 20
BOTTOM_PADDING = 16
COLUMN_GAP = 16
ROW_GAP = 11
SANS = "Inter, Arial, sans-serif"
MONO = "DejaVu Sans Mono, monospace"
MONO_ADVANCE = 0.602


@dataclass(frozen=True)
class Domain:
    title: str
    lines: tuple[str, ...]
    icon: str


DOMAINS = (
    Domain(
        "Software Engineering",
        (
            "Composable architecture · Reusable abstractions",
            "Workflow orchestration · Developer tooling · CI/CD",
        ),
        "layers",
    ),
    Domain(
        "Computational Modelling",
        (
            "Stochastic modelling · Probabilistic inference",
            "Scientific computing · Algorithmic optimization",
        ),
        "chart",
    ),
    Domain(
        "Machine Intelligence",
        (
            "Machine learning · Neural networks · Computer vision",
            "NLP · Agentic systems · Intelligent automation",
        ),
        "network",
    ),
    Domain(
        "Data & Infrastructure",
        (
            "Database engineering · Data pipelines",
            "Query optimization · Interoperability",
        ),
        "database",
    ),
)

ICONS = {
    "layers": (
        "M1 8L12 2L23 8L12 14Z"
        "M1 12L12 18L23 12M1 16L12 22L23 16"
    ),
    "chart": "M2 2V22H24M5 17L10 10L14 14L22 5M18 5H22V9",
    "network": "M5 5L19 5L12 19L5 5M5 5L19 19M19 5L5 19",
    "database": (
        "M2 5C2 1 22 1 22 5S2 9 2 5ZM2 5V19"
        "C2 23 22 23 22 19V5M2 12C2 16 22 16 22 12"
    ),
}


def text(
    x: float, y: float, value: str, size: int, color: str,
    *,
    family: str = SANS,
    weight: int = 400,
    anchor: str = "start",
    italic: bool = False,
    spacing: float = 0,
) -> str:
    return (
        f'<text x="{x:g}" y="{y:g}" font-family="{family}" '
        f'font-size="{size}" font-weight="{weight}" fill="{color}" '
        f'text-anchor="{anchor}" '
        f'font-style="{"italic" if italic else "normal"}" '
        f'letter-spacing="{spacing:g}">{escape(value)}</text>'
    )


def rect(
    x: float, y: float, width: float, height: float,
    radius: float, fill: str, stroke: str = "none",
) -> str:
    return (
        f'<rect x="{x:g}" y="{y:g}" width="{width:g}" '
        f'height="{height:g}" rx="{radius:g}" fill="{fill}" '
        f'stroke="{stroke}"/>'
    )


def divider(y: float) -> str:
    return (
        f'<path d="M{MARGIN} {y:g}H{WIDTH - MARGIN}" '
        f'stroke="{DIVIDER}"/>'
    )


def glow_filter(
    name: str, blur: float, opacity: float,
) -> str:
    return (
        f'<filter id="{name}" x="-100%" y="-100%" '
        'width="300%" height="300%" '
        'color-interpolation-filters="sRGB">'
        f'<feGaussianBlur in="SourceGraphic" stdDeviation="{blur:g}" '
        'result="blur"/>'
        '<feComponentTransfer in="blur" result="glow">'
        f'<feFuncA type="linear" slope="{opacity:g}"/>'
        '</feComponentTransfer>'
        '<feMerge><feMergeNode in="glow"/>'
        '<feMergeNode in="SourceGraphic"/></feMerge></filter>'
    )


def glint_filter() -> str:
    """Spread bright source pixels into a diffraction-like cross."""
    threshold = GLINT_THRESHOLD
    radius = GLINT_RADIUS
    gain = GLINT_GAIN
    parts = [
        '<filter id="mi77-glint" x="-80%" y="-80%" '
        'width="260%" height="260%" '
        'color-interpolation-filters="sRGB">',
        # Compute luminance into alpha, then exclude transparent pixels.
        '<feColorMatrix in="SourceGraphic" type="matrix" '
        'values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0 '
        f'0.2126 0.7152 0.0722 0 {-threshold:g}" result="luma"/>',
        '<feComposite in="luma" in2="SourceAlpha" '
        'operator="in" result="seed"/>',
        '<feComponentTransfer in="seed" result="bright">'
        f'<feFuncA type="linear" slope="{1 / (1 - threshold):g}"/>'
        '</feComponentTransfer>',
    ]
    # Narrow horizontal and vertical streaks plus a soft central bloom.
    for name, dx, dy, strength in (
        ("horizontal", radius, 0.35, gain),
        ("vertical", 0.35, radius * 1.25, gain),
        ("bloom", 2.0, 2.0, gain * 0.65),
    ):
        parts.extend([
            '<feGaussianBlur in="bright" '
            f'stdDeviation="{dx:g} {dy:g}" result="{name}-blur"/>',
            f'<feComponentTransfer in="{name}-blur" '
            f'result="{name}"><feFuncA type="linear" '
            f'slope="{strength:g}"/></feComponentTransfer>',
        ])

    parts.extend([
        '<feMerge result="rays"><feMergeNode in="horizontal"/>'
        '<feMergeNode in="vertical"/><feMergeNode in="bloom"/>'
        '<feMergeNode in="bright"/></feMerge>',
        f'<feFlood flood-color="{GLINT_COLOR}" result="tint"/>',
        '<feComposite in="tint" in2="rays" operator="in"/>',
        '</filter>',
    ])

    return "\n".join(parts)


def title_mask() -> str:
    """Select small regions of the rendered title's actual ink."""
    rx, ry = TITLE_WINDOW
    windows = "".join(
        f'<ellipse cx="{x:g}" cy="{y:g}" rx="{rx:g}" '
        f'ry="{ry:g}" fill="url(#mi77-highlight-window)"/>'
        for x, y in TITLE_HIGHLIGHTS
    )

    return (
        '<radialGradient id="mi77-highlight-window">'
        '<stop stop-color="white"/>'
        '<stop offset=".4" stop-color="white"/>'
        '<stop offset="1" stop-color="white" stop-opacity="0"/>'
        '</radialGradient>'
        '<mask id="mi77-title-window" maskUnits="objectBoundingBox" '
        'maskContentUnits="objectBoundingBox" '
        'x="0" y="0" width="1" height="1" '
        'style="mask-type:alpha">'
        f'{windows}</mask>'
    )


def render_defs() -> str:
    parts = [
        '<linearGradient id="mi77-accent" x1="0" y1="0" '
        'x2="1" y2="0">'
        f'<stop stop-color="{TITLE_START}"/>'
        f'<stop offset="1" stop-color="{PINK}"/>'
        '</linearGradient>',
    ]

    if ENABLE_KIRAKIRA:
        if not 0 <= GLINT_THRESHOLD < 1:
            raise ValueError("GLINT_THRESHOLD must be in [0, 1)")

        if TITLE_GLOW:
            parts.append(glow_filter(
                "mi77-title-glow", TITLE_GLOW_BLUR, TITLE_GLOW_OPACITY,
            ))

        if CARD_GLOW:
            parts.append(glow_filter(
                "mi77-card-glow", CARD_GLOW_BLUR, CARD_GLOW_OPACITY,
            ))

        parts.extend([glint_filter(), title_mask()])

    return "<defs>" + "\n".join(parts) + "</defs>"


def render_glint(
    source: str, period: float, delay: float = 0,
) -> str:
    """Filter the supplied highlight geometry, not an empty position."""
    animation = ""

    if GLINT_ANIMATION and period > 0:
        animation = (
            ' style="animation: mi77-glint-pulse '
            f'{period:g}s {delay:g}s ease-in-out infinite"'
        )

    return (
        f'<g aria-hidden="true" opacity="{GLINT_OPACITY:g}">'
        f'<g class="mi77-glint"{animation} '
        f'filter="url(#mi77-glint)">{source}</g></g>'
    )


def render_title(y: float) -> str:
    title = text(
        MARGIN, y + 56, TITLE, 46, "url(#mi77-accent)",
        weight=700, spacing=-1.5,
    )

    if not ENABLE_KIRAKIRA:
        return title

    base = title

    if TITLE_GLOW:
        base = f'<g filter="url(#mi77-title-glow)">{title}</g>'

    source = f'<g mask="url(#mi77-title-window)">{title}</g>'

    return base + render_glint(source, 4.0)


def render_accent_glint(
    x: float, y: float, color: str, index: int,
) -> str:
    """The seed coincides with the round cap of the accent stroke."""
    bounds = rect(x - 16, y - 16, 32, 32, 0, "transparent")
    seed = (
        f'<circle cx="{x:g}" cy="{y:g}" r="1.25" '
        f'fill="{color}"/>'
    )

    return render_glint(bounds + seed, 3.6 + index * 0.4, -index)


def compact_banner(banner: ET.Element) -> None:
    """Remove the redundant label and raise the GitHub signature."""
    ns = f"{{{SVG_NS}}}"
    shift = f"translate(0 {-BANNER_TRIM + 40})"

    for element in list(banner):
        clip = element.get("clip-path")
        caret = element.find(f"{ns}rect")
        caret_color = (
            caret.get("fill")
            if element.get("class") == "caret" and caret is not None
            else None
        )
        is_logo = (
            element.tag == f"{ns}path"
            and element.get("fill") == "#f1f6fc"
        )

        if clip == "url(#typing-3)" or caret_color == "#8f5d7c":
            banner.remove(element)

        elif (
            is_logo or clip == "url(#typing-2)"
            or caret_color == "#f1f6fc"
        ):
            element.set("transform", shift)

    defs = banner.find(f"{ns}defs")

    if defs is not None:
        clip = defs.find(f"{ns}clipPath[@id='typing-3']")

        if clip is not None:
            defs.remove(clip)

    style = banner.find(f"{ns}style")

    if style is not None and style.text:
        style.text = re.sub(
            r"#typing-3 rect\s*\{[^}]*\}\s*", "", style.text,
        )

    description = banner.find(f"{ns}desc")

    if description is not None and description.text:
        description.text = description.text.removesuffix(
            "; MI77-LAB"
        )


def embed_banner(source: Path) -> tuple[str, float, str]:
    """Embed a compact version of the animated signature."""
    banner = ET.fromstring(source.read_text(encoding="utf-8"))

    if banner.tag != f"{{{SVG_NS}}}svg":
        raise ValueError("Expected an SVG root element in the banner")

    x, y, width, height = map(
        float, banner.attrib["viewBox"].split()
    )
    height -= BANNER_TRIM

    if height <= 0:
        raise ValueError("Banner trim must leave a positive height")

    compact_banner(banner)
    banner.set("viewBox", f"{x:g} {y:g} {width:g} {height:g}")
    banner.set("overflow", "hidden")
    available = WIDTH - 2 * BANNER_MARGIN
    scaled_height = available * height / width
    banner.set("x", str(BANNER_MARGIN))
    banner.set("y", str(BANNER_MARGIN))
    banner.set("width", str(available))
    banner.set("height", str(scaled_height))
    banner.set("id", "original-signature")
    description = banner.findtext(f"{{{SVG_NS}}}desc", default="")
    ET.register_namespace("", SVG_NS)
    ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

    return (
        ET.tostring(banner, encoding="unicode"),
        scaled_height, description,
    )


def render_principles(y: float) -> tuple[str, float]:
    x = MARGIN
    size = 15

    width = (
        sum(len(p) for p in PRINCIPLES) * size * MONO_ADVANCE
        + max(0, len(PRINCIPLES) - 1) * 29
    )
    end = min(MARGIN + width, WIDTH - MARGIN)

    stops = "".join(
        f'<stop offset="{offset:g}" stop-color="{color}"/>'
        for offset, color in PRINCIPLES_GRADIENT
    )
    parts = [
        '<defs><linearGradient id="principles-gradient" '
        'gradientUnits="userSpaceOnUse" '
        f'x1="{MARGIN}" y1="0" x2="{end:g}" y2="0">'
        f'{stops}</linearGradient></defs>'
    ]

    for i, principle in enumerate(PRINCIPLES):
        width = len(principle) * size * MONO_ADVANCE
        separator_width = 18 if i and x != MARGIN else 0

        if width > WIDTH - 2 * MARGIN:
            raise ValueError(f"Principle too long: {principle}")

        if x + separator_width + width > WIDTH - MARGIN:
            x, y = MARGIN, y + 22
            separator_width = 0

        if separator_width:
            parts.append(
                text(x, y, "·", size, SEPARATOR, family=MONO)
            )
            x += separator_width

        color = "url(#principles-gradient)"
        parts.append(text(x, y, principle, size, color, family=MONO))
        x += width + 11

    return "\n".join(parts), y


def render_domain(
    domain: Domain, index: int, x: float, y: float,
    width: float, height: float,
) -> str:
    color = (PURPLE, PINK)[(index // 2 + index % 2) % 2]
    icon = ICONS[domain.icon]
    accent = (
        f'<path d="M{x + 2:g} {y + 13:g}V{y + height - 13:g}" '
        f'stroke="{color}" stroke-width="2.5" '
        'stroke-linecap="round"/>'
    )

    if ENABLE_KIRAKIRA and CARD_GLOW:
        bounds = rect(x - 5, y, 14, height, 0, "transparent")
        accent = (
            f'<g filter="url(#mi77-card-glow)">{bounds}{accent}</g>'
        )

    parts = [
        rect(x, y, width, height, 8, CARD, CARD_BORDER),
        accent,
        (
            f'<g transform="translate({x + 15:g} {y + 13:g}) '
            'scale(.8)" '
            f'fill="none" stroke="{color}" stroke-width="1.6" '
            'stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{icon}"/></g>'
        ),
        text(
            x + 44, y + 27, domain.title, 19, CARD_TITLE, weight=600,
        ),
        text(
            x + width - 18, y + 25, f"{index + 1:02d}", 12, color,
            family=MONO, anchor="end",
        ),
    ]
    if ENABLE_KIRAKIRA and index in CARD_HIGHLIGHTS:
        parts.append(render_accent_glint(x + 2, y + 13, color, index))

    parts.extend(
        text(x + 16, y + 48 + i * 18, line, 15, CARD_TEXT)
        for i, line in enumerate(domain.lines)
    )

    return "\n".join(parts)


def render_domains(y: float) -> tuple[str, float]:
    parts = []
    width = (WIDTH - 2 * MARGIN - COLUMN_GAP) / 2

    for start in range(0, len(DOMAINS), 2):
        row = DOMAINS[start:start + 2]
        height = max(76, 40 + 18 * max(len(d.lines) for d in row))

        for col, domain in enumerate(row):
            x = MARGIN + col * (width + COLUMN_GAP)
            parts.append(
                render_domain(domain, start + col, x, y, width, height)
            )

        y += height + ROW_GAP

    return "\n".join(parts), y - ROW_GAP if parts else y


def render_ecosystem(y: float) -> tuple[str, float]:
    parts = []
    x = MARGIN
    size = 14

    for i, name in enumerate(ECOSYSTEM):
        width = len(name) * size * MONO_ADVANCE + 22

        if width > WIDTH - 2 * MARGIN:
            raise ValueError(f"Ecosystem label too long: {name}")

        if x + width > WIDTH - MARGIN:
            x, y = MARGIN, y + 36

        color = (BADGE_PURPLE, PINK)[i % 2]
        parts.extend([
            rect(x, y, width, 29, 5, BADGE, BADGE_BORDER),
            text(
                x + width / 2, y + 19, name, size, color,
                family=MONO, anchor="middle",
            ),
        ])
        x += width + 7

    return "\n".join(parts), y + 29 if parts else y


def render_profile(source: Path) -> str:
    banner, banner_height, banner_description = embed_banner(source)
    y = round(BANNER_MARGIN + banner_height) + 10
    parts = [
        banner,
        divider(y),
        render_title(y),
        text(
            MARGIN, y + 91, MOTTO, 22, FOREGROUND,
            weight=500,
            italic=True,
        ),
        text(MARGIN, y + 134, DESCRIPTION, 19, BODY),
    ]
    principles, y = render_principles(y + 185)
    y += SIGNATURE_GAP - 29
    parts.extend([
        principles,
        text(
            WIDTH - MARGIN - SIGNATURE_INSET, y,
            SIGNATURE, SIGNATURE_SIZE, SIGNATURE_COLOR,
            family=SIGNATURE_FONT,
            weight=SIGNATURE_WEIGHT,
            italic=SIGNATURE_ITALIC,
            anchor="end",
        ),
        divider(y + SECTION_GAP),
        text(
            MARGIN, y + SECTION_GAP + 30,
            "// domains", 16, PURPLE,
            family=MONO,
            weight=500,
        ),
    ])
    domains, y = render_domains(y + SECTION_GAP + 46)
    parts.append(domains)
    parts.append(
        text(
            MARGIN, y + 31, "// ecosystem", 16, PURPLE,
            family=MONO,
            weight=500,
        )
    )
    ecosystem, y = render_ecosystem(y + 46)
    y += 15
    parts.extend([ecosystem, divider(y)])

    y += FOOTER_GAP
    parts.append(
        text(
            MARGIN, y, FOOTER, FOOTER_SIZE, FOOTER_COLOR,
            family=MONO,
            weight=FOOTER_WEIGHT,
        )
    )
    height = y + BOTTOM_PADDING
    description = ". ".join((
        banner_description,
        MOTTO, DESCRIPTION,
        ", ".join(PRINCIPLES), SIGNATURE,
        "Technical domains: " + ", ".join(d.title for d in DOMAINS),
        "Core ecosystem: " + ", ".join(ECOSYSTEM),
    ))
    header = (
        f'<svg xmlns="{SVG_NS}" viewBox="0 0 {WIDTH} {height:g}" '
        f'width="{WIDTH}" height="{height:g}" role="img" '
        'aria-labelledby="profile-title profile-description">\n'
        f'<title id="profile-title">{escape(TITLE)}</title>\n'
        '<desc id="profile-description">'
        f'{escape(description)}</desc>\n'
        '<style>@keyframes mi77-glint-pulse {'
        '0%,100% {opacity:.18} 40% {opacity:1} '
        '65% {opacity:.35}} '
        '@media (prefers-reduced-motion: reduce) {'
        '.mi77-glint {animation:none !important;}}'
        '</style>\n'
        f'{render_defs()}\n'
    )
    background = rect(0, 0, WIDTH, height, 14, BACKGROUND)
    border = rect(0.5, 0.5, WIDTH - 1, height - 1, 14, "none", BORDER)

    return "\n".join([header, background, border, *parts, "</svg>\n"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--banner", type=Path,
        default=SIGNATURES / "mi77_banner_lab.svg",
    )
    parser.add_argument(
        "--output", type=Path,
        default=SIGNATURES / "mi77_profile.svg",
    )
    args = parser.parse_args()

    if args.banner.resolve() == args.output.resolve():
        parser.error(
            "The output must not overwrite the source banner"
        )

    svg = render_profile(args.banner)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(svg, encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
