"""Build the RDR2-inspired GitHub profile artwork.

python scripts/build_profile.py [--check] [--font PATH] [--social]
Requires fontTools. All lettering is outlined from a local copy of Chinese Rocks
(Typodermic), so the finished SVGs contain fixed artwork and no font files.
The finished SVGs have no JavaScript or external dependencies.
Also writes README.md; edit its copy here (MISSIONS, STRANGERS, INTRO), not in the README.
Camp ledger counts come from assets/profile/ledger.json (scripts/refresh_ledger.py).
"""

from html import escape
from html.parser import HTMLParser
from pathlib import Path
import argparse
import json
import base64
import math
import random
import xml.etree.ElementTree as ET

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "profile"
BLACK = "#171410"
RED = "#a92520"
RUST = "#c53b2c"
PAPER = "#dfcfaa"
CREAM = "#f0e4c8"
FADED = "#806b4f"
INK = "#352c22"
BRASS = "#ac8850"
FONT = None
HERO_ART = OUT / 'art' / 'frontier-scene-v2.webp'
LEDGER = OUT / 'ledger.json'
USER = 'MadhurSikarwar'
DEFAULT_FONT = ROOT / 'output' / 'fonts' / 'chinese-rocks' / 'chinese rocks rg.otf'
TEXT_SCALE = 1.12  # Chinese Rocks is condensed; set it a little larger than the serif it replaced.

STYLE = """
.turn{animation:turn 42s linear infinite;transform-origin:0 0}
.counter{animation-direction:reverse}
.signal{stroke-dasharray:5 17;animation:signal 3s linear infinite}
.trace{stroke-dasharray:1200;animation:trace 12s ease-in-out infinite}
.wave{animation:wave 3.7s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:center}
.beat{animation:beat 4.8s ease-in-out infinite}
.dust{animation:dust 15s linear infinite}
.smoke{animation:smoke 18s ease-in-out infinite alternate}
.scene-drift{animation:scene-drift 32s ease-in-out infinite alternate;transform-origin:75% 60%}
.ride{animation:ride 1.8s ease-in-out infinite alternate}
.travel{animation:travel 40s linear infinite;animation-delay:-13s}
.leg-a{animation:leg-a 1.8s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:top center}
.leg-b{animation:leg-b 1.8s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:top center}
.underline{stroke-dasharray:430;animation:underline 9s ease-in-out infinite}
.stamp{animation:stamp 12s ease-in-out infinite}
.string{animation:string 1.1s ease-in-out infinite alternate}
.star{animation:star 6s ease-in-out infinite}
.settle{animation:settle .8s ease-out both}
@keyframes turn{to{transform:rotate(360deg)}}
@keyframes signal{to{stroke-dashoffset:-88}}
@keyframes trace{0%{stroke-dashoffset:1200}45%,80%{stroke-dashoffset:0}100%{stroke-dashoffset:-1200}}
@keyframes wave{from{transform:scaleY(.58)}to{transform:scaleY(1.16)}}
@keyframes beat{0%,100%{opacity:.2}15%,40%{opacity:1}}
@keyframes dust{0%{transform:translate(0,0);opacity:0}15%{opacity:.5}85%{opacity:.3}100%{transform:translate(100px,-38px);opacity:0}}
@keyframes smoke{from{transform:translateX(-25px);opacity:.1}to{transform:translateX(30px);opacity:.22}}
@keyframes scene-drift{from{transform:scale(1.012)}to{transform:scale(1.045) translate(-4px,-2px)}}
@keyframes ride{from{transform:translateY(-1px)}to{transform:translateY(2px)}}
@keyframes travel{0%{transform:translateX(-70px);opacity:0}8%,82%{opacity:1}100%{transform:translateX(310px);opacity:0}}
@keyframes leg-a{from{transform:rotate(-7deg)}to{transform:rotate(7deg)}}
@keyframes leg-b{from{transform:rotate(7deg)}to{transform:rotate(-7deg)}}
@keyframes underline{0%,8%{stroke-dashoffset:430}30%,85%{stroke-dashoffset:0}100%{stroke-dashoffset:-430}}
@keyframes stamp{0%,100%{opacity:.65}25%,75%{opacity:.95}}
@keyframes string{from{transform:translateX(-.7px)}to{transform:translateX(.7px)}}
@keyframes star{0%,100%{opacity:.35}50%{opacity:.9}}
@keyframes settle{from{opacity:.8;transform:translateY(3px)}to{opacity:1;transform:translateY(0)}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}.trace,.underline{stroke-dasharray:none}.dust{opacity:.2}.beat,.star,.stamp{opacity:.8}}
"""


def attrs(values):
    return " ".join(f'{k.replace("_", "-")}="{escape(str(v), quote=True)}"' for k, v in values.items())


def text_width(value, size, spacing=0):
    em = size*TEXT_SCALE/FONT["head"].unitsPerEm
    cmap = FONT.getBestCmap()
    return sum(FONT["hmtx"].metrics[cmap[ord(c)]][0]*em + spacing for c in value) - spacing


def text(x, y, value, size=16, color=INK, cls="", **values):
    """Outline a run of lettering into one path, so every word is fixed artwork in the display face."""
    anchor = values.pop("text_anchor", "start")
    spacing = float(values.pop("letter_spacing", 0))
    values.pop("font_weight", None)
    style = f'fill:{color};' + values.pop("style", "")
    em = size*TEXT_SCALE/FONT["head"].unitsPerEm
    cursor = x - {"start": 0, "middle": .5, "end": 1}[anchor]*text_width(value, size, spacing)
    glyphs = FONT.getGlyphSet()
    cmap = FONT.getBestCmap()
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for letter in value:
        name = cmap[ord(letter)]
        glyphs[name].draw(TransformPen(pen, (em, 0, 0, -em, cursor, y)))
        cursor += FONT["hmtx"].metrics[name][0]*em + spacing
    return f'<path {attrs(dict(d=pen.getCommands() or "M0 0", **{"class": cls}, style=style, data_label=value, **values))}/>'


def group(content, transform="", cls="", **values):
    return f'<g {attrs(dict(transform=transform, **{"class": cls}, **values))}>{content}</g>'


def line(x1, y1, x2, y2, color=INK, **values):
    return f'<line {attrs(dict(x1=x1, y1=y1, x2=x2, y2=y2, stroke=color, **values))}/>'


def path(d, color=INK, **values):
    return f'<path {attrs(dict(d=d, fill="none", stroke=color, stroke_linecap="round", stroke_linejoin="round", **values))}/>'


def circle(x, y, r, color="none", **values):
    return f'<circle {attrs(dict(cx=round(x, 2), cy=round(y, 2), r=r, fill=color, **values))}/>'


def rect(x, y, w, h, color="none", **values):
    return f'<rect {attrs(dict(x=x, y=y, width=w, height=h, fill=color, **values))}/>'


def headline(value, x, baseline, width, height, color=INK, worn=True):
    """Outline only the actual heading, so the rendering needs no installed font."""
    glyphs = FONT.getGlyphSet()
    cmap = FONT.getBestCmap()
    cap = FONT["OS/2"].sCapHeight
    pen = SVGPathPen(glyphs)
    cursor = 0
    parts = []
    for letter in value.upper():
        name = cmap[ord(letter)]
        glyphs[name].draw(pen)
        d = pen.getCommands()
        if d:
            parts.append(f'<path d="{d}" transform="translate({cursor} 0)"/>')
        cursor += FONT["hmtx"].metrics[name][0] + 25
        pen = SVGPathPen(glyphs)
    content = group("".join(parts), f"translate({x} {baseline}) scale({width/cursor:.7f} {-height/cap:.7f})", fill=color)
    return group(content, data_label=value, **({"mask": "url(#worn-type)"} if worn else {}))


def points_path(points, closed=False):
    return " ".join(f'{"M" if i == 0 else "L"}{x:.2f} {y:.2f}' for i, (x, y) in enumerate(points)) + (" Z" if closed else "")


def ornament(x, y, width, color=INK):
    middle = x+width/2
    return line(x, y, middle-13, y, color, opacity=".7") + line(middle+13, y, x+width, y, color, opacity=".7") + path(f'M{middle-6} {y} l6 -4 l6 4 l-6 4 Z', color, stroke_width=.8)


