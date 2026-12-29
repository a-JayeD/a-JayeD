"""Builds every SVG in assets/ for the profile README.

    pip install fonttools uharfbuzz
    python scripts/build_assets.py

GitHub shows README images without web fonts, so all text is converted to
outlines here. Change the wording or colours below and run the script again.
Font: Anek Latin (SIL Open Font License), downloaded on first run.
"""
import math
import tempfile
import urllib.request
from functools import lru_cache
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

OUT = Path(__file__).resolve().parent.parent / "assets"
FONT_URL = ("https://raw.githubusercontent.com/google/fonts/main/ofl/"
            "aneklatin/AnekLatin%5Bwdth,wght%5D.ttf")
FONT = Path(tempfile.gettempdir()) / "AnekLatin.ttf"

BRICK, RICE, MARIGOLD = "#9E3523", "#FBF2E2", "#F2A833"
GREEN, INDIGO, CLAY, INK = "#0F5145", "#222C4E", "#E9B49B", "#2A1713"


# ---------- text ----------

@lru_cache(None)
def font(weight, width):
    if not FONT.exists():
        urllib.request.urlretrieve(FONT_URL, FONT)
    tt = instantiateVariableFont(TTFont(FONT), {"wght": weight, "wdth": width})
    path = Path(tempfile.gettempdir()) / f"anek-{weight}-{width}.ttf"
    tt.save(path)
    return tt, hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))


def text(s, x, y, size, fill, weight=500, width=100, anchor="start"):
    tt, hf = font(weight, width)
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    hb.shape(hf, buf)
    k = size / tt["head"].unitsPerEm
    total = sum(p.x_advance for p in buf.glyph_positions) * k
    x -= {"start": 0, "middle": total / 2, "end": total}[anchor]
    glyphs, order = tt.getGlyphSet(), tt.getGlyphOrder()
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        t = (k, 0, 0, -k, x + pos.x_offset * k, y - pos.y_offset * k)
        glyphs[order[info.codepoint]].draw(TransformPen(pen, t))
        x += pos.x_advance * k
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


# ---------- shared ----------

BASE_CSS = """
.d{stroke-dasharray:1;animation:draw 1.6s cubic-bezier(.45,0,.2,1) backwards}
@keyframes draw{from{stroke-dashoffset:1;opacity:0}8%{opacity:1}to{stroke-dashoffset:0}}
.p{animation:pop .5s cubic-bezier(.2,.8,.3,1) backwards}
@keyframes pop{from{opacity:0}}
@keyframes spin{to{transform:rotate(360deg)}}
"""
STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def svg(name, w, h, title, body, css="", radius=0, gap=0):
    clip = (f'<clipPath id="c"><rect width="{w}" height="{h}" rx="{radius}"/></clipPath>')
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h + gap}" '
        f'width="{w}" height="{h + gap}" role="img" aria-label="{title}"><title>{title}</title>'
        f"<style>{BASE_CSS}{css}{STILL}</style><defs>{clip}</defs>"
        f'<g clip-path="url(#c)">{body}</g></svg>\n')


def around(n, shape, offset=0.0):
    return "".join(f'<g transform="rotate({offset + i * 360 / n:.2f})">{shape}</g>'
                   for i in range(n))


def line(d, delay, extra=""):
    return f'<path class="d" pathLength="1" style="animation-delay:{delay}s" {extra} d="{d}"/>'


def dot(r, y, delay, fill=RICE):
    return f'<circle class="p" style="animation-delay:{delay}s" cy="{-y}" r="{r}" fill="{fill}"/>'


def petal(a, b, w):
    """Pointed petal from radius a to radius b, w wide."""
    m = b - a
    return (f"M0,{-a} C{w},{-(a + m * .3):.1f} {w * .8:.1f},{-(a + m * .72):.1f} 0,{-b} "
            f"C{-w * .8:.1f},{-(a + m * .72):.1f} {-w},{-(a + m * .3):.1f} 0,{-a}")


