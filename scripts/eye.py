"""Renders a shaded eye to a luminance field, then to ASCII cells.

Two fields come out: L (brightness 0..1) and G (how much of it is iris, 0..1).
"""
import numpy as np

CW, CH = 4.2, 7.2                 # character cell, px
COLS, ROWS = 190, 48
SX, SY = 4, 6                     # samples per cell
W, H = COLS * CW, ROWS * CH
CX, CY = W / 2, H / 2 + 14
R_IRIS, R_PUP = 106, 38

xs = (np.arange(COLS * SX) + .5) * CW / SX - CX
ys = (np.arange(ROWS * SY) + .5) * CH / SY - CY
X, Y = np.meshgrid(xs, ys)
ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))

def bez(p):
    t = np.linspace(0, 1, 600)[:, None]; p = np.array(p, float)
    q = (1-t)**3*p[0] + 3*(1-t)**2*t*p[1] + 3*(1-t)*t*t*p[2] + t**3*p[3]
    return np.interp(xs, q[:, 0], q[:, 1]), q

IN, OUT = (-318, 42), (322, -14)
UP0, _ = bez([IN, (-205, -142), (120, -196), OUT])
LO0, _ = bez([IN, (-150, 112), (165, 138), OUT])
FOLD0, _ = bez([(-318, 2), (-215, -196), (135, -250), (352, -44)])
inside = (xs > IN[0]) & (xs < OUT[0])

def fbm(a, seed, octs=((30, 1), (61, .8))):
    r = np.random.default_rng(seed); out = 0; tot = 0
    for n, w in octs:
        v = r.random(n); t = (a / (2*np.pi) % 1) * n; i = t.astype(int); f = t - i; f = f*f*(3-2*f)
        out = out + w * (v[i % n] * (1-f) + v[(i+1) % n] * f); tot += w
    return out / tot

def lids(close):
    shut = UP0 + (LO0 - UP0) * .84
    up = UP0 + (shut - UP0) * close
    lo = LO0 - (LO0 - shut) * close ** 2
    return up, lo

def render(dx, dy=0, close=0.0):
    up, lo = lids(close)
    up_, lo_ = up[None, :], np.maximum(lo, up)[None, :]
    open_ = (close < 1) * ss(-1.2, 1.2, Y - up_) * ss(-1.2, 1.2, lo_ - Y) * inside[None, :]
    U = X / 320

    # skin: soft light falling off into the dark
    vig = np.exp(-((X / 300) ** 2) ** 1.5 * .9) * np.exp(-((Y + 20) / 128) ** 4)
    dist_up = up_ - Y
    fold = FOLD0[None, :] + 20 * close
    skin = 0 * vig
    side = ss(IN[0] - 4, IN[0] + 70, X) * ss(OUT[0] + 4, OUT[0] - 70, X)
    lidband = ss(-4, 10, Y - fold) * (dist_up > 0)
    skin += lidband * .20 * close * side * vig * np.exp(-((dist_up - 22) / (17 + 30 * close)) ** 2)       # light on the lid
    skin *= 1 - .95 * np.exp(-((Y - fold) / 4.6) ** 2) * ss(345, 250, np.abs(X))           # crease
    d_lo = Y - lo_
    skin += .0 * side * vig * np.exp(-((d_lo - 8) / 6) ** 2) * (d_lo > 0)                        # wet lower rim
    skin *= 1 - .5 * np.exp(-((d_lo - 30) / 8) ** 2) * (d_lo > 0)
    L = skin; G = np.zeros_like(L)

    # eyeball
    sph = np.clip(1 - (X / 345) ** 2 - ((Y + 4) / 190) ** 2, 0, 1) ** .55
    ball = .40 * sph
    ix, iy = (X - dx) / (1 - .07 * (dx / 130) ** 2), Y - dy + 16
    d = np.hypot(ix, iy); a = np.arctan2(iy, ix); q = (d - R_PUP) / (R_IRIS - R_PUP)
    warp = a + .035 * np.sin(q * 7 + a * 5)
    fine = fbm(warp, 3); broad = fbm(warp, 9, ((13, 1), (29, .8)))
    spoke = .5 + .5 * np.cos(a * 22 + 1.6 * np.sin(a * 3) + 1.1 * np.sin(a * 5 + 1))
    fib = .30 + .62 * (.72 * spoke + .28 * broad) * (.55 + .45 * ss(.05, .5, q))
    light = .74 + .26 * np.clip(iy / R_IRIS, -1, 1) + .10 * np.clip(ix / R_IRIS, -1, 1)    # brighter opposite the catchlight
    ring = .38 * np.exp(-((q - .17) / .09) ** 2)
    iris = np.clip(fib * light + ring , 0, 1)
    iris *= ss(-.02, .10, q) * (1 - .55 * ss(.62, .90, q))
    iris = np.maximum(iris, .34 * np.exp(-((d - R_IRIS + 4) / 4.5) ** 2))          # limbal ring keeps the outline round
    im = ss(R_IRIS + 2.5, R_IRIS - 1.5, d)
    halo = 1 - .45 * np.exp(-((d - R_IRIS) / 9) ** 2) * (d > R_IRIS)
    ball = ball * halo * (1 - im) + iris * im
    shade = .30 + .70 * ss(2, 46, Y - up_)                   # shadow cast by the lid
    shade *= .55 + .45 * ss(0, 22, lo_ - Y)
    ball = ball * shade
    # one catchlight, on the cornea, drifting less than the iris
    cx, cy = dx * .90 - 30, dy - 50
    hl = ss(1.15, .8, np.hypot((X - cx) / 17, (Y - cy) / 13))
    ball = ball * (1 - hl) + 1.0 * hl
    hl2 = .5 * np.exp(-(np.hypot((X - dx * .92 - 33) / 13, (Y - 30) / 6)) ** 2)
    ball = np.clip(ball + hl2 * im, 0, 1)
    L = L * (1 - open_) + ball * open_
    G = im * open_ * (1 - hl)

    # lid edge: dark lash root with a thin lit rim
    e = Y - up_
    root = np.exp(-(e / 6.5) ** 2) * inside[None, :]
    L = L * (1 - .96 * root)
    return np.clip(L, 0, 1), np.clip(G, 0, 1)

def cells(dx, dy=0, close=0.0):
    L, G = render(dx, dy, close)
    r = lambda A: A.reshape(ROWS, SY, COLS, SX).mean((1, 3))
    l = r(L); return l, np.where(l > 1e-3, r(L * G) / np.maximum(l, 1e-3), 0)

def line(y, x0, x1, thick=0):
    """A curve as one character per column: the glyph follows its height and slope."""
    out = {}
    for c in range(COLS):
        x = (c + .5) * CW - CX
        if not x0 <= x <= x1: continue
        v = np.interp(x, xs, y); sl = (np.interp(x + 3, xs, y) - np.interp(x - 3, xs, y)) / 6
        t = (v + CY) / CH; r = int(t); f = t - r
        ch = ("/" if sl < 0 else "\\") if abs(sl) > 1.7 else "\u00af" if f < .34 else "-" if f < .67 else "_"
        out[r, c] = ch
    return out