def texture_defs(w, h):
    rng = random.Random(631)
    grain = []
    for _ in range(100):
        x, y = rng.randrange(150), rng.randrange(150)
        grain.append(circle(x, y, rng.choice([.35, .55, .8]), INK, opacity=rng.uniform(.12, .28)))
    for _ in range(40):
        x, y = rng.randrange(150), rng.randrange(150)
        grain.append(line(x, y, x+rng.randrange(2, 10), y+.3, INK, opacity=".11", stroke_width=".4"))
    wear = [rect(0, 0, w, h, "white")]
    for _ in range(int(w*h/1350)):
        x, y = rng.randrange(w), rng.randrange(h)
        wear.append(rect(x, y, rng.choice([.7, 1, 2.5, 5]), rng.choice([.7, 1, 2]), "black", opacity=rng.uniform(.45, 1)))
    for _ in range(12):
        x, y = rng.randrange(w), rng.randrange(h)
        wear.append(path(f'M{x} {y} l{rng.randrange(15,80)} -1', "black", stroke_width=".65"))
    return '<pattern id="grain" width="150" height="150" patternUnits="userSpaceOnUse">' + "".join(grain) + '</pattern><mask id="worn-type" maskUnits="userSpaceOnUse" x="0" y="0" width="' + str(w) + '" height="' + str(h) + '">' + "".join(wear) + '</mask>'


def paper_edge(w, h):
    rng = random.Random(w+h)
    top = [(x, rng.uniform(2, 9)) for x in range(0, w+1, 25)]
    bottom = [(x, h-rng.uniform(2, 9)) for x in range(w, -1, -25)]
    return points_path(top+bottom, True)


def svg(w, h, title, description, content, paper=False, background=BLACK, extra_defs=""):
    edge = paper_edge(w, h) if paper else f'M0 0 H{w} V{h} H0 Z'
    defs = texture_defs(w, h) + f'<clipPath id="page"><path d="{edge}"/></clipPath>' + extra_defs
    background_art = rect(0, 0, w, h, PAPER if paper else background)
    if paper:
        for x, y, rx, ry in [(0, 100, 110, 270), (w, h-80, 110, 230), (w*.6, h, 290, 23)]:
            background_art += f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{BRASS}" opacity=".07"/>'
        background_art += rect(0, 0, w, h, "url(#grain)")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">