def ring(r):
    return f"M0,{-r} A{r},{r} 0 1 1 -.01,{-r}"


def alpona(cx, cy, scale=1.0):
    curl = ("M0,-206 C40,-214 48,-262 14,-268 C-12,-272 -20,-240 0,-236 "
            "C12,-234 14,-250 4,-252")
    layers = [
        (150, 0, line(ring(12), .1) + around(8, line(petal(20, 62, 17), .2))
         + line(ring(74), .5)),
        (220, 1, around(12, line(petal(82, 160, 30), .7) + line(petal(98, 138, 11), 1.1))
         + around(12, dot(5, 152, 1.5, MARIGOLD), 15)),
        (180, 0, line(ring(174), 1.2) + around(36, dot(3.6, 186, 1.6)) + line(ring(198), 1.4)),
        (260, 1, around(12, line(curl, 1.7))
         + around(12, line(petal(206, 300, 24), 1.9) + line("M0,-222 L0,-276", 2.3), 15)),
        (260, 1, around(12, dot(6, 318, 2.5, MARIGOLD), 15) + around(12, dot(4, 288, 2.5))
         + around(12, line("M0,-338 A112,112 0 0 1 169,-292.7", 2.4))),
    ]
    out = "".join(
        f'<g style="animation:spin {t}s linear infinite{" reverse" if rev else ""}">{shape}</g>'
        for t, rev, shape in layers)
    return (f'<g transform="translate({cx} {cy}) scale({scale})" fill="none" stroke="{RICE}" '
            f'stroke-width="4" stroke-linecap="round" stroke-linejoin="round">{out}</g>')


# ---------- hero ----------

def hero():
    t = "Ali Arman Jayed, full-stack developer"
    body = (f'<rect width="1200" height="560" fill="{BRICK}"/>' + alpona(955, 280, .95)
            + text("Ali Arman", 64, 206, 116, RICE, 800, 100)
            + text("Jayed", 64, 312, 116, RICE, 800, 100)
            + text("Full-stack developer building", 68, 396, 33, RICE)
            + text("software for small businesses", 68, 438, 33, RICE)
            + text("United International University, Dhaka", 68, 502, 27, MARIGOLD, 600))
    svg("hero", 1200, 560, t, body, radius=20)
    body = (f'<rect width="720" height="940" fill="{BRICK}"/>' + alpona(450, 250, 1.05)
            + f'<rect y="560" width="720" height="380" fill="{BRICK}"/>'
            + text("Ali Arman", 44, 672, 122, RICE, 800, 100)
            + text("Jayed", 44, 780, 122, RICE, 800, 100)
            + text("Full-stack developer building", 46, 850, 39, RICE)
            + text("software for small businesses", 46, 898, 39, RICE))
    svg("hero-mobile", 720, 940, t, body, radius=28)


# ---------- project cards: 820 x 560, scene lives in the top 330 ----------

def card(name, title, lines, stack, bg, fg, accent, scene, css=""):
    body = (f'<rect width="820" height="560" fill="{bg}"/>' + scene
            + text(title, 44, 402, 60, fg, 750, 100)
            + "".join(text(s, 45, 450 + i * 39, 34, fg) for i, s in enumerate(lines))
            + text(stack, 45, 532, 27, accent, 600))
    svg(f"project-{name}", 820, 560, f"{title}: {' '.join(lines)}", body, css, radius=24, gap=16)


