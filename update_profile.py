"""Generate the always-dark neofetch-style profile.svg for IronSpiderBlacks.

Pure Python 3 standard library (zero external dependencies).
Run manually: python update_profile.py
"""

from __future__ import annotations

import datetime
import html
import json
import os
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORTRAIT_PATH = ROOT / "assets" / "portrait_crt.txt"
OUTPUT_SVG = ROOT / "profile.svg"

# ---------------------------------------------------------------------------
# Configuration — edit freely and re-run `python update_profile.py`
# ---------------------------------------------------------------------------
CONFIG = {
    "USERNAME": "IronSpiderBlacks",
    "HEADER_USER": "Alex",
    "HEADER_HOST": "Lab",
    "BIRTH_YEAR": 2007,
    "BIRTH_MONTH": 11,
    "SYSTEM_FIELDS": [
        ("OS", "Windows 11, Garuda Linux"),
        # Uptime is injected dynamically right after OS
        ("Host", "Computer Science Student · Rome"),
        ("Focus", "Web, AI, IoT / RF, CyberSec"),
        ("IDE", "VS Code"),
    ],
    "LANGUAGE_FIELDS": [
        ("Languages.Code", "Python, C++, C, Java"),
        ("Languages.Web", "HTML, CSS"),
        ("Languages.Human", "Italian, English"),
    ],
    "LAB_FIELDS": [
        ("Lab.Software", "Web & Landing Pages, AI, CyberSec"),
        ("Lab.Hardware", "ESP32, LoRa / Meshtastic, IoT, 3D Print"),
    ],
    "CURRENTLY_BUILDING": [
        ("Web", "Modern sites & landing pages"),
        ("RF / IoT", "LoRa / Meshtastic & ESP32 nodes"),
        ("Lab", "AI tools, 3D printing & CyberSec"),
    ],
    # Add contact rows when ready — section renders automatically when non-empty.
    # Examples:
    #   ("Email", "you@example.com"),
    #   ("LinkedIn", "linkedin.com/in/your-handle"),
    #   ("Website", "yourdomain.dev"),
    #   ("Discord", "yourhandle"),
    "CONTACTS": [],
    # Set to True when ready to show live GitHub stats (uses GITHUB_TOKEN if set).
    "ENABLE_GITHUB_STATS": False,
    # Obsidian / Graphite / Crimson palette
    "PALETTE": {
        "bg": "#111317",
        "border": "#2d3139",
        "ascii": "#d4d8df",
        "header": "#f3f4f6",
        "at": "#8b94a5",
        "key": "#e5484d",
        "val": "#d8dce3",
        "dots": "#484e5c",
        "swatches": [
            "#1c1f26",
            "#2d323d",
            "#4b5263",
            "#8b94a5",
            "#d4d8df",
            "#7f1d24",
            "#b92b36",
            "#e5484d",
        ],
    },
}

FONT_FAMILY = (
    "'Consolas', 'SFMono-Regular', 'DejaVu Sans Mono', "
    "'Liberation Mono', ui-monospace, monospace"
)
INFO_COLS = 62
CHAR_ADVANCE_FACTOR = 0.605  # Conservative worst-case monospace advance across OSes


def compute_uptime(birth_year: int, birth_month: int, today: datetime.date | None = None) -> str:
    today = today or datetime.date.today()
    total_months = (today.year - birth_year) * 12 + (today.month - birth_month)
    if total_months < 0:
        total_months = 0
    years, months = divmod(total_months, 12)
    y_lbl = "year" if years == 1 else "years"
    m_lbl = "month" if months == 1 else "months"
    if months == 0:
        return f"{years} {y_lbl}"
    return f"{years} {y_lbl}, {months} {m_lbl}"


def _github_get_json(url: str, token: str | None) -> dict | list:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{CONFIG['USERNAME']}-profile-card",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_stats(username: str, token: str | None = None) -> dict | None:
    """Fetch basic public GitHub stats using only stdlib urllib. Returns None on error."""
    try:
        user = _github_get_json(f"https://api.github.com/users/{username}", token)
        if not isinstance(user, dict):
            return None
        repos = _github_get_json(
            f"https://api.github.com/users/{username}/repos?per_page=100&type=owner",
            token,
        )
        stars = 0
        if isinstance(repos, list):
            stars = sum(int(r.get("stargazers_count", 0)) for r in repos if isinstance(r, dict))
        return {
            "public_repos": int(user.get("public_repos", 0)),
            "followers": int(user.get("followers", 0)),
            "stars": stars,
        }
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, OSError):
        return None