<title id="title">{escape(title)}</title><desc id="desc">{escape(description)}</desc>
<defs><style>{STYLE}</style>{defs}</defs>
<g clip-path="url(#page)">{background_art}{content}</g>
</svg>
'''


def pine(x, y, height, color):
    rng = random.Random(int(x*17+height))
    d = f'M{x} {y-height} '
    for side in [1, -1]:
        if side == -1:
            d += f'L{x-1} {y-2} '
        indices = range(1, 13) if side == 1 else range(12, 0, -1)
        for i in indices:
            yy = y-height+i*height/14
            width = height*.22*i/12*rng.uniform(.7, 1.1)
            d += f'L{x+side*width:.2f} {yy+height*.07:.2f} L{x+side*width*.32:.2f} {yy:.2f} '
    d += f'L{x} {y-height} Z'
    return f'<path d="{d}" fill="{color}"/>' + line(x, y-height*.25, x, y, color, stroke_width="2")


def horse():
    body = f'<path d="M18 43 Q7 39 4 55 Q-3 65 1 83 L7 75 Q11 54 22 53 L28 62 Q59 78 102 63 L119 44 Q129 35 134 21 L145 24 L158 18 L151 8 L139 3 L137 -9 L131 1 L123 -6 L124 9 Q106 17 102 35 L91 40 Q54 28 30 39 Z" fill="{BLACK}"/>'
    legs = group(f'<path d="M29 58 L23 79 L15 99 L27 99 L33 82 L43 64 Z" fill="{BLACK}"/>', cls="leg-a")
    legs += group(f'<path d="M49 64 L49 81 L57 101 L69 101 L59 77 L63 64 Z" fill="{BLACK}"/>', cls="leg-b")
    legs += group(f'<path d="M92 61 L91 83 L85 101 L97 101 L102 81 L104 56 Z" fill="{BLACK}"/>', cls="leg-a")
    legs += group(f'<path d="M113 47 L121 77 L116 97 L129 97 L130 74 L124 40 Z" fill="{BLACK}"/>', cls="leg-b")
    rider = f'<path d="M61 32 L57 12 L61 -9 L76 -12 L83 4 L96 13 L121 16 L121 21 L92 20 L78 11 L79 30 L88 50 L83 74 L75 75 L75 52 L67 41 L55 43 L49 34 Z" fill="{BLACK}"/>'
    rider += circle(68, -22, 9, BLACK)
    rider += f'<path d="M47 -28 Q64 -34 86 -28 L86 -25 L48 -24 Z M60 -30 L61 -43 L73 -44 L79 -30 Z" fill="{BLACK}"/>'
    reins = path('M96 17 Q112 30 138 19', BLACK, stroke_width="1.7")
    return group(legs+body+rider+reins, cls="ride")


def landscape(w, h):
    # The ridge coordinates are authored at 1000 units; only the scenery stretches.
    baseline = h-58
    p = []
    mountains = [([(0, -105), (65, -160), (131, -137), (195, -184), (253, -122), (300, -149), (380, -107), (452, -164), (513, -137), (582, -192), (665, -132), (737, -157), (812, -108), (906, -173), (1000, -125)], '#76211a'),
                 ([(0, -58), (80, -113), (138, -81), (239, -126), (302, -82), (403, -118), (480, -74), (596, -130), (671, -81), (795, -112), (878, -77), (1000, -104)], '#481e18'),
                 ([(0, -31), (106, -55), (230, -39), (347, -72), (438, -52), (553, -61), (650, -42), (770, -56), (894, -31), (1000, -48)], BLACK)]
    for points, color in mountains:
        pts = [(x, baseline+y) for x, y in points] + [(1000, h), (0, h)]
        p.append(group(f'<path d="{points_path(pts,True)}" fill="{color}"/>', f'scale({w/1000} 1)'))
    for i, (x, height) in enumerate([(14, 99), (46, 120), (83, 70), (124, 82), (216, 61), (449, 64), (478, 102), (522, 72), (921, 91), (954, 148), (990, 109)]):
        p.append(pine(x*w/1000, baseline-42, height, BLACK))
    p.append(group(group(horse(), cls="travel"), f'translate({w*.7} {baseline-115}) scale(.65)'))
    rng = random.Random(72)
    for i in range(23):
        p.append(group(group(circle(0, 0, rng.choice([.7, 1, 1.5]), CREAM),cls="dust",style=f'animation-delay:-{i*.71}s;animation-duration:{12+i%7}s'),f'translate({rng.uniform(0,w):.1f} {rng.uniform(baseline-90,baseline-10):.1f})'))
    return "".join(p)


def hero(mobile=False):
    w, h = (600, 790) if mobile else (1000, 590)
    artwork=base64.b64encode(HERO_ART.read_bytes()).decode('ascii')
    image_y,image_height=(140,h-140) if mobile else (0,h)
    scene=f'<image x="0" y="{image_y}" width="{w}" height="{image_height}" preserveAspectRatio="xMaxYMid slice" href="data:image/webp;base64,{artwork}"/>'
    p=[group(scene,cls="scene-drift"),rect(0,0,w,h,'url(#scene-shade)')]
    # Slow atmospheric layers preserve the natural detail of the scene.
    for i in range(3):
        y=h-190+i*27
        p.append(group(path(f'M-60 {y} Q{w*.35} {y-24} {w*.7} {y-9} T{w+90} {y-20}',CREAM,stroke_width=2+i,opacity=".13"),cls="smoke",style=f'animation-delay:-{i*5}s'))
    rng=random.Random(72)
    for i in range(14):
        p.append(group(group(circle(0,0,rng.choice([.6,.8,1.1]),CREAM),cls="dust",style=f'animation-delay:-{i*.91}s;animation-duration:{14+i%7}s'),f'translate({rng.uniform(0,w):.1f} {rng.uniform(h-210,h-75):.1f})'))
    if mobile:
        p += [text(36, 44, "SOFTWARE / SYSTEMS / APPLIED ML", 13, CREAM, "typewriter", letter_spacing="1.3"), ornament(36, 65, 528, CREAM)]
        p.append(group(headline("MADHUR", 32, 165, 325, 72, CREAM)+headline("SIKARWAR", 30, 283, 542, 105, CREAM), cls="settle"))
        caption=text(36, 315, "An engineer's journal. Stories from the trail.", 18, CREAM, "italic")
    else:
        p += [text(48, 46, "SOFTWARE / SYSTEMS / APPLIED MACHINE LEARNING", 13, CREAM, "typewriter", letter_spacing="1.9"), ornament(48, 67, 904, CREAM)]
        p.append(group(headline("MADHUR", 43, 185, 390, 89, CREAM)+headline("SIKARWAR", 40, 327, 610, 124, CREAM), cls="settle"))
        caption=text(49, 369, "An engineer's journal. Stories from the trail.", 22, CREAM, "italic")
    p.append(caption)
    p += [rect(0,h-56,w,56,BLACK), line(32,h-55,w-32,h-55,CREAM,opacity=".25"), text(36 if mobile else 48,h-24,"RV COLLEGE OF ENGINEERING",12,CREAM,"typewriter",letter_spacing="1.1")]
    if not mobile:
        p.append(text(w-48,h-24,"INFORMATION SCIENCE",12,CREAM,"typewriter",letter_spacing="1.1",text_anchor="end"))
    if mobile:
        shade='<linearGradient id="scene-shade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#34120f"/><stop offset=".19" stop-color="#34120f"/><stop offset=".38" stop-color="#28120e" stop-opacity=".35"/><stop offset=".58" stop-color="#171410" stop-opacity=".04"/></linearGradient>'
    else:
        shade='<linearGradient id="scene-shade" x1="0" y1="0" x2="1" y2=".3"><stop offset="0" stop-color="#34120f" stop-opacity=".98"/><stop offset=".42" stop-color="#28120e" stop-opacity=".38"/><stop offset=".75" stop-color="#171410" stop-opacity=".04"/></linearGradient>'
    return svg(w,h,"Madhur Sikarwar — an engineer's journal","Madhur Sikarwar, Information Science at RV College of Engineering. A realistic frontier horse and rider overlook a pine valley, river and mountains at sunset, with subtle animated atmosphere. Software, systems and applied ML.","".join(p),background='#34120f',extra_defs=shade)


def seal(value, radius=45):
    return circle(0,0,radius,stroke=RED,stroke_width="1.5") + circle(0,0,radius-5,stroke=RED,stroke_width=".8",stroke_dasharray="2 3") + text(0,-7,value,12,RED,"typewriter",text_anchor="middle",letter_spacing="1") + text(0,12,"FIELD NOTES",9,RED,"typewriter",text_anchor="middle")


def hatch_box(x,y,w,h,spacing=7,color=INK):
    return "".join(line(x+i,y,x+i+min(h,w-i),y+min(h,w-i),color,opacity=".2",stroke_width=".6") for i in range(0,int(w),spacing))


def vault():
    p = []
    p.append(path('M-142 -125 H113 L142 -102 V123 H-118 L-142 103 Z',INK,stroke_width="1.5"))
    p += [rect(-133,-116,256,229,stroke=INK,stroke_width="1.4"),rect(-119,-102,227,202,stroke=INK,stroke_width=".8"),hatch_box(-132,-115,255,226,10)]
    p.append(rect(-111,-94,210,185,PAPER,stroke=INK,stroke_width="1.1"))
    for x in [-129,118]:
        for y in [-111,-11,108]:
            p += [circle(x,y,3,PAPER,stroke=INK,stroke_width=".9"),line(x-1.5,y-1.5,x+1.5,y+1.5,INK,stroke_width=".6")]
    p += [rect(-147,-83,21,39,PAPER,stroke=INK),rect(-147,41,21,39,PAPER,stroke=INK)]
    p += [circle(-8,-4,70,PAPER,stroke=INK,stroke_width="1.5"),circle(-8,-4,64,stroke=INK,stroke_width=".6"),circle(-8,-4,53,stroke=INK,stroke_width=".8")]
    for i in range(48):
        a=i/48*math.tau
        p.append(line(-8+math.cos(a)*57,-4+math.sin(a)*57,-8+math.cos(a)*(63 if i%4 else 67),-4+math.sin(a)*(63 if i%4 else 67),INK,stroke_width=".7"))
    wheel=[]
    for i in range(5):
        a=i/5*math.tau
        wheel += [line(math.cos(a)*10,math.sin(a)*10,math.cos(a)*39,math.sin(a)*39,INK,stroke_width="3"),circle(math.cos(a)*39,math.sin(a)*39,5,PAPER,stroke=INK,stroke_width="1.4")]
    wheel += [circle(0,0,13,PAPER,stroke=INK,stroke_width="1.5"),circle(0,0,5,RED)]
    p.append(group(group("".join(wheel),cls="turn",style="animation-duration:28s"),'translate(-8 -4)'))
    # A small audit slip comes out from under the vault, marked as a drawing.
    slip = rect(-15,-5,131,77,PAPER,stroke=INK,stroke_width=".8")+text(-5,12,"AUDIT LOG",10,INK,"typewriter")
    for i,label in enumerate(["READ / ALLOW","REVOKE / DENY"]):
        slip += text(-5,31+i*15,label,8,INK,"typewriter")
    slip += path('M-5 66 L7 60 L16 65 L24 59 L37 64 L47 60 L58 63 L74 58',RED,stroke_width="1.3",**{"class":"trace"})
    p.append(group(slip,'translate(60 82) rotate(-7)'))
    p.append(path('M-180 95 L-180 -140 L-65 -140 M-180 55 L-148 55',RED,stroke_width="1.1",**{"class":"signal"}))
    p += [text(-182,-154,"key exchange",13,FADED,"italic"),text(-155,149,"a decision leaves a trace.",13,FADED,"italic")]
    return "".join(p)


def tanpura():
    p=[]
    # Four-string tanpura, engraved against hand-drawn sound traces.
    for i in range(6):
        pts=[]
        for j in range(95):
            x=-210+j*4.25
            y=-42+i*21+math.sin(j*.35+i*.7)*math.sin(j/94*math.pi)**2*(8+i*2)
            pts.append((x,y))
        p.append(path(points_path(pts),RED if i==3 else FADED,stroke_width=1 if i==3 else .6,opacity=".7",**{"class":"wave","style":f'animation-delay:-{i*.7}s;animation-duration:{3+i*.35}s'}))
    instrument = f'<path d="M-25 29 Q-66 30 -67 77 Q-68 126 -16 132 Q36 131 40 89 Q44 43 5 30 L3 -133 L-23 -133 Z" fill="{PAPER}" stroke="{INK}" stroke-width="1.8"/>'
    instrument += path('M-22 37 Q-58 43 -58 78 Q-58 116 -18 123 Q23 123 31 88 Q36 49 1 36 M-18 -131 V113 M-12 -131 V115 M-6 -131 V114 M0 -131 V110',INK,stroke_width=".7")
    for i in range(13):
        instrument += path(f'M{-60+i*6} 78 Q{-53+i*5} 116 -16 125',INK,stroke_width=".5",opacity=".5")
    instrument += rect(-27,-145,34,15,PAPER,stroke=INK,stroke_width="1.2")
    for i in range(4):
        y=-117+i*22
        instrument += line(-24,y,-38,y,INK,stroke_width="2")+circle(-40,y,4,INK)
    instrument += rect(-33,76,47,5,PAPER,stroke=INK,stroke_width=".9")
    for x in [-18,-12,-6,0]:
        instrument += group(line(x,-125,x,100,INK,stroke_width=".55"),cls="string",style=f'animation-delay:-{abs(x)*.1}s')
    p.append(group(instrument,'translate(18 0) rotate(18)'))
    for i,label in enumerate(["Sa","Re","Ga","Ma","Pa","Dha","Ni"]):
        p.append(text(-198+i*59,165,label,14,RED,"italic beat",style=f'fill:{RED};animation-delay:-{i*.62}s'))
    p += [text(-204,-137,"pitch & time, independently.",13,FADED,"italic"),text(93,132,"six stems",13,FADED,"italic")]
    return "".join(p)


def broadsheet():
    p=[]
    p += [rect(-190,-133,370,273,PAPER,stroke=INK,stroke_width="1.1"),line(-180,-88,170,-88,INK,stroke_width="2"),line(-180,-83,170,-83,INK,stroke_width=".6")]
    p.append(text(-5,-105,"THE MARKET LEDGER",22,INK,text_anchor="middle",font_weight="bold",letter_spacing="1.3"))
    p.append(text(-178,-64,"INDIAN FINANCIAL NEWS",10,FADED,"typewriter",letter_spacing=".8"))
    p += [text(-178,-37,"Headlines carry sentiment.",18,INK,"italic"),text(-178,-15,"Read the language behind the news.",12,INK)]
    p.append(path('M-179 -28 Q-50 -23 86 -27',RED,stroke_width="2",**{"class":"underline"}))
    rng=random.Random(31)
    for col in [-178,-62,54]:
        for i in range(5):
            p.append(line(col,5+i*7,col+rng.randrange(72,103),5+i*7,INK,opacity=".55",stroke_width=".6"))
    p += [line(-178,48,168,48,INK,stroke_width=".8"),line(-178,115,168,115,INK,stroke_width=".6")]
    d='M-177 103 L-160 95 L-144 108 L-126 87 L-111 93 L-94 72 L-77 79 L-61 66 L-43 80 L-27 61 L-10 69 L8 58 L25 77 L43 62 L60 67 L77 54 L94 63 L112 59 L131 68 L149 53 L166 58'
    p += [path(d,FADED,stroke_width=".65"),path(d,RED,stroke_width="1.4",**{"class":"trace"})]
    p.append(text(-178,130,"ILLUSTRATION / NOT LIVE MARKET DATA",8,FADED,"typewriter",letter_spacing=".6"))
    stamp=rect(-59,-17,118,35,stroke=RED,stroke_width="1.4")+text(0,5,"SENTIMENT",13,RED,"typewriter",text_anchor="middle",letter_spacing="1")
    p.append(group(group(stamp,cls="stamp"),'translate(135 -34) rotate(-12)'))
    p.append(text(-172,163,"positive / neutral / negative",13,FADED,"italic"))
    return group("".join(p),'rotate(-3)')


def star_chart():
    p=[]
    for r in [73,115,158]:
        p.append(circle(0,0,r,stroke=CREAM,stroke_width=".5",opacity=".25",stroke_dasharray="2 5"))
    for i in range(24):
        a=i/24*math.tau
        p.append(line(math.cos(a)*154,math.sin(a)*154,math.cos(a)*164,math.sin(a)*164,CREAM,stroke_width=".6",opacity=".5"))
    p.append(circle(0,0,65,BLACK,stroke=CREAM,stroke_width="1.2"))
    globe=[]
    for r in [16,35,52]:
        globe.append(f'<ellipse rx="{r}" ry="65" fill="none" stroke="{CREAM}" stroke-width=".7" opacity=".5"/>')
        globe.append(f'<ellipse rx="65" ry="{r}" fill="none" stroke="{CREAM}" stroke-width=".6" opacity=".4"/>')
    globe.append(line(0,-65,0,65,CREAM,stroke_width=".6",opacity=".5"))
    p.append(group("".join(globe),'rotate(-20)'))
    for angle,r,squash,duration in [(-28,178,.33,24),(57,145,.4,32),(104,137,.43,41)]:
        orbit=f'<ellipse rx="{r}" ry="{r*squash}" fill="none" stroke="{CREAM}" stroke-width=".8" opacity=".65"/>'
        orbit+=group(group(circle(r,0,4,RUST)+circle(r,0,8,stroke=RUST,stroke_width=".8"),cls="turn",style=f'animation-duration:{duration}s'),f'scale(1 {squash})')
        p.append(group(orbit,f'rotate({angle})'))
    rng=random.Random(43)
    stars=[]
    for i in range(38):
        x,y=rng.uniform(-195,195),rng.uniform(-160,160)
        if x*x+y*y>75*75:
            stars.append((x,y))
            p.append(circle(x,y,rng.choice([.7,1,1.4]),CREAM,**{"class":"star","style":f'animation-delay:-{i*.6}s'}))
    p += [path('M-172 -115 L-130 -94 L-111 -132 L-65 -141',CREAM,opacity=".3",stroke_width=".6"),text(-190,-174,"a chart of moving objects.",13,CREAM,"italic"),text(77,177,"SGP4 / TLE",10,CREAM,"typewriter")]
    return "".join(p)


def marquetry():
    """Yosegi is Japanese wood marquetry: small pieces of different woods fitted into one pattern.
    Three faces of a hexagon (the project's icon), each cut into a 3 x 3 grid of fitted tiles."""
    p=[]
    R=92
    v=[(R*math.cos(math.radians(-90+60*k)),R*math.sin(math.radians(-90+60*k))) for k in range(6)]
    faces=[((0,0),v[5],v[1]),((0,0),v[1],v[3]),((0,0),v[3],v[5])]
    n=3
    for (ox,oy),(ux,uy),(vx,vy) in faces:
        def at(i,j):
            return (ox+ux*i/n+vx*j/n, oy+uy*i/n+vy*j/n)
        for i in range(n):
            for j in range(n):
                corners=[at(i,j),at(i+1,j),at(i+1,j+1),at(i,j+1)]
                d="M"+" L".join(f"{x:.1f} {y:.1f}" for x,y in corners)+" Z"
                tone=(i+j)%3
                fill,op=((PAPER,"1"),(INK,".2"),(INK,".06"))[tone]
                p.append(f'<path d="{d}" fill="{fill}" fill-opacity="{op}" stroke="{INK}" stroke-width=".8"/>')
                for f in (.33,.66):
                    a,b=at(i,j+f),at(i+1,j+f)
                    p.append(line(a[0],a[1],b[0],b[1],INK,stroke_width=".4",opacity=".35"))
    p.append(path("M"+" L".join(f"{x:.1f} {y:.1f}" for x,y in v)+" Z",INK,stroke_width="1.8"))
    # Mixer faders either side of the hexagon.
    for x,knobs in [(-178,(-20,22,-48)),(178,(10,-32,36))]:
        for k,ky in enumerate(knobs):
            fx=x+(-1 if x<0 else 1)*k*20
            p += [line(fx,-70,fx,70,INK,stroke_width=".8",opacity=".7"),rect(fx-8,ky-4,16,8,PAPER,stroke=INK,stroke_width="1")]
    # The mix, drawn as a waveform that rises and falls.
    pts=[]
    for j in range(96):
        env=abs(math.sin(j/95*math.pi*3))**.7
        pts.append((-210+j*4.4,138+math.sin(j*.55)*22*env))
    p += [path(points_path(pts),FADED,stroke_width=".65"),path(points_path(pts),RED,stroke_width="1.4",**{"class":"trace"})]
    p += [text(-204,-137,"wood, cut and fitted.",13,FADED,"italic"),text(88,176,"a mix, bit for bit.",13,FADED,"italic")]
    return "".join(p)


def journal_card(kind, mobile=False):
    dark=kind=="orbitwatch"
    reverse=kind in ("swarlaya","yosegi")
    w,h=(600,690) if mobile else (1000,430)
    record=RECORDS[kind]
    title,eyebrow,subtitle,detail={
        "latticelock":("LATTICELOCK","STORY MISSION / POST-QUANTUM SECURITY","Revoke access. Verify the decision.","ML-KEM-768 / ML-DSA-65"),
        "swarlaya":("SWARLAYA","STORY MISSION / INDIAN CLASSICAL MUSIC","Pitch. Tempo. Taal. Riyaz.","WEB AUDIO / C++ / DEMUCS"),
        "finbert":("FINBERT","STORY MISSION / FINANCIAL NLP","Indian headlines, in market context.","PYTORCH / TRANSFORMERS / FASTAPI"),
        "orbitwatch":("ORBITWATCH","STORY MISSION / GDG SPACETECH","Satellites. Debris. Close approaches.","SGP4 / CESIUMJS / SHARDED DATA"),
        "yosegi":("YOSEGI","STORY MISSION / AUDIO WORKSTATION","Record. Edit. Mix. Master.","C++20 / JUCE / WINDOWS + LINUX")
    }[kind]
    color=CREAM if dark else INK
    muted=PAPER if dark else FADED
    p=[]
    if dark:
        p += [rect(0,0,w,h,'url(#grain)',opacity=".4"),rect(12,12,w-24,h-24,stroke=BRASS,stroke_width=".7",opacity=".5")]
    x=42 if mobile or not reverse else 542
    if mobile:
        p += [text(36,48,eyebrow,12,RUST if dark else RED,"typewriter",letter_spacing="1.3"),headline(title,33,138,530,66,color),ornament(36,160,528,color),text(36,197,subtitle,19,color,"italic"),text(36,226,record,12,RUST if dark else RED,letter_spacing=".6")]
        vx,vy,scale=300,430,1.04
        p.append(text(36,h-36,detail,12,muted,"typewriter",letter_spacing=".7"))
    else:
        p += [text(x,53,eyebrow,12,RUST if dark else RED,"typewriter",letter_spacing="1.5"),headline(title,x-3,151,412,76,color),ornament(x,179,408,color),text(x,217,subtitle,20,color,"italic")]
        p.append(text(x,h-39,detail,11,muted,"typewriter",letter_spacing=".7"))
        vx,vy,scale=(260,224,.91) if reverse else (754,218,.94)
        p.append(text(x,253,record,13,RUST if dark else RED,letter_spacing=".6"))
    visual={"latticelock":vault,"swarlaya":tanpura,"finbert":broadsheet,"orbitwatch":star_chart,"yosegi":marquetry}[kind]()
    p.append(group(visual,f'translate({vx} {vy}) scale({scale})'))
    if not mobile and kind=="latticelock":
        p.append(group(group(seal("AUDITABLE"),cls="stamp"),'translate(388 315) rotate(-13)'))
    if not mobile and kind=="swarlaya":
        p.append(group(path('M0 8 Q28 0 43 -10 Q50 -18 39 -18 Q20 -12 18 8 M4 9 H65',RED,stroke_width="1.2",**{"class":"underline"}),'translate(825 303)'))
    return svg(w,h,title.title(),subtitle+" An original animated field-journal illustration; full project details and repository links are in the README.","".join(p),paper=not dark)


# Measured results quoted from each repository's own README; the README text gives the caveats.
RECORDS={
    "latticelock":"FIELD RECORD: 985 TESTS / 251 OF 251 ATTACK CHECKS",
    "swarlaya":"FIELD RECORD: EXPORTS RENDER ~70X REAL TIME",
    "finbert":"FIELD RECORD: 70% TO 97.5% ON 40 INDIAN HEADLINES",
    "orbitwatch":"FIELD RECORD: 34,907 OBJECTS IN EARTH ORBIT",
    "yosegi":"FIELD RECORD: EXPORT MATCHES PLAYBACK, BIT FOR BIT",
}


def stranger(mobile=False):
    w,h=(600,108) if mobile else (1000,112)
    p=[headline("STRANGER MISSIONS",30,61,420 if mobile else 520,40,CREAM),text(32,88,"TWO SIDE JOBS / OPEN THE BOARD BELOW",11,PAPER,letter_spacing="1.2")]
    if not mobile:
        p += [line(663,52,966,52,RUST,stroke_width="2"),text(966,87,"NETWORKS / GAMES",10,PAPER,text_anchor="end",letter_spacing=".6")]
    return svg(w,h,"Stranger missions","Other work: a disaster mesh network and a survival-horror game. The full list is in the expandable table below.","".join(p))


def load_ledger():
    return json.loads(LEDGER.read_text(encoding="utf-8"))


def honor(x,y,filled=7,total=8):
    p=[]
    for i in range(total):
        cx=x+i*17
        if i<filled:
            p.append(f'<path d="M{cx} {y-6} l6 6 l-6 6 l-6 -6 Z" fill="{RUST}" class="beat" style="animation-delay:-{i*.4}s"/>')
        else:
            p.append(path(f'M{cx} {y-6} l6 6 l-6 6 l-6 -6 Z',PAPER,stroke_width="1",opacity=".45"))
    return "".join(p)


def camp(mobile=False):
    ledger=load_ledger()
    w,h=(600,480) if mobile else (1000,262)
    p=[rect(12,12,w-24,h-24,stroke=BRASS,stroke_width=".7",opacity=".5"),
       text(36,48,"CURRENT CHAPTER / CAMP LEDGER",11,RUST,letter_spacing="1.3"),
       headline("ON THE TRAIL",33,104,300 if mobile else 330,44,CREAM),
       ornament(36,124,w-72 if mobile else 420,PAPER)]
    seen=ledger["last_seen"]
    notes=[("CAMP","RV College of Engineering"),("RIDING WITH","C++ / Python / TypeScript"),
           ("LAST SEEN",f'{seen["repo"]} / {seen["when"]}'),("BOUNTY","None. Honor:")]
    for i,(label,value) in enumerate(notes):
        y=158+i*25
        p += [text(36,y,label,10,PAPER,letter_spacing="1.2"),text(150,y,value,15,RUST if label=="LAST SEEN" else CREAM)]
    p.append(honor(150+text_width("None. Honor:",15)+16,158+3*25-5))
    stats=[("REPOSITORIES",ledger["public_repos"]),("FOLLOWERS",ledger["followers"]),("RIDING SINCE",ledger["since"])]
    sx,sy=(36,294) if mobile else (522,40)
    if not mobile:
        p.append(line(492,40,492,h-40,PAPER,opacity=".3"))
    for i,(label,value) in enumerate(stats):
        x=sx+i*(176 if mobile else 152)
        p += [text(x,sy+8,label,10,PAPER,letter_spacing="1.2"),headline(str(value),x-2,sy+58,26*len(str(value)),42,CREAM,False)]
    p += [text(sx,sy+100,"MOST RIDDEN",10,PAPER,letter_spacing="1.2"),text(sx+108,sy+100," / ".join(ledger["languages"]),15,CREAM),
          text(sx,sy+126,"NEWEST CAMP",10,PAPER,letter_spacing="1.2"),text(sx+108,sy+126,ledger["newest"],15,CREAM),
          text(sx,sy+156,"LEDGER UPDATED "+ledger["updated"].upper(),9,PAPER,letter_spacing="1",opacity=".6")]
    desc=(f"Current chapter. Camp: RV College of Engineering. Riding with C++, Python and TypeScript. "
          f"Last seen riding {seen['repo']}, {seen['when'].lower()}. Newest camp: {ledger['newest']}. Ledger: "
          f"{ledger['public_repos']} public repositories, {ledger['followers']} followers, on GitHub since {ledger['since']}; "
          f"most-used languages {', '.join(ledger['languages'])}. Updated {ledger['updated']}.")
    return svg(w,h,"On the trail — camp ledger",desc,"".join(p))


def footer(mobile=False):
    w,h=(600,250) if mobile else (1000,220)
    # A rust horizon glow, so the rider and pines read as silhouettes against the dusk.
    glow='<linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a92520" stop-opacity="0"/><stop offset="1" stop-color="#a92520" stop-opacity=".55"/></linearGradient>'
    p=[rect(0,h-120,w,80,'url(#dusk)'),rect(0,h-40,w,40,BLACK),line(-10,h-40,w+10,h-40,PAPER,opacity=".35")]
    for x,height in [(w*.05,70),(w*.09,96),(w*.9,84),(w*.95,118)]:
        p.append(pine(x,h-40,height,BLACK))
    scale=.38 if mobile else .45
    p.append(group(group(horse(),cls="travel",style="animation-duration:55s"),f'translate({w*.06 if mobile else w*.1} {h-40-101*scale}) scale({scale})'))
    cx=w/2
    hw=230 if mobile else 250
    p += [text(cx,50,"THE STORY SO FAR",11,RUST,text_anchor="middle",letter_spacing="1.6"),
          headline("END OF CHAPTER",cx-hw,108,hw*2,46,CREAM),
          ornament(cx-170,128,340,PAPER),
          text(cx,158,"The post office is always open.",17,PAPER,text_anchor="middle")]
    return svg(w,h,"End of chapter","End of the profile. A rider crosses the valley at dusk. The post office is always open; contact links follow.","".join(p),extra_defs=glow)


def social(kind):
    """1280x640 repository social-preview image: the desktop journal card on a dark page."""
    card=base64.b64encode(journal_card(kind).encode("utf-8")).decode("ascii")
    w,h=1280,640
    p=[f'<image x="60" y="44" width="1160" height="499" href="data:image/svg+xml;base64,{card}"/>',
       text(64,600,"MADHUR SIKARWAR / STORY MISSION",15,PAPER,letter_spacing="1.6"),
       text(w-64,600,"GITHUB.COM/"+USER.upper(),15,PAPER,text_anchor="end",letter_spacing="1.6")]
    return svg(w,h,kind.title()+" social preview","Repository preview card.","".join(p))


def divider(mobile=False):
    w,h=(600,108) if mobile else (1000,112)
    p=[headline("THE JOURNAL",30,61,400,40,CREAM),text(32,88,"FIVE STORY MISSIONS / SELECTED WORK",11,PAPER,"typewriter",letter_spacing="1.2")]
    if not mobile:
        p += [line(663,52,966,52,RUST,stroke_width="2"),text(966,87,"SECURITY / SOUND / SIGNALS / SPACE",10,PAPER,"typewriter",text_anchor="end",letter_spacing=".6")]
    return svg(w,h,"The journal — story missions","Selected work: LatticeLock, Swarlaya, FinBERT, OrbitWatch and Yosegi.","".join(p))


def workbench(mobile=False):
    w,h=(600,365) if mobile else (1000,207)
    p=[headline("THE SATCHEL",30,58,280,35,CREAM),text(w-32,57,"TOOLS & TECHNOLOGIES",10,PAPER,"typewriter",text_anchor="end",letter_spacing="1"),line(32,79,w-32,79,RUST,stroke_width="1.5")]
    entries=[("SYSTEMS","C / C++ / Python"),("DATA & ML","SQL / PyTorch / Transformers"),("INTERFACES","TypeScript / React / Web Audio")]
    for i,(label,value) in enumerate(entries):
        x,y=(32,118+i*77) if mobile else (32+i*325,120)
        p += [text(x,y,label,11,PAPER,"typewriter",letter_spacing="1.2"),text(x,y+29,value,18 if mobile else 16,CREAM)]
        if not mobile and i<2:
            p.append(line(x+299,105,x+299,164,PAPER,opacity=".3"))
    p.append(ornament(32,h-20,w-64,PAPER))
    return svg(w,h,"The satchel — tools and technologies","Systems: C, C++, Python. Data and ML: SQL, PyTorch, Transformers. Interfaces: TypeScript, React, Web Audio.","".join(p))


def button(label):
    w,h=150,44
    p=[rect(3,3,w-6,h-6,stroke=PAPER,stroke_width=".8"),headline(label,24,29,102,18,CREAM,False)]
    return svg(w,h,label,label+" contact link.","".join(p),background=RED)


PROFILE = "https://github.com/MadhurSikarwar"


def mail_link():
    """The Post Office link is kept from the current README rather than stored in this script."""
    import re
    found = re.search(r'href="(mailto:[^"]+)"', (ROOT/"README.md").read_text(encoding="utf-8"))
    if not found:
        raise SystemExit("README.md has no mailto link for the Post Office button; add one, then rebuild.")
    return found.group(1)

LINKEDIN = "https://www.linkedin.com/in/madhur-sikarwar-025b87342/"
PORTFOLIO = "https://portfolio-three-flame-55.vercel.app/"

INTRO = ("I'm an Information Science student at RV College of Engineering. I work across C++, Python and TypeScript, "
         "from embedded networks and audio processing to applied machine learning and security systems.")

# The README's project copy lives here, so the artwork and its alternative text come from one source.
MISSIONS = [
    dict(kind="latticelock", name="LatticeLock", repo=f"{PROFILE}/latticelock",
         card_alt="LatticeLock — post-quantum security. On a weathered journal page, an engraved vault wheel turns while an audit record draws itself.",
         job="A protected-file service built around the lost-device problem: revoke access, enforce the decision across nodes, and trace which rule decided each request. ML-KEM-768 proofs, ML-DSA-65 signatures, device revocation and tamper-evident audit logs, with a React console for inspecting the system.",
         record="985 tests and 251 of 251 self-attack checks passed on a clean Linux run. The rule-based detector labelled all 12,060 events in a held-out set correctly with no false alerts; that set is synthetic, from the project's own generator.",
         outfit="Python · Post-quantum cryptography · React · TypeScript", credits="",
         links=[("files", "OPEN MISSION FILES", f"{PROFILE}/latticelock")],
         screen_alt="LatticeLock application landing page with its access alarm panel and event printer, captured from the local frontend build."),
    dict(kind="swarlaya", name="Swarlaya", repo=f"{PROFILE}/Swarlaya-Music",
         card_alt="Swarlaya — an Indian classical music practice studio. An engraved tanpura sits over six animated sound traces and a sequence of sargam notes on aged manuscript paper.",
         job="An Indian classical music practice studio with real-time pitch shifting, independent tempo control, a swar tuner and six-stem separation. Custom AudioWorklet DSP runs in the browser; a C++ Drogon backend handles asynchronous processing with Demucs. Includes lehra, tanpura, notation and rhythm practice.",
         record="Practice exports render on the device at about 70× real time. In the Audio Lab, each cleaned tabla mix is checked for loudness, true peak and clipping, and a version that fails is withheld.",
         outfit="C++ · Web Audio · Python · Demucs · Next.js", credits="",
         links=[("files", "OPEN MISSION FILES", f"{PROFILE}/Swarlaya-Music")],
         screen_alt="Swarlaya application home showing its Indian classical practice tools, captured from the local frontend."),
    dict(kind="finbert", name="FinBERT / fIndia-AI", repo=f"{PROFILE}/fIndia-AI",
         card_alt="FinBERT / fIndia-AI — financial NLP for Indian markets. A weathered market broadsheet has animated red ink annotations and a traced chart. The chart is an illustration, not live market data.",
         job="Financial-news sentiment analysis for Indian markets, bringing FinBERT inference, news and stock-price context into one interface. The project includes model-training experiments, an evaluation harness, a FastAPI backend and per-user watchlists.",
         record="Switching the default model raised accuracy on a hand-written set of 40 Indian headlines from 70% to 97.5%. It is a small smoke test, not a benchmark, and the repository documents the failed fine-tune too.",
         outfit="PyTorch · Transformers · FastAPI · React · MongoDB", credits="Ridden with thinbearr. The upstream camp is thinbearr/fIndia-AI.",
         links=[("files", "OPEN MISSION FILES", f"{PROFILE}/fIndia-AI"), ("upstream", "UPSTREAM CAMP", "https://github.com/thinbearr/fIndia-AI")],
         screen_alt="fIndia-AI application landing page with its stock search and FinBERT introduction, captured from the local frontend build."),
    dict(kind="orbitwatch", name="OrbitWatch / GDG SpaceTech", repo=f"{PROFILE}/GDGSpaceTech",
         card_alt="OrbitWatch / GDG SpaceTech — satellite and space-debris tracking. An engraved astronomical chart on charcoal paper shows three moving satellites around Earth.",
         job="A satellite and space-debris tracking system with SGP4 orbit propagation, a CesiumJS globe and close-approach alerts. MySQL handles relational data and role-based access; sharded MongoDB stores orbital history.",
         record="34,907 catalogued objects are in Earth orbit today; CelesTrak's public element sets cover about 19,700 of them, and those are drawn on the globe. A catalogue search page reads in about 30 ms instead of 0.6 s.",
         outfit="Python · Flask · MySQL · MongoDB · CesiumJS", credits="Ridden with Mayur M Deekshith.",
         links=[("files", "OPEN MISSION FILES", f"{PROFILE}/GDGSpaceTech"), ("replay", "REPLAY THE MISSION", "https://www.youtube.com/watch?v=Be4tBh7HUjg")],
         screen_alt="OrbitWatch's interactive solar-system view showing the Sun, planetary orbits and time controls, captured from the local frontend."),
    dict(kind="yosegi", name="Yosegi", repo=f"{PROFILE}/yosegi",
         card_alt="Yosegi — a native audio workstation. A hexagon of fitted wood tiles, the project's icon, sits between mixer faders above a drawn waveform.",
         job="A native digital audio workstation for Windows and Linux, for recording, editing, mixing and mastering. One C++20 program built with JUCE, with no browser engine and no server. It has a multitrack timeline, spectrogram repair, song separation with neural networks, 22 effects, VST3 plugins, loudness metering and export to WAV, FLAC, MP3, AAC, Opus or video.",
         record="A mix with no effects leaves the samples as they are, and playing gives the same bits as exporting. It is version 0.1.0: computers have tested it a lot and people hardly at all, and the Windows installer is not signed yet.",
         outfit="C++20 · JUCE · FFmpeg · Demucs · VST3", credits="",
         links=[("files", "OPEN MISSION FILES", f"{PROFILE}/yosegi"), ("download", "DOWNLOAD IT", f"{PROFILE}/yosegi/releases/tag/v0.1.0")],
         screen_alt="Yosegi with a six-track song: the timeline above, effects on the right and the mixer below."),
]

STRANGERS = [
    ("resqmesh", "ResQMesh", "https://github.com/Bhavya-Chawat/ResQMesh", "A self-healing ESP32 disaster mesh with Bellman-Ford routing and priority SOS packets. C++, React, FastAPI.", None),
    ("kraken", "KRAKEN: Dead Signal", f"{PROFILE}/PromptArcade", "A browser survival-horror game where hacking makes noise, and noise draws the creature hunting you. TypeScript, Phaser 3.", ("play", "PLAY IT", "https://prompt-arcade-gilt.vercel.app")),
]


def wrap(value, size, width, spacing=0):
    lines, current = [], ""
    for word in value.split():
        trial = (current + " " + word).strip()
        if current and text_width(trial, size, spacing) > width:
            lines.append(current)
            current = word
        else:
            current = trial
    return lines + [current] if current else lines


def paragraph(x, y, value, size, width, color, leading):
    lines = wrap(value, size, width)
    return "".join(text(x, y+i*leading, line, size, color) for i, line in enumerate(lines)), len(lines)*leading


def letter(mobile=False):
    w = 600 if mobile else 1000
    size, width, leading = (19, 528, 28) if mobile else (17, 860, 26)
    body, height = paragraph(36 if mobile else 70, 98, INTRO, size, width, INK, leading)
    h = 98 + height + 34
    p = [text(36 if mobile else 70, 46, "FROM THE JOURNAL OF MADHUR SIKARWAR", 11, RED, letter_spacing="1.4"),
         ornament(36 if mobile else 70, 64, w-(72 if mobile else 140), INK), body]
    return svg(w, h, "From the journal", INTRO, "".join(p), paper=True)


def mission_notes(m, mobile=False):
    w = 600 if mobile else 1000
    rows = [("THE JOB", m["job"], CREAM), ("FIELD RECORD", m["record"], CREAM), ("OUTFIT", m["outfit"], PAPER)]
    if m["credits"]:
        rows.append(("RIDDEN WITH", m["credits"], PAPER))
    size, leading = (18, 27) if mobile else (16, 24)
    p = [text(36, 46, "MISSION NOTES / " + m["name"].upper(), 11, RUST, letter_spacing="1.3"), line(36, 62, w-36, 62, RUST, stroke_width="1.2")]
    y = 98
    for label, value, color in rows:
        if mobile:
            p.append(text(36, y, label, 11, PAPER, letter_spacing="1.2", opacity=".75"))
            body, height = paragraph(36, y+28, value, size, w-72, color, leading)
            p.append(body)
            y += 28+height+14
        else:
            p.append(text(36, y, label, 10, PAPER, letter_spacing="1.2", opacity=".75"))
            body, height = paragraph(180, y, value, size, w-216, color, leading)
            p.append(body)
            y += height+14
    h = y + 12
    p.insert(0, rect(12, 12, w-24, h-24, stroke=BRASS, stroke_width=".7", opacity=".5"))
    desc = f"Mission notes for {m['name']}. {m['job']} Field record: {m['record']} Outfit: {m['outfit']}. {m['credits']}".strip()
    return svg(w, h, m["name"]+" — mission notes", desc, "".join(p))


def stranger_entry(name, body, mobile=False):
    w = 600 if mobile else 1000
    if mobile:
        lines, leading = wrap(body, 18, w-72), 27
        h = 84 + len(lines)*leading + 10
        p = [text(36, 48, name.upper(), 24, INK, letter_spacing=".6")]
        p += [text(36, 84+i*leading, l, 18, INK) for i, l in enumerate(lines)]
    else:
        lines, leading = wrap(body, 15, 570), 22
        h = max(84, 44 + len(lines)*leading + 18)
        p = [text(36, 52, name.upper(), 22, INK, letter_spacing=".6")]
        p += [text(330, 42+i*leading, l, 15, INK) for i, l in enumerate(lines)]
        p.append(line(310, 24, 310, h-24, FADED, opacity=".4"))
    p.append(group(path(f'M0 0 l6 6 l-6 6 l-6 -6 Z', RED, stroke_width="1"), f'translate({w-36} {h/2-6})'))
    return svg(w, h, name, f"{name}: {body}", "".join(p), paper=True)


def link_button(label):
    h = 44
    w = round(text_width(label, 19, 1.2)) + 48
    p = [rect(3, 3, w-6, h-6, stroke=PAPER, stroke_width=".8"), text(w/2, 30, label, 19, CREAM, text_anchor="middle", letter_spacing="1.2")]
    return svg(w, h, label, label+" link.", "".join(p), background=RED), w


def themed_files():
    files = {}
    for mobile in [False, True]:
        suffix = "-mobile" if mobile else ""
        files[f"letter{suffix}.svg"] = letter(mobile)
        for m in MISSIONS:
            files[f"notes-{m['kind']}{suffix}.svg"] = mission_notes(m, mobile)
        for key, name, _, body, _ in STRANGERS:
            files[f"stranger-{key}{suffix}.svg"] = stranger_entry(name, body, mobile)
    labels = {"board": "OPEN THE BOARD"}
    for m in MISSIONS:
        for key, label, _ in m["links"]:
            labels[key] = label
    for _, _, _, _, extra in STRANGERS:
        if extra:
            labels[extra[0]] = extra[1]
    for key, label in labels.items():
        files[f"btn-{key}.svg"] = link_button(label)[0]
    return files


def readme():
    def pic(name, alt, width="100%"):
        return (f'<picture>\n  <source media="(max-width: 640px)" srcset="assets/profile/{name}-mobile.svg">\n'
                f'  <img src="assets/profile/{name}.svg" alt="{escape(alt, quote=True)}" width="{width}">\n</picture>')

    def btn(key, label, url):
        w = link_button(label)[1]
        return f'<a href="{url}"><img src="assets/profile/btn-{key}.svg" alt="{escape(label.capitalize(), quote=True)}" width="{round(w*32/44)}" height="32"></a>'

    contact = ('<p align="center">\n'
               f'  <a href="{PORTFOLIO}"><img src="assets/profile/contact-portfolio.svg" alt="Portfolio — my website" width="110" height="32"></a> &nbsp;\n'
               f'  <a href="{mail_link()}"><img src="assets/profile/contact-email.svg" alt="Post Office — email me" width="110" height="32"></a> &nbsp;\n'
               f'  <a href="{LINKEDIN}"><img src="assets/profile/contact-linkedin.svg" alt="LinkedIn" width="110" height="32"></a> &nbsp;\n'
               f'  <a href="{PROFILE}?tab=repositories"><img src="assets/profile/contact-github.svg" alt="Compendium — GitHub repositories" width="110" height="32"></a>\n'
               '</p>')
    ledger = load_ledger()
    out = ['<!-- Generated by scripts/build_profile.py. Edit the copy there, then rebuild. -->',
           '<p align="center">\n' + pic("hero", "Madhur Sikarwar. A realistic horse and rider overlook a pine valley, river and mountains at sunset, with subtle animated atmosphere. Software, systems and applied ML. Information Science at RV College of Engineering.").replace("\n", "\n  ") + '\n</p>',
           contact,
           pic("letter", INTRO),
           pic("camp", f"On the trail — camp ledger. Camp: RV College of Engineering. Riding with C++, Python and TypeScript. {ledger['public_repos']} public repositories, {ledger['followers']} followers, on GitHub since {ledger['since']}."),
           pic("trail", "The trail — the last year of GitHub activity drawn as hoofprints along a winding trail, with campfires on the busiest days. Redrawn nightly."),
           pic("journal", "The Journal. Five Story Missions — selected work in security, sound, signals and space.")]
    for m in MISSIONS:
        out.append(f'<a href="{m["repo"]}">\n' + pic(m["kind"], m["card_alt"]).replace("\n", "\n  ") + '\n</a>')
        notes_alt = f"Mission notes for {m['name']}. {m['job']} Field record: {m['record']} Outfit: {m['outfit']}. {m['credits']}".strip()
        out.append(f'<a href="{m["repo"]}">\n' + pic("notes-"+m["kind"], notes_alt).replace("\n", "\n  ") + '\n</a>')
        out.append('<p>' + " &nbsp; ".join(btn(*link) for link in m["links"]) + '</p>\n\n<br>')
    out.append(pic("workbench", "The Satchel — tools and technologies. Systems: C, C++, Python. Data and ML: SQL, PyTorch, Transformers. Interfaces: TypeScript, React, Web Audio."))
    out.append(pic("stranger", "Stranger Missions — a disaster mesh network and a survival-horror game. Open the board below."))
    # GitHub links any bare <img> to its own file, which swallows the click; inside <picture> it does not.
    board_button = btn("board", "OPEN THE BOARD", "#").split(">", 1)[1].rsplit("</a", 1)[0]
    board = ['<details>', f'<summary><picture>{board_button}</picture></summary>', '<br>']
    for key, name, url, body, extra in STRANGERS:
        board.append(f'<a href="{url}">\n' + pic("stranger-"+key, f"{name}: {body}").replace("\n", "\n  ") + '\n</a>')
        if extra:
            board.append('<p>' + btn(*extra) + '</p>')
    board.append('</details>')
    out.append("\n\n".join(board))
    out.append(pic("footer", "End of chapter. A rider crosses the valley at dusk. The post office is always open."))
    out.append(contact)
    return "\n\n".join(out) + "\n"


def trail_art():
    """Fixed lettering and rider for the nightly trail map. The cloud job has no font, so every word it
    shows is drawn here, on the owner's PC, and stored as finished artwork in trail-art.json."""
    rider=horse().replace(BLACK,CREAM)
    art={}
    for key,(w,h,span,ago) in {"desktop":(1000,230,"A YEAR IN THE SADDLE","ONE YEAR AGO"),"mobile":(600,300,"SIX MONTHS IN THE SADDLE","SIX MONTHS AGO")}.items():
        mobile=key=="mobile"
        hoof=f'<path d="M-3 0 A3 3 0 1 1 3 0" fill="none" stroke="{CREAM}" stroke-width="1.4" stroke-linecap="round"/>'
        fire=f'<path d="M0 -9 C4 -4 5 -1 3 2 C1 4 -1 4 -3 2 C-5 -1 -2 -4 0 -9 Z" fill="{RUST}"/>'
        labels=[text(36,46,"THE TRAIL / REDRAWN NIGHTLY",11,RUST,letter_spacing="1.3"),
                headline(span,33,84,(380 if mobile else 420),30,CREAM,False),
                text(36,h-26,ago,9,PAPER,letter_spacing="1.2",opacity=".7"),
                text(w-36,h-26,"TODAY",9,PAPER,text_anchor="end",letter_spacing="1.2",opacity=".7")]
        lx,ly=(36,110) if mobile else (w/2-150,h-26)
        labels += [group(hoof,f'translate({lx+4} {ly-3})'),text(lx+16,ly,"A DAY OF WORK",10,PAPER,letter_spacing="1"),
                   group(fire,f'translate({lx+136} {ly})'),text(lx+148,ly,"THE BUSIEST DAYS",10,PAPER,letter_spacing="1")]
        art[key]={"labels":"".join(labels),"rider":rider}
    return json.dumps(art,indent=1)+"\n"


def generate():
    files={'trail-art.json':trail_art()}
    for mobile in [False,True]:
        suffix="-mobile" if mobile else ""
        files[f'hero{suffix}.svg']=hero(mobile)
        files[f'journal{suffix}.svg']=divider(mobile)
        for name in [m["kind"] for m in MISSIONS]:
            files[f'{name}{suffix}.svg']=journal_card(name,mobile)
        files[f'workbench{suffix}.svg']=workbench(mobile)
        files[f'camp{suffix}.svg']=camp(mobile)
        files[f'stranger{suffix}.svg']=stranger(mobile)
        files[f'footer{suffix}.svg']=footer(mobile)
    for name,label in [("portfolio","PORTFOLIO"),("email","POST OFFICE"),("linkedin","LINKEDIN"),("github","COMPENDIUM")]:
        files[f'contact-{name}.svg']=button(label)
    files.update(themed_files())
    return files


def main():
    global FONT
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--font',type=Path,default=DEFAULT_FONT)
    parser.add_argument('--social',action='store_true',help='also write 1280x640 repository previews to output/social/')
    args=parser.parse_args()
    if not args.font.is_file():
        raise SystemExit('Chinese Rocks not found. Download it from Typodermic or dafont and pass --font PATH, or place it at '+str(DEFAULT_FONT))
    FONT=TTFont(args.font)
    if args.social:
        social_dir=ROOT/'output'/'social'
        social_dir.mkdir(parents=True,exist_ok=True)
        for kind in [m["kind"] for m in MISSIONS]:
            (social_dir/f'{kind}.svg').write_text(social(kind),encoding='utf-8',newline='\n')
        print('Social previews written to',social_dir)
    files=generate()
    errors=[]
    if not args.check:
        OUT.mkdir(parents=True,exist_ok=True)
    for name,content in files.items():
        if not name.endswith('.svg'):
            target=OUT/name
            if args.check:
                if not target.exists() or target.read_text(encoding='utf-8')!=content:
                    errors.append(name)
            else:
                target.write_text(content,encoding='utf-8',newline='\n')
            continue
        tree=ET.fromstring(content)
        ids=[node.attrib['id'] for node in tree.iter() if 'id' in node.attrib]
        if len(ids)!=len(set(ids)):
            raise SystemExit('Duplicate identifiers in '+name)
        if any(node.tag.rsplit('}',1)[-1] in {'script','foreignObject'} for node in tree.iter()):
            raise SystemExit('Unexpected active or external content in '+name)
        for node in tree.iter():
            if node.tag.rsplit('}',1)[-1]=='image' and not node.attrib.get('href','').startswith('data:image/webp;base64,'):
                raise SystemExit('Image dependencies must be embedded in '+name)
        target=OUT/name
        if args.check:
            if not target.exists() or target.read_text(encoding='utf-8')!=content:
                errors.append(name)
        else:
            target.write_text(content,encoding='utf-8',newline='\n')
    readme_text=readme()
    if args.check:
        if (ROOT/'README.md').read_text(encoding='utf-8')!=readme_text:
            errors.append('README.md')
    else:
        (ROOT/'README.md').write_text(readme_text,encoding='utf-8',newline='\n')
    if errors:
        raise SystemExit('Regenerate these assets: '+', '.join(errors))
    if args.check:
        class Images(HTMLParser):
            def handle_starttag(self,tag,values):
                values=dict(values)
                if tag=='img' and not values.get('alt'):
                    raise SystemExit('A README image is missing alternative text')
                for key in ('src','srcset'):
                    if key in values and not (ROOT/values[key]).is_file():
                        raise SystemExit('Missing image: '+values[key])
        Images().feed((ROOT/'README.md').read_text(encoding='utf-8'))
        print('README image paths and alternative text verified.')
    print(f'{"Verified" if args.check else "Generated"} {len(files)} self-contained RDR2-inspired SVGs.')


if __name__=='__main__':
    main()