def ovi():
    stops = [90, 250, 410, 570, 730]
    marks = "".join(f'<circle cx="{x}" cy="246" r="11" fill="{INDIGO}" stroke="{RICE}" stroke-width="4"/>'
                    f'<circle class="s{x}" '
                    f'cx="{x}" cy="246" r="11" fill="{MARIGOLD}"/>' for x in stops)
    car = (f'<path fill="{MARIGOLD}" d="M-88,-22 C-90,-46 -72,-52 -52,-55 C-34,-78 -16,-86 12,-86 '
           'C38,-86 50,-72 64,-56 C82,-53 90,-46 88,-22 Z"/>'
           f'<path fill="{INDIGO}" d="M-36,-55 C-26,-68 -14,-74 0,-74 L0,-55 Z M10,-74 '
           'C28,-74 38,-66 46,-55 L10,-55 Z"/>'
           + "".join(f'<circle cx="{x}" cy="-22" r="17" fill="{INDIGO}" stroke="{RICE}" stroke-width="6"/>'
                     for x in (-50, 50)))
    scene = (f'<path d="M0,246 H820" stroke="{RICE}" stroke-width="4"/>{marks}'
             f'<g transform="translate(410 224)"><g class="car">{car}</g></g>')
    css = ("""@keyframes car{from{transform:translateX(-500px)}to{transform:translateX(500px)}}
.car{animation:car 9s linear infinite}"""
           + "".join(f".s{x}{{animation:s{x} 9s infinite}}@keyframes s{x}{{0%,{(x + 90) / 10 - 1}%{{opacity:0}}"
                     f"{(x + 90) / 10}%,97%{{opacity:1}}to{{opacity:0}}}}" for x in stops))
    card("ovi", "OVI Drive", ["Runs a car dealership end to end, from", "import paperwork to delivery."],
         "Next.js, TypeScript, Supabase", INDIGO, RICE, MARIGOLD, scene, css)


def restaurant():
    def ticket(x, rows, done):
        zig = " ".join(f"l-13,{12 if i % 2 == 0 else -12}" for i in range(12))
        mark = (f'<path d="M104,170 l14,15 l28,-32" fill="none" stroke="{GREEN}" stroke-width="9" '
                'stroke-linecap="round" stroke-linejoin="round"/>' if done else
                f'<circle cx="122" cy="169" r="13" fill="{BRICK}"/>')
        items = "".join(f'<path d="M22,{58 + i * 27} h{w}" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
                        for i, w in enumerate(rows))
        return (f'<g transform="translate({x} 56)"><path fill="{RICE}" d="M0,0 H156 V214 {zig} Z"/>'
                f'<path d="M22,30 h54" stroke="{BRICK}" stroke-width="12" stroke-linecap="round"/>{items}{mark}</g>')
    kinds = [([96, 70, 104], 1), ([80, 108], 0), ([108, 88, 60], 1), ([64, 98, 82], 0), ([100, 74], 1)]
    row = "".join(ticket(i * 190, *kinds[i % 5]) for i in range(10))
    scene = (f'<g class="rail">{row}</g><rect y="44" width="820" height="26" fill="{INK}"/>')
    css = "@keyframes rail{to{transform:translateX(-950px)}}.rail{animation:rail 38s linear infinite}"
    card("restaurant", "Restaurant OS", ["Waiter orders, a kitchen board, billing", "and QR menus, in Bangla and English."],
         "React, TypeScript, Supabase, PWA", MARIGOLD, INK, "#7A2414", scene, css)


