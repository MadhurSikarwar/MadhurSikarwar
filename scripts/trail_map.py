"""Redraw the contribution trail map: a year of GitHub activity as marks along a winding trail.

python scripts/trail_map.py [--html FILE]
Runs nightly in GitHub Actions (.github/workflows/trail.yml). Standard library only, and it uses
no font: every label is fixed artwork made on the owner's PC by build_profile.py and read from
assets/profile/trail-art.json. This script draws only shapes, so it changes nothing but the marks.
Data: the public contribution calendar (no token). Each day has a level from 0 (none) to 4 (most).
"""

from pathlib import Path
import argparse
import json
import math
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "profile"
USER = "MadhurSikarwar"
CREAM, PAPER, RUST, BLACK, BRASS = "#f0e4c8", "#dfcfaa", "#c53b2c", "#171410", "#ac8850"

STYLE = """
.mark{animation:mark 9s ease-in-out infinite}
.fire{animation:fire 1.6s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:bottom center}
.ride{animation:ride 1.8s ease-in-out infinite alternate}
.leg-a{animation:leg-a 1.8s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:top center}
.leg-b{animation:leg-b 1.8s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:top center}
@keyframes mark{0%,100%{opacity:.75}50%{opacity:1}}
@keyframes fire{from{transform:scaleY(.82)}to{transform:scaleY(1.12)}}
@keyframes ride{from{transform:translateY(-1px)}to{transform:translateY(2px)}}
@keyframes leg-a{from{transform:rotate(-7deg)}to{transform:rotate(7deg)}}
@keyframes leg-b{from{transform:rotate(7deg)}to{transform:rotate(-7deg)}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def fetch(html_file=None):
    if html_file:
        html = Path(html_file).read_text(encoding="utf-8")
    else:
        request = urllib.request.Request(f"https://github.com/users/{USER}/contributions", headers={"User-Agent": "profile-trail"})
        with urllib.request.urlopen(request, timeout=30) as response:
            html = response.read().decode("utf-8")
    days = {}
    for cell in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", html):
        date = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', cell)
        level = re.search(r'data-level="(\d)"', cell)
        if date and level:
            days[date.group(1)] = int(level.group(1))
    if len(days) < 300:
        # A layout change on GitHub's side; fail loudly rather than commit an empty trail.
        sys.exit(f"Expected a year of contribution cells, found {len(days)}. The calendar page format may have changed.")
    return [days[d] for d in sorted(days)]


def trail_point(t, w, top, bottom):
    """A winding trail from left to right; t runs 0..1."""
    x = 50 + t*(w-140)
    y = (top+bottom)/2 - math.sin(t*math.tau*1.6+.4)*(bottom-top)*.32  # ends low, leaving room for the rider
    return x, y


def draw(levels, w, h, top, bottom, art):
    p = [f'<rect width="{w}" height="{h}" fill="{BLACK}"/>',
         f'<rect x="12" y="12" width="{w-24}" height="{h-24}" fill="none" stroke="{BRASS}" stroke-width=".7" opacity=".5"/>']
    steps = 240
    pts = [trail_point(i/steps, w, top, bottom) for i in range(steps+1)]
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    p.append(f'<path d="{d}" fill="none" stroke="{PAPER}" stroke-width="16" stroke-linecap="round" opacity=".06"/>')
    p.append(f'<path d="{d}" fill="none" stroke="{PAPER}" stroke-width="1" stroke-dasharray="3 6" opacity=".35"/>')
    n = len(levels)
    for i, level in enumerate(levels):
        t = i/(n-1)
        x, y = trail_point(t, w, top, bottom)
        dx, dy = trail_point(min(1, t+.002), w, top, bottom)
        angle = math.degrees(math.atan2(dy-y, dx-x))
        side = 5 if i % 2 else -5  # left and right hooves alternate across the trail
        nx, ny = -math.sin(math.radians(angle))*side, math.cos(math.radians(angle))*side
        cx, cy = x+nx, y+ny
        if level == 0:
            p.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r=".7" fill="{PAPER}" opacity=".18"/>')
        elif level <= 2:
            size = 2.2 + level*1.1
            p.append(f'<g transform="translate({cx:.1f} {cy:.1f}) rotate({angle+90:.0f})" class="mark" style="animation-delay:-{i*.07:.2f}s">'
                     f'<path d="M{-size} {-size*.2} A{size} {size} 0 1 1 {size} {-size*.2}" fill="none" stroke="{CREAM}" stroke-width="{.8+level*.35:.2f}" stroke-linecap="round"/></g>')
        else:
            s = 1 + (level-3)*.35
            p.append(f'<g transform="translate({x:.1f} {y-2:.1f}) scale({s})">'
                     f'<path d="M-6 6 L6 2 M-6 2 L6 6" stroke="{PAPER}" stroke-width="1.4" opacity=".7"/>'
                     f'<path class="fire" style="animation-delay:-{i*.13:.2f}s" d="M0 -12 C5 -6 6 -2 4 3 C2 6 -2 6 -4 3 C-6 -2 -3 -5 0 -12 Z" fill="{RUST}"/>'
                     f'<path class="fire" d="M0 -5 C2 -2 2 1 1 3 C0 4 -1 4 -1.6 3 C-2.4 1 -1.4 -2 0 -5 Z" fill="{CREAM}" opacity=".8"/></g>')
    ex, ey = trail_point(1, w, top, bottom)
    p.append(f'<g transform="translate({ex-60:.1f} {ey-62:.1f}) scale(.42)">{art["rider"]}</g>')
    p.append(art["labels"])
    return p


def svg(w, h, body, title, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">\n'
            f'<title id="title">{title}</title><desc id="desc">{desc}</desc>\n'
            f'<defs><style>{STYLE}</style></defs>\n{"".join(body)}\n</svg>\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", help="read a saved contributions page instead of fetching it")
    args = parser.parse_args()
    art = json.loads((OUT/"trail-art.json").read_text(encoding="utf-8"))
    levels = fetch(args.html)
    active = sum(1 for level in levels if level)
    desc = f"A winding trail across the last year of GitHub activity: {active} of {len(levels)} days have work on them, drawn as hoofprints, with campfires on the busiest days. Redrawn nightly."
    year = draw(levels, 1000, 230, 92, 200, art["desktop"])
    (OUT/"trail.svg").write_text(svg(1000, 230, year, "The trail — a year in the saddle", desc), encoding="utf-8", newline="\n")
    recent = levels[-182:]
    recent_active = sum(1 for level in recent if level)
    half = draw(recent, 600, 300, 120, 270, art["mobile"])
    half_desc = f"A winding trail across the last six months of GitHub activity: {recent_active} of {len(recent)} days have work on them, drawn as hoofprints, with campfires on the busiest days. Redrawn nightly."
    (OUT/"trail-mobile.svg").write_text(svg(600, 300, half, "The trail — six months in the saddle", half_desc), encoding="utf-8", newline="\n")
    print(f"Trail redrawn: {active} active days of {len(levels)}.")


if __name__ == "__main__":
    main()