def build_info_rows() -> list[tuple]:
    uptime = compute_uptime(CONFIG["BIRTH_YEAR"], CONFIG["BIRTH_MONTH"])
    rows: list[tuple] = [
        ("header", CONFIG["HEADER_USER"], "@", CONFIG["HEADER_HOST"]),
    ]

    sys_fields = list(CONFIG["SYSTEM_FIELDS"])
    rows.append(("kv", sys_fields[0][0], sys_fields[0][1]))
    rows.append(("kv", "Uptime", uptime))
    for k, v in sys_fields[1:]:
        rows.append(("kv", k, v))

    rows.append(("blank",))
    for k, v in CONFIG["LANGUAGE_FIELDS"]:
        rows.append(("kv", k, v))

    rows.append(("blank",))
    for k, v in CONFIG["LAB_FIELDS"]:
        rows.append(("kv", k, v))

    if CONFIG["CONTACTS"]:
        rows.append(("blank",))
        rows.append(("section", "Contact"))
        for k, v in CONFIG["CONTACTS"]:
            rows.append(("kv", k, v))

    rows.append(("blank",))
    rows.append(("section", "Currently Building"))
    for k, v in CONFIG["CURRENTLY_BUILDING"]:
        rows.append(("kv", k, v))

    if CONFIG["ENABLE_GITHUB_STATS"]:
        stats = fetch_github_stats(
            CONFIG["USERNAME"],
            token=os.environ.get("GITHUB_TOKEN") or None,
        )
        if stats is not None:
            rows.append(("blank",))
            rows.append(("section", "GitHub Stats"))
            rows.append(("kv2", "Repos", str(stats["public_repos"]), "Stars", str(stats["stars"])))
            rows.append(("kv", "Followers", str(stats["followers"])))

    rows.append(("blank",))
    rows.append(("swatches",))
    return rows


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def format_kv_dots(key: str, value: str, cols: int = INFO_COLS) -> str:
    prefix = f". {key}: "
    pad_len = cols - len(prefix) - len(value)
    assert pad_len >= 0, f"Row overflow on {key!r}: {len(prefix) + len(value)} > {cols} ({value!r})"
    if pad_len >= 2:
        return " " + ("." * (pad_len - 1)) + " "
    return " " * (pad_len + 1)


def render_kv2_spans(k1: str, v1: str, k2: str, v2: str, p: dict) -> str:
    left_w = 30
    p1 = f". {k1}: "
    d1 = left_w - len(p1) - len(v1)
    assert d1 >= 0, f"Left kv2 overflow on {k1!r}"
    sep1 = (" " + ("." * (d1 - 1)) + " ") if d1 >= 2 else (" " * (d1 + 1))

    right_w = INFO_COLS - left_w - 3  # " | "
    p2 = f"{k2}: "
    d2 = right_w - len(p2) - len(v2)
    assert d2 >= 0, f"Right kv2 overflow on {k2!r}"
    sep2 = (" " + ("." * (d2 - 1)) + " ") if d2 >= 2 else (" " * (d2 + 1))

    return (
        f'<tspan fill="{p["dots"]}">. </tspan>'
        f'<tspan fill="{p["key"]}">{esc(k1)}:</tspan>'
        f'<tspan fill="{p["dots"]}">{sep1}</tspan>'
        f'<tspan fill="{p["val"]}">{esc(v1)}</tspan>'
        f'<tspan fill="{p["dots"]}"> | </tspan>'
        f'<tspan fill="{p["key"]}">{esc(k2)}:</tspan>'
        f'<tspan fill="{p["dots"]}">{sep2}</tspan>'
        f'<tspan fill="{p["val"]}">{esc(v2)}</tspan>'
    )