def rothing():
    def contour(k, dy):
        pts = []
        for i in range(48):
            a = i / 48 * math.tau
            r = k * (1 + .13 * math.sin(3 * a + 1 + k * .002) + .07 * math.cos(5 * a))
            pts.append((410 + r * 1.5 * math.cos(a), dy + r * .5 * math.sin(a)))
        n, d = len(pts), f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
        for i in range(n):
            p0, p1, p2, p3 = (pts[(i + j) % n] for j in (-1, 0, 1, 2))
            d += (f"C{p1[0] + (p2[0] - p0[0]) / 6:.1f},{p1[1] + (p2[1] - p0[1]) / 6:.1f} "
                  f"{p2[0] - (p3[0] - p1[0]) / 6:.1f},{p2[1] - (p3[1] - p1[1]) / 6:.1f} {p2[0]:.1f},{p2[1]:.1f}")
        return d + "Z"
    tones = ["#175F52", "#1F6D5E", "#287B6B", "#338A78", "#409A87"]
    land = "".join(f'<path d="{contour(k, y)}" fill="{tones[i]}"/>' for i, (k, y) in
                   enumerate([(215, 214), (174, 202), (133, 188), (90, 173), (48, 158)]))
    pins = ""
    for i, (x, y, c) in enumerate([(210, 226, RICE), (398, 160, MARIGOLD), (560, 184, RICE), (470, 268, MARIGOLD)]):
        pins += (f'<g transform="translate({x} {y})"><ellipse class="ping" style="animation-delay:{i * .5}s" '
                 f'rx="34" ry="13" fill="none" stroke="{c}" stroke-width="4"/>'
                 f'<g class="pin" style="animation-delay:{i * .5}s"><path fill="{c}" d="M0,0 C-10,-26 -32,-38 -32,-62 '
                 f'A32,32 0 0 1 32,-62 C32,-38 10,-26 0,0Z"/><path fill="{GREEN}" d="M-9,-77 L15,-62 L-9,-47Z"/></g></g>')
    css = """.pin{animation:pin 8s infinite}.ping{animation:ping 8s infinite}
@keyframes pin{0%{transform:translateY(-60px);opacity:0;animation-timing-function:cubic-bezier(.5,0,.9,.6)}
5%{transform:none;opacity:1}92%{transform:none;opacity:1}98%,to{transform:translateY(-24px);opacity:0}}
@keyframes ping{0%,5%{transform:scale(.2);opacity:0}6%{transform:scale(.2);opacity:1}20%{transform:scale(1.5);opacity:0}
to{transform:scale(1.5);opacity:0}}"""
    card("rothing", "RoThing", ["A 3D map of Bangladesh that pins every", "video to the place it was filmed."],
         "Next.js, MapLibre, Supabase", GREEN, RICE, MARIGOLD, land + pins, css)


def mathartist():
    def rose(n, d, R):
        turns = 720
        pts = [(R * math.cos(n / d * t) * math.cos(t), R * math.cos(n / d * t) * math.sin(t))
               for t in (i / turns * math.tau * d / (2 if n * d % 2 else 1) for i in range(turns + 1))]
        return "M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    grid = "".join(f'<path d="M{x},0 V340"/>' for x in range(50, 820, 60)) + \
           "".join(f'<path d="M0,{y} H820"/>' for y in range(56, 340, 60))
    scene = (f'<g stroke="#B4503B" stroke-width="2">{grid}</g>'
             f'<g fill="none" stroke-width="5" stroke-linejoin="round" stroke-linecap="round">')
    for i, (x, n, d, c) in enumerate([(170, 5, 1, RICE), (410, 7, 3, MARIGOLD), (650, 4, 1, RICE)]):
        scene += (f'<path class="rose" pathLength="1" style="animation-delay:{i * .7}s" stroke="{c}" '
                  f'transform="translate({x} 176)" d="{rose(n, d, 108 if i != 1 else 122)}"/>')
    scene += "</g>"
    css = """.rose{stroke-dasharray:1 1;animation:rose 12s ease-in-out infinite}
@keyframes rose{0%{stroke-dashoffset:1}45%,85%{stroke-dashoffset:0}to{stroke-dashoffset:-1}}"""
    card("mathartist", "MathArtist", ["The class 9\u201310 maths book retold as", "stories, labs and games, in Bangla."],
         "React, TypeScript, KaTeX", BRICK, RICE, MARIGOLD, scene, css)


