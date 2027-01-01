"""Generates assets/hero.svg: a shaded ASCII eye that blinks and looks around.
No JavaScript: every pose is a layer, and CSS keyframes switch between them.
Usage: python scripts/make_hero.py path/to/ibm-plex-mono-500.woff2
"""
import base64, io, math, sys
from html import escape
import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont
import eye

W, H = 880, 616
BG, PANEL, BORDER, TEXT, MUTED, DIM, GREEN = "#0d1117", "#161b22", "#30363d", "#e6edf3", "#8b949e", "#484f58", "#7ee787"
X0, Y0 = (W - eye.W) / 2, 50
RAMP = " .:;+xoX#%@"
GREYS = ["#3a414a", "#59616b", "#7d8590", "#aab2bb", "#f0f6fc"]
GREENS = ["#1d4429", "#2f6b3f", "#469a58", "#62c474", "#8df096"]

def to_cells(dx, close):
    """Each cell becomes (character, colour class) or None."""
    l, g = eye.cells(dx, 0, close)
    out = []
    for r in range(eye.ROWS):
        row = []
        for c in range(eye.COLS):
            v, gr = l[r, c], g[r, c] > .5
            if gr: v = min(1, v * 1.15)
            k = int(min(len(RAMP) - 1, (max(0, v - .03) ** .75) * 11))
            if k == 0: row.append(None); continue
            t = min(4, int(v ** .85 * 5.6))
            row.append((RAMP[k], ("g" if gr else "w") + str(t)))
        out.append(row)
    up, lo = eye.lids(close)
    a, b = eye.IN[0], eye.OUT[0]
    for y, x0, x1, tone in ((eye.FOLD0 + 20 * close, -262, 300, "w1"), (lo, a + 6, b - 6, "w2"), (up, a, b, "w4")):
        if close == 1 and y is lo: continue
        for (r, c), ch in eye.line(y, x0, x1).items(): out[r][c] = (ch, tone)
    return out

def draw(g, mask):
    out = []
    for r in range(eye.ROWS):
        idx = [c for c in range(eye.COLS) if mask[r][c] and g[r][c]]
        if not idx: continue
        runs, cur, s = [], None, ""
        for c in range(idx[0], idx[-1] + 1):
            v = g[r][c] if mask[r][c] else None
            if v and v[1] != cur:
                if cur: runs.append((cur, s))
                cur, s = v[1], ""
            s += v[0] if v else " "
        runs.append((cur, s))
        out.append(f'<text x="{X0 + idx[0]*eye.CW:.1f}" y="{Y0 + (r+.8)*eye.CH:.1f}">' +
                   "".join(f'<tspan class="{k}">{escape(t)}</tspan>' for k, t in runs) + "</text>")
    return "".join(out)

# ---- poses and timeline ----
cw = eye.CW
POSES = {"c": (0, 0)}
for n, k in enumerate((5, 16, 25, 29), 1): POSES[f"l{n}"] = (-k * cw, 0); POSES[f"r{n}"] = (k * cw, 0)
POSES.update(b1=(0, .3), b2=(0, .68), b3=(0, 1))
go = lambda s, hold: [(s+"1", .04), (s+"2", .04), (s+"3", .05), (s+"4", hold), (s+"3", .05), (s+"2", .04), (s+"1", .04)]
BLINK = [("b1", .045), ("b2", .045), ("b3", .12), ("b2", .06), ("b1", .07)]
TL = [("c", 2.0)] + BLINK + [("c", 1.3)] + go("l", 1.6) + [("c", 1.1)] + go("r", 1.6) + [("c", .7)] + BLINK + [("c", 1.6)]
TOTAL = sum(t for _, t in TL)

def keyframes(name, on_for):
    ks, t, prev = [], 0, None
    for p, d in TL:
        on = int(p in on_for)
        if on != prev: ks.append(f"{t / TOTAL * 100:.3f}%{{opacity:{on}}}"); prev = on
        t += d
    ks.append(f"100%{{opacity:{int(TL[0][0] in on_for)}}}")
    return f"@keyframes {name}{{{''.join(ks)}}}"

G = {p: to_cells(*a) for p, a in POSES.items()}
OPEN = [p for p in POSES if p[0] != "b"]
rng = lambda f: [[f(r, c) for c in range(eye.COLS)] for r in range(eye.ROWS)]
always = rng(lambda r, c: all(g[r][c] == G["c"][r][c] for g in G.values()))
gaze = rng(lambda r, c: not always[r][c] and all(G[p][r][c] == G["c"][r][c] for p in OPEN))
art = f'<g>{draw(G["c"], always)}</g><g class="f" style="animation-name:open">{draw(G["c"], gaze)}</g>'
KF = keyframes("open", OPEN)
for p in POSES:
    m = rng(lambda r, c: not always[r][c] and not (p in OPEN and gaze[r][c]))
    art += f'<g class="f" style="animation-name:{p}" opacity="{int(p == "c")}">{draw(G[p], m)}</g>'
    KF += keyframes(p, [p])