def build_svg(ascii_lines: list[str], info_rows: list[tuple]) -> str:
    p = CONFIG["PALETTE"]

    ascii_font = 13.5
    ascii_lh = 15.5
    info_font = 16.0
    info_lh = 23.0

    ascii_cols = max(len(line) for line in ascii_lines)
    ascii_rows = len(ascii_lines)
    ascii_w = int(round(ascii_cols * ascii_font * CHAR_ADVANCE_FACTOR)) + 1
    ascii_h = int(round(ascii_rows * ascii_lh))

    info_w = int(round(INFO_COLS * info_font * CHAR_ADVANCE_FACTOR)) + 2
    info_h = int(round(len(info_rows) * info_lh))

    pad_x = 38
    pad_y = 38
    gap_x = 36

    content_h = max(ascii_h, info_h)
    total_w = pad_x + ascii_w + gap_x + info_w + pad_x
    total_h = pad_y + content_h + pad_y

    ascii_x = pad_x
    info_x = pad_x + ascii_w + gap_x

    y_ascii_0 = pad_y + (content_h - ascii_h) / 2.0
    y_info_0 = pad_y + (content_h - info_h) / 2.0

    ascii_baseline = ascii_font * 0.80
    info_baseline = info_font * 0.80

    aria_label = esc(f"{CONFIG['HEADER_USER']}@{CONFIG['HEADER_HOST']} - {CONFIG['USERNAME']} profile card")
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w} {total_h}" '
        f'width="{total_w}" height="{total_h}" role="img" aria-label="{aria_label}">',
        "<style>",
        f"  .mono {{ font-family: {FONT_FAMILY}; font-variant-ligatures: none; }}",
        f"  .ascii {{ font-size: {ascii_font}px; fill: {p['ascii']}; }}",
        f"  .info {{ font-size: {info_font}px; fill: {p['val']}; }}",
        "  .bold { font-weight: 700; }",
        "</style>",
        f'<rect x="1" y="1" width="{total_w - 2}" height="{total_h - 2}" rx="12" ry="12" '
        f'fill="{p["bg"]}" stroke="{p["border"]}" stroke-width="2" />',
        '<g class="mono ascii">',
    ]

    for i, line in enumerate(ascii_lines):
        y = y_ascii_0 + i * ascii_lh + ascii_baseline
        parts.append(
            f'  <text x="{ascii_x}" y="{y:.1f}" xml:space="preserve">{esc(line)}</text>'
        )
    parts.append("</g>")

    parts.append('<g class="mono info">')
    swatch_elements: list[str] = []

    for i, row in enumerate(info_rows):
        kind = row[0]
        if kind == "blank":
            continue
        y = y_info_0 + i * info_lh + info_baseline

        if kind == "header":
            _, user, at, host = row
            prefix_len = len(f"{user}{at}{host} ")
            rule_len = max(0, INFO_COLS - prefix_len)
            rule = "-" * rule_len
            parts.append(
                f'  <text x="{info_x}" y="{y:.1f}" xml:space="preserve">'
                f'<tspan class="bold" fill="{p["header"]}">{esc(user)}</tspan>'
                f'<tspan class="bold" fill="{p["at"]}">{esc(at)}</tspan>'
                f'<tspan class="bold" fill="{p["header"]}">{esc(host)} </tspan>'
                f'<tspan fill="{p["dots"]}">{rule}</tspan>'
                f"</text>"
            )
        elif kind == "section":
            _, title = row
            prefix_len = len(f"{title} ")
            rule_len = max(0, INFO_COLS - prefix_len)
            rule = "-" * rule_len
            parts.append(
                f'  <text x="{info_x}" y="{y:.1f}" xml:space="preserve">'
                f'<tspan class="bold" fill="{p["header"]}">{esc(title)} </tspan>'
                f'<tspan fill="{p["dots"]}">{rule}</tspan>'
                f"</text>"
            )
        elif kind == "kv":
            _, key, value = row
            dots = format_kv_dots(key, value)
            parts.append(
                f'  <text x="{info_x}" y="{y:.1f}" xml:space="preserve">'
                f'<tspan fill="{p["dots"]}">. </tspan>'
                f'<tspan fill="{p["key"]}">{esc(key)}:</tspan>'
                f'<tspan fill="{p["dots"]}">{dots}</tspan>'
                f'<tspan fill="{p["val"]}">{esc(value)}</tspan>'
                f"</text>"
            )
        elif kind == "kv2":
            _, k1, v1, k2, v2 = row
            inner = render_kv2_spans(k1, v1, k2, v2, p)
            parts.append(
                f'  <text x="{info_x}" y="{y:.1f}" xml:space="preserve">{inner}</text>'
            )
        elif kind == "swatches":
            sw_w, sw_h, sw_gap = 34, 14, 8
            sy = y_info_0 + i * info_lh + (info_lh - sw_h) / 2.0
            for idx, col in enumerate(p["swatches"]):
                sx = info_x + idx * (sw_w + sw_gap)
                swatch_elements.append(
                    f'  <rect x="{sx}" y="{sy:.1f}" width="{sw_w}" height="{sw_h}" rx="3" ry="3" fill="{col}" />'
                )

    parts.append("</g>")
    if swatch_elements:
        parts.append("<g>")
        parts.extend(swatch_elements)
        parts.append("</g>")
    parts.append("</svg>\n")
    return "\n".join(parts)


def main() -> None:
    ascii_lines = PORTRAIT_PATH.read_text(encoding="utf-8").splitlines()
    if not ascii_lines:
        raise ValueError(f"Portrait file is empty: {PORTRAIT_PATH}")

    info_rows = build_info_rows()
    svg = build_svg(ascii_lines, info_rows)

    # Validate XML well-formedness before writing
    ET.fromstring(svg)
    OUTPUT_SVG.write_text(svg, encoding="utf-8")

    uptime = compute_uptime(CONFIG["BIRTH_YEAR"], CONFIG["BIRTH_MONTH"])
    print(
        f"Generated {OUTPUT_SVG.name} ({len(svg)} bytes) — "
        f"{CONFIG['HEADER_USER']}@{CONFIG['HEADER_HOST']}, "
        f"ascii={max(len(l) for l in ascii_lines)}x{len(ascii_lines)}, "
        f"rows={len(info_rows)}, uptime={uptime!r}"
    )


if __name__ == "__main__":
    main()