def inaya():
    scene = ""
    for i, (x, r, c, beads) in enumerate([(130, 84, BRICK, 20), (272, 100, GREEN, 0), (420, 88, "#C9791A", 24),
                                          (562, 104, INDIGO, 0), (704, 82, BRICK, 16)]):
        y = 292 - r
        deco = around(beads, f'<circle cy="{-r + 11}" r="5" fill="{RICE}"/>') if beads else \
            f'<circle r="{r - 11}" fill="none" stroke="{MARIGOLD}" stroke-width="6" stroke-dasharray="14 12"/>'
        scene += (f'<g transform="translate({x} {y})"><g class="roll" style="animation-delay:{-i * .35}s">'
                  f'<circle r="{r - 11}" fill="none" stroke="{c}" stroke-width="22"/>{deco}</g></g>')
    scene += f'<path d="M0,294 H820" stroke="{INK}" stroke-width="4"/>'
    css = """.roll{animation:roll 6s ease-in-out infinite alternate}
@keyframes roll{from{transform:translateX(-14px) rotate(-9deg)}to{transform:translateX(14px) rotate(9deg)}}"""
    card("inaya", "INAYA", ["The back office for a handmade goods", "shop: stock, orders, payments, offers."],
         "React, TypeScript, Supabase", CLAY, INK, "#7A2414", scene, css)


def mpower():
    top = "M-10,180 H150 l12,-26 l22,52 l22,-52 l22,52 l22,-52 l12,26 H470 V96 H560"
    ret = "M680,96 H740 V262 H-10"
    scene = (f'<g fill="none" stroke="#5B6794" stroke-width="6" stroke-linejoin="round"><path d="{top}"/><path d="{ret}"/></g>'
             f'<g fill="none" stroke="{MARIGOLD}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round">'
             f'<path class="amp" pathLength="1" d="{top}"/><path class="amp b" pathLength="1" d="{ret}"/></g>'
             f'<path d="M380,180 V262" stroke="#5B6794" stroke-width="6"/>'
             f'<path d="M340,212 H420 M340,232 H420" stroke="{INDIGO}" stroke-width="20"/>'
             f'<path d="M344,212 H416 M344,232 H416" stroke="{RICE}" stroke-width="7" stroke-linecap="round"/>'
             f'<circle class="glow" cx="620" cy="96" r="60" fill="{MARIGOLD}"/>'
             f'<circle cx="620" cy="96" r="60" fill="none" stroke="{RICE}" stroke-width="6"/>'
             f'<path d="M560,96 h24 l10,-24 l17,48 l17,-48 l17,48 l10,-24 h24" fill="none" stroke="{RICE}" '
             'stroke-width="6" stroke-linejoin="round"/>')
    css = """.amp{stroke-dasharray:.16 2;stroke-dashoffset:.17;animation:amp 5s linear infinite}
@keyframes amp{0%{stroke-dashoffset:.17}48%,to{stroke-dashoffset:-1.01}}
.b{animation-name:ampb}@keyframes ampb{0%,48%{stroke-dashoffset:.17}96%,to{stroke-dashoffset:-1.01}}
.glow{opacity:.55;animation:glow 5s infinite}
@keyframes glow{0%,42%{opacity:.08}50%{opacity:.9}80%,to{opacity:.08}}"""
    card("mpower", "M.Power Engineering", ["Website and admin system for an", "electrical engineering training centre."],
         "React, TypeScript, Cloudflare, Supabase", INDIGO, RICE, MARIGOLD, scene, css)


def projectmate():
    def person(c):
        return f'<circle cy="-20" r="19" fill="{c}"/><path fill="{c}" d="M-32,38 C-32,8 -18,4 0,4 C18,4 32,8 32,38Z"/>'
    scene = f'<rect x="170" y="86" width="480" height="172" rx="86" fill="none" stroke="{INK}" stroke-width="5" stroke-dasharray="14 14"/>'
    who = [(250, BRICK, 0, 0), (357, GREEN, -270, -60), (463, INDIGO, 90, 210), (570, "#C9791A", 260, -60)]
    css = ""
    for i, (x, c, dx, dy) in enumerate(who):
        scene += f'<g transform="translate({x} 168)"><g class="m{i}">{person(c)}</g></g>'
        if i:
            a = 6 + i * 13
            css += (f".m{i}{{animation:m{i} 10s cubic-bezier(.3,0,.2,1) infinite}}@keyframes m{i}{{0%,{a}%"
                    f"{{transform:translate({dx}px,{dy}px);opacity:0}}{a + 11}%,90%{{transform:none;opacity:1}}"
                    f"97%,to{{transform:none;opacity:0}}}}")
    card("projectmate", "ProjectMate", ["Helps university students find a course", "project group, or fill the one they have."],
         "Node.js, Express, PostgreSQL", RICE, INK, BRICK, scene, css)