# ---- ARYAN banner, drawn as shapes so it never depends on a font ----
BANNER = """ █████╗ ██████╗ ██╗   ██╗ █████╗ ███╗   ██╗
██╔══██╗██╔══██╗╚██╗ ██╔╝██╔══██╗████╗  ██║
███████║██████╔╝ ╚████╔╝ ███████║██╔██╗ ██║
██╔══██║██╔══██╗  ╚██╔╝  ██╔══██║██║╚██╗██║
██║  ██║██║  ██║   ██║   ██║  ██║██║ ╚████║
╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═══╝""".split("\n")
bw, bh, bx0, by0 = 8.6, 16, 40, 412
blocks = lines = ""
for r, row in enumerate(BANNER):
    c = 0
    while c < len(row):
        x, y, ch = bx0 + c * bw, by0 + r * bh, row[c]
        if ch == "█":
            n = len(row[c:]) - len(row[c:].lstrip("█"))
            blocks += f"M{x:.1f} {y}h{n*bw:.1f}v{bh+.3:.1f}h-{n*bw:.1f}z"; c += n; continue
        l, m, a, b, e = x, x + bw / 2, x + bw / 2 - 1.6, x + bw / 2 + 1.6, x + bw
        t, v, u, d, z = y, y + bh / 2, y + bh / 2 - 1.6, y + bh / 2 + 1.6, y + bh
        P = {"═": (l, u, e, u, None, l, d, e, d), "║": (a, t, a, z, None, b, t, b, z),
             "╗": (l, u, b, u, b, z, None, l, d, a, d, a, z), "╔": (e, u, a, u, a, z, None, e, d, b, d, b, z),
             "╝": (l, u, a, u, a, t, None, l, d, b, d, b, t), "╚": (e, u, b, u, b, t, None, e, d, a, d, a, t)}.get(ch)
        if P:
            pts, cur = [], []
            for q in P + (None,):
                if q is None: pts.append(cur); cur = []
                else: cur.append(q)
            for s in pts: lines += "M" + "L".join(f"{s[i]:.1f} {s[i+1]:.1f}" for i in range(0, len(s), 2))
        c += 1

# ---- the portfolio's ~ - wave, running out of the N ----
PER, wcw = 18, 8.4
wx = bx0 + 44 * bw + 6
n = int((W - 40 - wx) / wcw) + PER + 2
rows = ["", "", ""]
for i in range(n):
    s = math.sin(i * 2 * math.pi / PER)
    rows[0] += "~" if s > .6 else " "; rows[1] += "-" if abs(s) <= .6 else " "; rows[2] += "~" if s < -.6 else " "
wave = "".join(f'<text y="{by0 + 38 + j*15}" x="{wx:.1f}" xml:space="preserve">{rw}</text>' for j, rw in enumerate(rows))

# ---- font subset ----
used = "".join(map(chr, range(32, 127))) + "·¯"
f = TTFont(sys.argv[1]); o = subset.Options(); o.flavor = "woff2"; o.layout_features = []
sb = subset.Subsetter(o); sb.populate(text=used); sb.subset(f)
buf = io.BytesIO(); f.flavor = "woff2"; f.save(buf)
font = base64.b64encode(buf.getvalue()).decode()

css = f"""@font-face{{font-family:P;src:url(data:font/woff2;base64,{font})}}
text{{font-family:P,ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre;fill:{TEXT}}}
.eye text{{font-size:7px}}.m{{fill:{MUTED}}}.g{{fill:{GREEN}}}
{"".join(f".w{i}{{fill:{a}}}.g{i}{{fill:{b}}}" for i, (a, b) in enumerate(zip(GREYS, GREENS)))}
.f{{animation:{TOTAL:.2f}s step-end infinite}}
.wave{{animation:wave 2.4s steps({PER}) infinite}}.wave text{{font-size:14px;fill:{DIM}}}
.cur{{animation:cur 1.1s step-end infinite}}
@keyframes wave{{to{{transform:translateX(-{PER*wcw}px)}}}}@keyframes cur{{50%{{opacity:0}}}}
{KF}
@media (prefers-reduced-motion:reduce){{.f,.wave,.cur{{animation:none}}}}"""

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t">
<title id="t">Terminal window with an ASCII eye that blinks and looks left and right. Aryan Agrawal, Computer Vision Researcher / Engineer.</title>
<style>{css}</style>
<clipPath id="k"><rect x="{wx}" y="{by0}" width="{W-40-wx}" height="100"/></clipPath>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="10" fill="{BG}" stroke="{BORDER}"/>
<path d="M.5 38V10.5a10 10 0 0 1 10-10h{W-21}a10 10 0 0 1 10 10V38z" fill="{PANEL}" stroke="{BORDER}"/>
<g fill="{DIM}"><circle cx="24" cy="20" r="6"/><circle cx="44" cy="20" r="6"/><circle cx="64" cy="20" r="6"/></g>
<text class="m" style="font-size:14px" x="{W/2}" y="25" text-anchor="middle">aryan@github: ~</text>
<g class="eye">{art}</g>
<path d="{blocks}" fill="{GREEN}"/><path d="{lines}" fill="none" stroke="{GREEN}" stroke-width="1.1" opacity=".75"/>
<g clip-path="url(#k)"><g class="wave">{wave}</g></g>
<text x="40" y="546" style="font-size:21px">Computer Vision Researcher / Engineer</text>
<text x="40" y="571" style="font-size:15.5px" class="m">B.Tech CSE (AI/ML) · LPU · Research Intern, IIT (BHU)</text>
<text x="40" y="598" style="font-size:15.5px"><tspan class="g">aryan@github</tspan><tspan class="m">:~$</tspan></text>
<rect class="cur" x="192" y="585" width="9" height="17" fill="{TEXT}"/>
</svg>"""
open("assets/hero.svg", "w").write(svg)
print(len(svg) // 1024, "KB", f"loop {TOTAL:.2f}s")