def familylink():
    def tree(cx, flip):
        s = -1 if flip else 1
        P = {"a": (cx - 48, 62), "b": (cx + 48, 62), "c": (cx - 95 * s, 162), "d": (cx + 60 * s, 162),
             "e": (cx - 145 * s, 262), "f": (cx - 45 * s, 262)}
        wire = (f"M{cx - 48},62 H{cx + 48} M{cx},62 V112 M{P['c'][0]},162 V112 H{P['d'][0]} V162 "
                f"M{P['c'][0]},162 V212 M{P['e'][0]},262 V212 H{P['f'][0]} V262")
        return (f'<path d="{wire}" fill="none" stroke="#8DB8AB" stroke-width="5" stroke-linejoin="round"/>'
                + "".join(f'<circle cx="{x}" cy="{y}" r="21" fill="{RICE}"/>' for x, y in P.values()))
    scene = (f'<path class="link" pathLength="1" d="M280,162 H540" stroke="{MARIGOLD}" stroke-width="8"/>'
             + tree(220, False) + tree(600, True)
             + "".join(f'<circle class="kin" cx="{x}" cy="162" r="27" fill="{MARIGOLD}"/>' for x in (280, 540)))
    css = """.link{stroke-dasharray:1 1;animation:link 7s ease-in-out infinite}
@keyframes link{0%,18%{stroke-dashoffset:1}40%,88%{stroke-dashoffset:0}to{stroke-dashoffset:-1}}
.kin{animation:kin 7s infinite}@keyframes kin{0%,6%{opacity:0}14%,90%{opacity:1}to{opacity:0}}"""
    card("familylink", "FamilyLink", ["Private family trees that spot when two", "families share a relative."],
         "Next.js, Prisma, PostgreSQL", GREEN, RICE, MARIGOLD, scene, css)


# ---------- contact tiles and closing border ----------

def contact(name, label, bg, fg):
    svg(f"contact-{name}", 392, 112, label,
        f'<rect width="392" height="112" fill="{bg}"/>' + text(label, 196, 68, 38, fg, 700, 100, "middle"),
        radius=20, gap=12)


def border():
    unit = (f'<path d="M0,96 C10,40 50,22 60,22 C70,22 110,40 120,96 M24,96 C30,62 52,48 60,48 C68,48 90,62 96,96"/>'
            f'<path d="M60,96 V72"/>')
    dots = f'<circle cx="0" cy="34" r="6" fill="{MARIGOLD}"/><circle cx="60" cy="8" r="0"/>'
    strip = "".join(f'<g transform="translate({i * 120} 0)"><g fill="none" stroke="{RICE}" stroke-width="4" '
                    f'stroke-linecap="round">{unit}</g>{dots}</g>' for i in range(12))
    svg("border", 1200, 112, "Alpona border",
        f'<rect width="1200" height="112" fill="{BRICK}"/><g class="run">{strip}</g>'
        f'<path d="M0,98 H1200" stroke="{RICE}" stroke-width="4"/>',
        ".run{animation:run 14s linear infinite}@keyframes run{to{transform:translateX(-120px)}}", radius=20)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for build in (hero, ovi, restaurant, rothing, mathartist, inaya, mpower, projectmate, familylink, border):
        build()
    contact("linkedin", "LinkedIn", INDIGO, RICE)
    contact("email", "Email", BRICK, RICE)
    contact("medium", "Medium", MARIGOLD, INK)
    contact("codeforces", "Codeforces", GREEN, RICE)
