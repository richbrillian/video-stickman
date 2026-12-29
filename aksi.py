# -*- coding: utf-8 -*-
"""Mesin kartun AKSI "Gue & Istri": gerak penuh (kejar-kejaran, kamera hidup), 2 suara edge-tts gratis.
Dipakai bila cerita JSON berisi "mesin": "aksi". Tiap adegan: siapa (gue/istri), teks, shot, kuning (kata kuning)."""
import json, math, os, random, subprocess, sys, tempfile, time, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import musik

W, H, S, FPS, SR = 720, 1280, 2, 24, musik.SR
GY = 850
HERE = os.path.dirname(os.path.abspath(__file__))
OL = "#1d1530"
sin, cos, pi = math.sin, math.cos, math.pi
_f = {}


def font(n):
    if n not in _f:
        _f[n] = ImageFont.truetype(os.path.join(HERE, "font", "Poppins-Bold.ttf"), n)
    return _f[n]


def ease(k):
    k = max(0, min(1, k)); return 1 - (1 - k) ** 3


def acak(i, a=0.0, b=1.0):
    return a + (b - a) * random.Random(int(i) * 7919 + 13).random()


class C:
    def __init__(s, bg="#1b1f4b"):
        s.im = Image.new("RGB", (W * S, H * S), bg); s.d = ImageDraw.Draw(s.im)
        s.cx, s.cy, s.z, s.r, s.sx, s.sy = 360, 640, 1.0, 0.0, 0, 0

    def kam(s, cx=360, cy=640, z=1.0, r=0.0, sx=0, sy=0):
        s.cx, s.cy, s.z, s.r, s.sx, s.sy = cx, cy, z, r, sx, sy

    def p(s, x, y):
        dx, dy = (x - s.cx) * s.z, (y - s.cy) * s.z
        c, q = cos(s.r), sin(s.r)
        return ((dx * c - dy * q + 360 + s.sx) * S, (dx * q + dy * c + 640 + s.sy) * S)

    def poly(s, pts, f, ol=0):
        q = [s.p(*a) for a in pts]
        s.d.polygon(q, fill=f)
        if ol:
            w = max(1, int(ol * s.z * S)); s.d.line(q + [q[0], q[1]], fill=OL, width=w, joint="curve")

    def rect(s, x0, y0, x1, y1, f, ol=0):
        s.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], f, ol)

    def ell(s, x, y, rx, ry, f, ol=0):
        a, b = s.p(x, y); k = s.z * S
        if ol:
            s.d.ellipse((a - (rx + ol) * k, b - (ry + ol) * k, a + (rx + ol) * k, b + (ry + ol) * k), fill=OL)
        s.d.ellipse((a - rx * k, b - ry * k, a + rx * k, b + ry * k), fill=f)

    def garis(s, pts, w, f, ol=4):
        q = [s.p(*a) for a in pts]; k = s.z * S
        for ww, ff in (((w + 2 * ol), OL), (w, f)) if ol else ((w, f),):
            n = max(1, int(ww * k)); s.d.line(q, fill=ff, width=n, joint="curve"); r = n / 2
            for a, b in (q[0], q[-1]):
                s.d.ellipse((a - r, b - r, a + r, b + r), fill=ff)

    def teks(s, x, y, t, n, f="white", st=7, layar=True, rot=0, sk=1.0):
        a, b = (x * S, y * S) if layar else s.p(x, y)
        fo = font(max(8, int(n * S * sk)))
        if rot:
            bb = fo.getbbox(t, stroke_width=st * S); im = Image.new("RGBA", (bb[2] + 60, bb[3] + 60), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((im.width / 2, im.height / 2), t, font=fo, fill=f, stroke_width=st * S, stroke_fill=OL, anchor="mm")
            im = im.rotate(rot, expand=True, resample=Image.BICUBIC); s.im.paste(im, (int(a - im.width / 2), int(b - im.height / 2)), im)
        else:
            s.d.text((a, b), t, font=fo, fill=f, stroke_width=st * S, stroke_fill=OL, anchor="mm")

    def hasil(s):
        return s.im.resize((W, H), Image.BOX)


# ---------------------------------------------------------------- tokoh
def tokoh(c, jenis, x, y, ph=0.0, pose="lari", muka="kaget", ngomong=0.0, sk=1.0, tilt=0.0, d=1, bawa=None, tgn=None):
    istri = jenis == "istri"
    bob = -abs(sin(ph)) * 16 if pose in ("lari", "joget") else sin(ph) * 3
    ct, st = cos(tilt * d), sin(tilt * d)

    def L(a, b):
        a *= d * sk; b = (b + bob) * sk
        return (x + a * ct - b * st, y + a * st + b * ct)

    def F(a, b):
        q = L(a, b); return (q[0], q[1] - bob * sk)
    kulit = "#f2b98c" if not istri else "#f7c8a0"
    baju = "#f0a818" if not istri else "#f2695c"
    cel = "#5a6b8c"

    def anggota(a, b, bend, w, f):
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1
        c.garis([L(*a), L(mx + dy / n * bend, my - dx / n * bend), L(*b)], w * sk, f)
    # kaki
    kaki = []
    for i, o in ((0, 0), (1, pi)):
        if pose == "lari":
            f = (sin(ph + o) * 66, -4 - max(0, cos(ph + o)) * 46 - bob)
        elif pose == "duduk":
            f = (34 + cos(ph + o) * 20, -30 + sin(ph + o) * 20)
        elif pose == "joget":
            f = ((-24, 24)[i], -4 - max(0, sin(ph + o)) * 26 - bob)
        else:
            f = ((-22, 24)[i], -4 - bob)
        kaki.append(f)
    sh_l, sh_r = (-26, -168), (26, -168)
    if tgn:
        h1, h2 = tgn
    elif pose == "lari":
        h1, h2 = (-20 - sin(ph) * 66, -112 - abs(sin(ph)) * 18), (24 + sin(ph) * 66, -112 - abs(sin(ph)) * 18)
    elif pose == "joget":
        h1, h2 = (-72, -205 + sin(ph) * 40), (72, -205 - sin(ph) * 40)
    else:
        h1, h2 = (-44, -100 + sin(ph) * 5), (46, -100 - sin(ph) * 5)
    anggota(sh_l, h1, 14, 19, "#d95a4f" if istri else "#d8920f"); c.ell(*L(*h1), 14 * sk, 14 * sk, kulit, 4 * sk)
    for f in kaki:
        anggota((0 if istri else (-10 if f is kaki[0] else 10), -88), f, -16, 24 if not istri else 18, cel if not istri else "#d95a4f")
        q = L(*f); c.ell(q[0] + 9 * d * sk, q[1] + 2, 22 * sk, 12 * sk, "#e8453c" if not istri else "#8f5bd6", 4 * sk)
    if istri:
        g = sin(ph) * 14
        c.poly([L(-34, -182), L(34, -182), L(62 + g * .5, -40), L(40 - g, -26), L(0, -34 + g * .4), L(-44 - g, -26), L(-62 - g, -44)], baju, 5 * sk)
    else:
        c.poly([L(-34, -184), L(34, -184), L(42, -78), L(-42, -78)], baju, 5 * sk)
    # kepala
    hx, hy = 6, -244
    if istri:
        ek = sin(ph + 1) * 12
        c.poly([L(-60, -250), L(-86 - ek, -168 + ek), L(-30, -150), L(34, -150), L(60, -190), L(62, -250)], "#1fa79a", 5 * sk)
        c.ell(*L(hx - 4, hy - 4), 70 * sk, 70 * sk, "#23b8aa", 5 * sk); c.ell(*L(hx + 8, hy + 4), 50 * sk, 50 * sk, kulit)
    else:
        c.ell(*L(hx, hy), 62 * sk, 60 * sk, kulit, 5 * sk)
        w = sin(ph * .9) * 8
        c.poly([L(-60, -262), L(-52, -300), L(-16 - w, -330), L(-4, -308), L(26 - w, -334), L(34, -304), L(62, -290), L(62, -262), L(20, -282), L(-20, -278)], "#2a2036", 4 * sk)
        c.ell(*L(-52, hy + 4), 13 * sk, 15 * sk, kulit, 4 * sk)
    ex = 14
    kd = (int(ph * 3) % 23) == 0
    for sgn in (-1, 1):
        e = L(ex + sgn * 21, hy - 4); r = 16 if muka in ("kaget", "takut") else 13
        if muka == "senang" or kd:
            c.garis([L(ex + sgn * 21 - 11, hy), L(ex + sgn * 21, hy - 10), L(ex + sgn * 21 + 11, hy)], 5 * sk, OL, 0)
        else:
            c.ell(*e, r * sk, (r + 3) * sk, "white", 3 * sk); q = 3 if muka != "takut" else sin(ph * 5) * 3
            c.ell(e[0] + q * d * sk, e[1] + 2 * sk, 6.5 * sk, 7.5 * sk, OL)
        if muka == "marah":
            c.garis([L(ex + sgn * 36, hy - 30), L(ex + sgn * 8, hy - 18)], 7 * sk, OL, 0)
        elif muka in ("kaget", "takut"):
            c.garis([L(ex + sgn * 32, hy - 30), L(ex + sgn * 12, hy - 36)], 6 * sk, OL, 0)
    m = L(ex, hy + 30); o = 4 + 17 * ngomong
    if muka in ("kaget", "takut"):
        o = max(o, 13)
    if muka == "senang" and ngomong < .1:
        c.garis([L(ex - 17, hy + 24), L(ex, hy + 34), L(ex + 17, hy + 24)], 6 * sk, OL, 0)
    else:
        c.ell(*m, 17 * sk, o * sk, "#7a1f2b", 3 * sk)
        if o > 9: c.ell(m[0], m[1] + o * .45 * sk, 10 * sk, o * .4 * sk, "#ff7d86")
    if muka == "takut":
        for i in range(3):
            k = (ph * .35 + i / 3) % 1; q = L(-50 - k * 60, hy - 30 - k * 40); c.ell(*q, 7 * sk, 9 * sk, "#7fd4ff", 2)
    anggota(sh_r, h2, -14, 19, baju); q = L(*h2); c.ell(*q, 14 * sk, 14 * sk, kulit, 4 * sk)
    if bawa == "martabak": martabak(c, *q, .7 * sk)
    if bawa == "sandal": sandal(c, q[0], q[1] - 20, sin(ph) * .8, 1.0 * sk)


def putar(x, y, r, pts, sk=1):
    return [(x + (a * cos(r) - b * sin(r)) * sk, y + (a * sin(r) + b * cos(r)) * sk) for a, b in pts]


def sandal(c, x, y, r, sk=1):
    el = [(46 * cos(a / 9 * 2 * pi) * (1.05 if a < 3 or a > 7 else .95), 20 * sin(a / 9 * 2 * pi)) for a in range(9)]
    c.poly(putar(x, y, r, el, sk), "#f7f7ff", 5 * sk); q = putar(x, y, r, [(-8, -15), (24, 0), (-8, 15)], sk)
    c.garis(q, 8 * sk, "#2f7bff", 2)


def martabak(c, x, y, sk=1):
    c.poly(putar(x, y, -.2, [(-34, 16), (0, -30), (36, 14)], sk), "#e9a13b", 5 * sk)
    c.poly(putar(x, y, -.2, [(-26, 10), (0, -18), (26, 9)], sk), "#5b3418"); c.ell(x, y + 2, 4 * sk, 4 * sk, "#ffe9a8")


def ayam(c, x, y, ph, sk=1):
    y -= abs(sin(ph)) * 34 * sk; f = sin(ph * 3) * 16
    for a in (-8, 10): c.garis([(x + a * sk, y - 16 * sk), (x + (a + sin(ph * 2 + a) * 12) * sk, y)], 5 * sk, "#f59a23", 2)
    c.ell(x, y - 36 * sk, 36 * sk, 28 * sk, "#fffaf0", 5 * sk); c.poly([(x - 8 * sk, y - 42 * sk), (x - 44 * sk, y - (50 + f) * sk), (x - 14 * sk, y - 24 * sk)], "#e8dcc4", 3)
    c.ell(x + 30 * sk, y - 66 * sk, 19 * sk, 19 * sk, "#fffaf0", 5 * sk); c.ell(x + 28 * sk, y - 88 * sk, 11 * sk, 8 * sk, "#e8453c", 3)
    c.poly([(x + 46 * sk, y - 70 * sk), (x + 66 * sk, y - 62 * sk), (x + 46 * sk, y - 56 * sk)], "#f59a23", 2); c.ell(x + 36 * sk, y - 70 * sk, 4 * sk, 5 * sk, OL)


def debu(c, x, y, t, n=5):
    for i in range(n):
        k = (t * 2.6 + i / n) % 1; c.ell(x - 40 - k * 130, y - 8 - k * 34 - i % 2 * 12, 8 + k * 22, 8 + k * 18, "#cfc6e8" if i % 2 else "#a89cc9")


def garis_cepat(c, t, warna="#ffffff"):
    for i in range(12):
        v = 1500 + acak(i, 0, 900); L_ = acak(i + 50, 90, 240); x = W + 200 - (t * v + acak(i + 9, 0, 1200)) % (W + 500); y = acak(i + 99, 260, 830)
        c.d.line((x * S, y * S, (x + L_) * S, y * S), fill=warna, width=int(acak(i + 4, 2, 6)) * S)


def mobil(c, x, y, t, r=0.0, sk=1.0, m1=0.0, m2=0.0, panik=True, isi=True):
    """Mobil kecil merah, istri menyetir (depan), gue di sebelah (belakang)."""
    P = lambda pts: putar(x, y, r, pts, sk)
    c.poly(P([(-120, -120), (-84, -236), (92, -236), (150, -120)]), "#ff6b5e", 6 * sk)
    c.poly(P([(-104, -122), (-74, -222), (84, -222), (134, -122)]), "#bfe9ff", 4 * sk)
    a = P([(-44, -10)])[0]; b = P([(64, -10)])[0]
    if isi: tokoh(c, "gue", a[0], a[1], t * 13, "duduk", "takut", m1, .66 * sk, r, 1, None, ((-60, -215 + 20 * sin(t * 17)), (54, -225 - 20 * sin(t * 15))))
    if isi: tokoh(c, "istri", b[0], b[1], t * 11, "duduk", "kaget" if panik else "senang", m2, .66 * sk, r, 1, None, ((40, -120), (64, -130 + 14 * sin(t * 14))))
    c.garis(P([(-2, -122), (6, -222)]), 9 * sk, "#e8453c", 3)
    c.poly(P([(-190, -30), (-196, -104), (-120, -126), (150, -126), (214, -104), (222, -30)]), "#e8453c", 6 * sk)
    c.poly(P([(-190, -52), (-192, -72), (218, -72), (220, -52)]), "#ffe9e0")
    for q, w in ((-196, "#ffb13b"), (212, "#fff6c8")): e = P([(q, -92)])[0]; c.ell(*e, 13 * sk, 13 * sk, w, 4 * sk)
    for q in (-108, 130):
        e = P([(q, -30)])[0]; c.ell(*e, 42 * sk, 42 * sk, "#2a2036", 4 * sk); c.ell(*e, 22 * sk, 22 * sk, "#cfc6e8")
        for i in range(2): w = t * 16 + i * pi / 2; c.garis([(e[0] - 20 * sk * cos(w), e[1] - 20 * sk * sin(w)), (e[0] + 20 * sk * cos(w), e[1] + 20 * sk * sin(w))], 5 * sk, "#5a5278", 0)
    e = P([(20, -98)])[0]; c.poly(putar(e[0], e[1], r, [(-34, -13), (34, -13), (34, 13), (-34, 13)], sk), "#ffe14d", 3 * sk)


def kecoa(c, x, y, t, sk=1.0, r=0.0):
    w = abs(sin(t * 40)); P = lambda pts: putar(x, y, r, pts, sk)
    for q in (-1, 1): c.poly(P([(-6, -10), (-60, -58 * w - 14 + q * 6), (-84, -30 * w - 6), (-30, 2)]), "#e8c38a", 3 * sk)
    for i in range(3):
        for q in (-1, 1): c.garis(P([(-26 + i * 24, 10), (-34 + i * 24 + 8 * sin(t * 30 + i), 40), (-44 + i * 24, 50 + 6 * sin(t * 26 + i * 2))]), 5 * sk, "#4a2314", 0)
    c.ell(x, y, 58 * sk, 27 * sk, "#8a4a24", 5 * sk); e = P([(52, -8)])[0]; c.ell(*e, 24 * sk, 21 * sk, "#6b3518", 5 * sk)
    for q in (-20, 4): c.garis(P([(62, -22), (92, -52 + q), (118, -58 + q * 2 + 10 * sin(t * 20))]), 4 * sk, "#4a2314", 0)
    for q in (48, 66): e = P([(q, -14)])[0]; c.ell(*e, 8 * sk, 9 * sk, "white", 2 * sk); c.ell(e[0] + 2, e[1], 3.5 * sk, 4 * sk, OL)


# ---------------------------------------------------------------- latar
def langit(c, off, senja=False):
    a, b = ((24, 26, 78), (94, 62, 140)) if not senja else ((255, 120, 90), (255, 205, 120))
    for i in range(16):
        k = i / 15; c.rect(-600, -300 + i * 80, 1400, -218 + i * 80, tuple(int(a[j] + (b[j] - a[j]) * k) for j in range(3)))
    for i in range(26): c.ell(acak(i, -100, 850), acak(i + 40, 60, 430), 3 + 2 * sin(off * .02 + i), 3 + 2 * sin(off * .02 + i), "#fff6c8")
    c.ell(560 - off * .01, 330, 60, 60, "#fff1b5"); c.ell(584 - off * .01, 316, 50, 50, (50, 38, 96))


def gang(c, off, tenda=False):
    langit(c, off)
    n0 = int(off * .35 // 190)
    for i in range(n0 - 2, n0 + 7):
        x = i * 190 - off * .35; h = acak(i, 190, 360); c.rect(x, GY - 90 - h, x + 170, GY, "#332a66")
        for j in range(3):
            if acak(i * 5 + j) > .35: c.rect(x + 24 + j % 2 * 70, GY - 60 - h + j * 62, x + 64 + j % 2 * 70, GY - 24 - h + j * 62, "#ffd46b")
    n0 = int(off // 360); warna = ["#e07a5f", "#3d9a8b", "#e0a93b", "#7b6fd6", "#d65a8a"]
    for i in range(n0 - 2, n0 + 5):
        x = i * 360 - off; w = warna[i % 5]
        c.rect(x, GY - 260, x + 290, GY - 20, w, 5); c.poly([(x - 26, GY - 255), (x + 145, GY - 360), (x + 316, GY - 255)], "#8c3b3b", 5)
        c.rect(x + 30, GY - 190, x + 110, GY - 100, "#ffe08a", 5); c.garis([(x + 70, GY - 190), (x + 70, GY - 100)], 5, OL, 0); c.rect(x + 170, GY - 180, x + 245, GY - 20, "#5b3a2a", 5)
        c.ell(x + 228, GY - 95, 6, 6, "#ffd46b"); c.garis([(x + 326, GY - 10), (x + 326, GY - 380), (x + 360, GY - 390)], 9, "#4a4468", 3); c.ell(x + 366, GY - 384, 20, 14, "#fff3b0", 4)
    c.rect(-800, GY - 22, 1600, GY + 700, "#4b4570"); c.rect(-800, GY - 22, 1600, GY - 4, "#8a80b5")
    n0 = int(off // 170)
    for i in range(n0 - 4, n0 + 10): c.rect(i * 170 - off, GY + 96, i * 170 + 90 - off, GY + 112, "#f3e9a0")
    if tenda:
        n0 = int(off * 1.15 // 620)
        for i in range(n0 - 1, n0 + 3):
            x = i * 620 - off * 1.15 + 100
            for j in range(6): c.poly([(x + j * 60, GY - 330), (x + 60 + j * 60, GY - 330), (x + 60 + j * 60, GY - 270), (x + 30 + j * 60, GY - 240), (x + j * 60, GY - 270)], ("#ff5f7a", "#fff3e0")[j % 2], 4)
            for q in (0, 360): c.garis([(x + q, GY - 20), (x + q, GY - 330)], 9, "#d9b26b", 3)
            for j in range(5): c.ell(x + 30 + j * 74, GY - 222 + 8 * sin(off * .03 + j), 9, 9, ("#ffe14d", "#6fe3ff")[(j + int(off / 60)) % 2], 3)


def rumah(c, off):
    c.rect(-800, -300, 1600, GY, "#f6d9a6"); n0 = int(off // 90)
    for i in range(n0 - 3, n0 + 14): c.rect(i * 90 - off, -300, i * 90 + 40 - off, GY - 40, "#f2cd90")
    n0 = int(off // 420)
    for i in range(n0 - 2, n0 + 4):
        x = i * 420 - off
        c.rect(x, GY - 400, x + 120, GY - 300, "#8c5a3b", 5); c.rect(x + 14, GY - 386, x + 106, GY - 314, ("#7fd4ff", "#ffb3c7", "#b7e39a")[i % 3]); c.ell(x + 60, GY - 345, 18, 18, "#fff1b5")
        c.rect(x + 180, GY - 370, x + 320, GY - 40, "#a9643f", 6); c.ell(x + 300, GY - 200, 9, 9, "#ffd46b", 3)
        c.poly([(x + 350, GY - 40), (x + 400, GY - 40), (x + 392, GY - 96), (x + 358, GY - 96)], "#d65a4a", 4)
        for a in (-26, 0, 26): c.ell(x + 375 + a, GY - 130 - (26 - abs(a)), 22, 36, "#3fae6a", 4)
    c.rect(-800, GY - 44, 1600, GY + 700, "#b5714a"); c.rect(-800, GY - 44, 1600, GY - 22, "#7a4430")
    n0 = int(off // 150)
    for i in range(n0 - 4, n0 + 10): c.poly([(i * 150 - off, GY - 20), (i * 150 + 8 - off, GY - 20), (i * 150 - 70 - off, GY + 700), (i * 150 - 86 - off, GY + 700)], "#9c5c3b")


def dapur(c, t):
    c.rect(-800, -300, 1600, GY, "#2f6f7e")
    for i in range(-3, 14):
        for j in range(5): c.rect(i * 80, 500 + j * 62, i * 80 + 74, 556 + j * 62, "#3c8494")
    c.rect(40, 330, 210, 500, "#16224f", 7); c.ell(150, 390, 30, 30, "#fff1b5"); c.garis([(125, 330), (125, 500)], 6, "#e8dcc4", 2)
    c.rect(500, 380, 700, GY - 10, "#e9eef7", 7); c.garis([(500, 560), (700, 560)], 5, OL, 0); c.garis([(520, 440), (520, 520)], 9, "#9aa6bd", 2)
    c.poly([(505, 386), (440, 330), (440, GY + 30), (505, GY - 14)], "#cfd8ea", 6)
    c.rect(-800, GY - 14, 1600, GY + 700, "#25505c")
    for i in range(-8, 14): c.poly([(i * 120, GY - 14), (i * 120 + 6, GY - 14), (i * 170 - 220, GY + 700), (i * 170 - 240, GY + 700)], "#1d434e")
    l = 200 + 14 * sin(t * 2); c.garis([(360, 200), (360 + (l - 200), 290)], 6, OL, 0); c.poly([(330 + l - 200, 290), (390 + l - 200, 290), (420 + l - 200, 330), (300 + l - 200, 330)], "#ffcf4a", 5)


def gerobak(c, x, y, t):
    c.rect(x - 130, y - 190, x + 130, y - 40, "#ffcf4a", 6); c.rect(x - 130, y - 190, x + 130, y - 160, "#e8453c", 5)
    for a in (-120, 116): c.garis([(x + a, y - 190), (x + a, y - 390)], 10, "#a9643f", 3)
    for j in range(6): c.poly([(x - 156 + j * 52, y - 440), (x - 104 + j * 52, y - 440), (x - 104 + j * 52, y - 385), (x - 130 + j * 52, y - 366), (x - 156 + j * 52, y - 385)], ("#e8453c", "#fff3e0")[j % 2], 4)
    for a in (-70, 70): c.ell(x + a, y - 26, 34, 34, "#3a3350", 5); c.ell(x + a, y - 26, 12, 12, "#cfc6e8")
    c.teks(x, y - 110, "MARTABAK", 36 * c.z, "#e8453c", 0, layar=False)
    c.ell(x - 30, y - 196, 62, 14, "#3a3350", 4); c.ell(x - 30, y - 200, 48, 9, "#f5b94a")
    for i in range(5):
        k = (t * .8 + i / 5) % 1; c.ell(x - 40 + i * 12 + sin(t * 3 + i) * 14, y - 215 - k * 150, 10 + k * 20, 8 + k * 18, "#efe9ff" if k < .7 else "#cbbfe8")


def sepeda(c, x, y, ph, sk=1):
    for a in (-52, 52):
        c.ell(x + a * sk, y - 32 * sk, 32 * sk, 32 * sk, "#2a2036", 3); c.ell(x + a * sk, y - 32 * sk, 23 * sk, 23 * sk, "#b9c4e6")
        for i in range(3):
            q = ph + i * pi / 3; c.garis([(x + (a - 22 * cos(q)) * sk, y - (32 - 22 * sin(q)) * sk), (x + (a + 22 * cos(q)) * sk, y - (32 + 22 * sin(q)) * sk)], 3 * sk, "#5a5278", 0)
    c.garis([(x - 52 * sk, y - 32 * sk), (x - 14 * sk, y - 78 * sk), (x + 38 * sk, y - 78 * sk), (x + 52 * sk, y - 32 * sk)], 9 * sk, "#ff5fa2", 3); c.garis([(x - 14 * sk, y - 78 * sk), (x, y - 34 * sk), (x + 38 * sk, y - 78 * sk), (x + 32 * sk, y - 116 * sk), (x + 54 * sk, y - 120 * sk)], 8 * sk, "#ff5fa2", 3)


def odong(c, x, y, t):
    y -= abs(sin(t * 9)) * 7
    c.rect(x - 160, y - 130, x + 170, y - 30, "#7b5bff", 6); c.poly([(x + 100, y - 130), (x + 200, y - 130), (x + 214, y - 30), (x + 100, y - 30)], "#ff5f7a", 6)
    for a in (-150, 150): c.garis([(x + a, y - 130), (x + a, y - 360)], 9, "#ffe14d", 3)
    c.poly([(x - 184, y - 350), (x + 184, y - 350), (x + 140, y - 410), (x - 140, y - 410)], "#23b8aa", 6)
    for i in range(9): c.ell(x - 168 + i * 42, y - 346, 11, 11, ("#ffe14d", "#ff5f7a", "#6fe3ff")[(i + int(t * 10)) % 3], 3)
    c.ell(x + 196, y - 86, 15, 15, "#fff6c8", 4); c.poly([(x + 210, y - 96), (x + 460, y - 150), (x + 460, y - 10), (x + 210, y - 76)], "#8f86c4")
    for a in (-95, 95):
        c.ell(x + a, y - 22, 34, 34, "#2a2036", 4); q = t * 12; c.garis([(x + a - 20 * cos(q), y - 22 - 20 * sin(q)), (x + a + 20 * cos(q), y - 22 + 20 * sin(q))], 6, "#cfc6e8", 0)


# ---------------------------------------------------------------- shot
SIAPA = ["gue"]


def shot(nama, t, d, m):
    c = C(); v = 760; k = min(t / d, 1); g = sin(t * 47) * 3
    masuk = (1 - ease(t / .28)) * 420
    if nama == "makan":
        c.kam(360 - masuk * .2, 690, 1.12 + .28 * ease(k) + .02 * sin(t * 11), .03 * sin(t * 1.7)); dapur(c, t)
        q = t * 7; b = max(0, sin(q)); tokoh(c, "gue", 330, GY + 20, t * 7, "diam", "senang" if b > .6 else "kaget", b, 1.25, .06 * sin(q), 1, "martabak", ((-50, -120), (64 - 34 * b, -150 - 52 * b)))
        for i in range(9):
            u = (t * 1.5 + i / 9) % 1; c.ell(390 + acak(i, -90, 110) * u, 560 + 300 * u * u - 90 * u, 6, 6, "#e9a13b", 2)
    elif nama == "ketahuan":
        z = 1.0 + .75 * ease(t / .35); hit = max(0, 1 - t / .5)
        c.kam(300, 640, z, .06 * sin(t * 30) * hit, sin(t * 60) * 22 * hit, sin(t * 53) * 16 * hit); dapur(c, t)
        for i in range(18):
            a = i / 18 * 2 * pi + t * .8; c.poly([(300 + 170 * cos(a), 620 + 170 * sin(a)), (300 + 1000 * cos(a - .06), 620 + 1000 * sin(a - .06)), (300 + 1000 * cos(a + .06), 620 + 1000 * sin(a + .06))], "#ff5f5f" if i % 2 else "#ffb13b")
        tokoh(c, "istri", 300, GY + 20 + g, t * 9, "diam", "marah", m, 1.3, .05 * sin(t * 9), 1, "sandal", ((-70, -130), (76, -215 + 22 * sin(t * 14))))
    elif nama in ("lari_rumah", "lari_gang", "sandal"):
        off = t * v + 300; r = .035 * sin(t * 5)
        slow = nama == "sandal"
        if slow: off = 300 + t * v * .55
        c.kam(360, 660 + 10 * sin(t * 12), (1.02 + .1 * sin(t * 2.1)) if not slow else 1.15 + .25 * ease(k), r, -masuk, 0)
        (rumah if nama == "lari_rumah" else lambda c, o: gang(c, o, nama == "lari_gang"))(c, off)
        maju = 70 * sin(t * 2.4) - (70 if slow else 0)
        lompat = 0
        if nama == "lari_gang":
            for i in range(3):
                ax = 1300 + i * 430 - (t * v * 1.05) % 1290
                ayam(c, ax, GY + 16, t * 9 + i * 2, 1.05)
                if abs(ax - 500 - maju) < 150: lompat = 120 * cos((ax - 500 - maju) / 150 * pi / 2)
        nunduk = .55 * math.exp(-((k - .5) / .16) ** 2) if slow else 0
        debu(c, 480 + maju, GY + 14, t); tokoh(c, "gue", 500 + maju, GY + 10 - lompat, t * 17, "lari", "takut", m if not slow else .3, .98 - .25 * nunduk, .16 + nunduk)
        debu(c, 170, GY + 20, t + .3); tokoh(c, "istri", 190 - maju * .5, GY + 16, t * 18, "lari", "marah", .5 + .5 * sin(t * 13), 1.02, .2, 1, None if slow and k > .22 else "sandal")
        if slow and k > .22:
            u = (k - .22) / .78; sandal(c, 230 + 900 * u, 560 - 90 * sin(u * pi), t * 16, 1.5)
            if .3 < u < .75: c.teks(470, 330, "WUSSS!", 78, "#6fe3ff", 9, rot=8 + 5 * sin(t * 30))
        garis_cepat(c, t, "#fff3d6" if nama == "lari_rumah" else "#bfb4ff")
        if nama == "lari_rumah" and k < .45: c.teks(230, 330, "KABUUUR!", 84, "#ffe14d", 9, rot=7 + 4 * sin(t * 28))
    elif nama == "sepeda":
        off = t * 620 + 900; by = 60 * sin(t * 3.4); c.kam(360, 640 + by * .4, 1.15 + .08 * sin(t * 2), .10 * cos(t * 3.4), masuk, 0); gang(c, off)
        x = 370 + 60 * sin(t * 1.9); y = GY + 20 - abs(sin(t * 6.8)) * 34; debu(c, x - 60, GY + 16, t, 6); sepeda(c, x, y, t * 16, 1.15)
        tokoh(c, "gue", x - 14, y - 46, t * 15, "duduk", "takut", m, 1.0, .12 + .06 * sin(t * 9), 1, None, ((40, -98), (62, -96))); garis_cepat(c, t, "#bfb4ff")
        if int(t * 5) % 2: c.teks(530, 350, "KRING!", 70, "#ff9ad1", 8, rot=-10)
    elif nama == "odong":
        off = t * 700 + 2000; c.kam(330, 650, 1.0 + .22 * ease(k), .04 * sin(t * 4), -masuk, 6 * sin(t * 22)); gang(c, off)
        x = 280 + 40 * sin(t * 2); tokoh(c, "istri", x - 10, GY - 66, t * 10, "duduk", "senang" if m < .1 else "marah", m, .98, .06 * sin(t * 10), 1, "sandal", ((-50, -130), (80, -200 + 34 * sin(t * 12)))); odong(c, x, GY + 24, t)
        for i in range(5):
            u = (t * .7 + i / 5) % 1; c.teks(x - 120 + i * 70 + 24 * sin(t * 4 + i), 430 - u * 190, ("♪", "♫")[i % 2], 1, layar=True) if False else c.ell(x - 120 + i * 70 + 24 * sin(t * 4 + i), 440 - u * 170, 9, 9, ("#ffe14d", "#ff9ad1", "#6fe3ff")[i % 3], 3)
        garis_cepat(c, t, "#bfb4ff")
    elif nama == "rem":
        s = ease(t / .7); c.kam(360, 640, 1.0 + .06 * sin(t * 2.4), -.08 * (1 - s) + .012 * sin(t * 3), sin(t * 50) * 14 * max(0, 1 - t / .8), 0); gang(c, 2300 + 700 * s); gerobak(c, 540, GY + 10, t)
        x = -80 + 330 * s; debu(c, x, GY + 14, t, 7); tokoh(c, "gue", x, GY + 16, t * 11, "diam", "takut", m, 1.05, -.28 * (1 - s) + .1 * sin(t * 8), 1, None, ((-54, -92), (58, -92 + 10 * sin(t * 9))))
        if t < .9: c.teks(250, 340, "CIIIIT!", 84, "#ffe14d", 9, rot=-8 + 5 * sin(t * 30))
    elif nama == "pesan":
        c.kam(330, 640, 1.22 - .14 * ease(k), .015 * sin(t * 3), 0, 0); gang(c, 3000 + 14 * sin(t)); gerobak(c, 560, GY + 10, t)
        x = 330 - 60 * (1 - ease(t / .3)); tokoh(c, "gue", 90, GY + 16, t * 5, "diam", "kaget", 0, 1.0, .05 * sin(t * 4)); tokoh(c, "istri", x, GY + 18 - abs(sin(t * 6)) * 12, t * 8, "diam", "senang" if m < .1 else "kaget", m, 1.08, .07 * sin(t * 6), 1, None, ((-60, -120), (74, -190 + 16 * sin(t * 9))))
    elif nama.startswith("mobil"):
        mode = nama.split("_")[1]; r = 0; x, y = 350, GY + 40; off = t * 900 + 700; me = "istri" == SIAPA[0]
        m1, m2 = (0, m) if me else (m, 0)
        if mode == "diam":
            off = 700; c.kam(380, 690, 1.12 + .16 * ease(k), .015 * sin(t * 3), sin(t * 60) * 3, sin(t * 47) * 3); y += sin(t * 40) * 3
        elif mode == "loncat":
            u = abs(sin(t * 5)); y -= 130 * u; r = -.22 * cos(t * 5); c.kam(360, 640 - 40 * u, 1.05, .05 * sin(t * 5), -masuk, 14 * (1 - u) * sin(t * 60))
        elif mode == "ayam":
            y -= abs(sin(t * 8)) * 16; r = .05 * sin(t * 8); x = 250 + 40 * sin(t * 2); c.kam(360, 650, 1.0 + .06 * sin(t * 3), .05 * sin(t * 3.3), masuk, 0)
        elif mode == "goyang":
            y -= abs(sin(t * 9)) * 12; r = .09 * sin(t * 6); x += 110 * sin(t * 3); c.kam(x + 20, 640, 1.25 + .2 * ease(k), .08 * sin(t * 4), sin(t * 50) * 6, 0)
        elif mode == "muter":
            r = ease(k) * 6 * pi; y -= 170 * sin(min(1, k) * pi) + 60; c.kam(360, 600, 1.0 - .08 * sin(k * pi), .12 * sin(t * 7), 0, 0)
        elif mode == "parkir":
            s = ease(t / .6); off = 1500 + 600 * s; x = -260 + 620 * s; r = .10 * (1 - s); c.kam(360, 660, 1.04 + .05 * ease(k), 0, sin(t * 50) * 14 * max(0, 1 - t / .7), 0)
        gang(c, off, mode == "ayam")
        if mode == "parkir":
            for q in (70, 640): c.garis([(q, GY + 120), (q + 30, GY - 6)], 12, "#ffffff", 0)
            for q in (30, 690): c.poly([(q - 26, GY + 60), (q, GY - 20), (q + 26, GY + 60)], "#ff8a3b", 5)
        if mode == "ayam":
            for i in range(4):
                ax = 1250 - (t * 900 + i * 330) % 1320; dk = max(0, 1 - abs(ax - 520) / 300); ayam(c, ax, GY + 40 - dk * 360, t * 12 + i * 2, 1.15)
                for j in range(4): q = (t * 2 + j / 4 + i * .1) % 1; c.ell(ax - q * 90 + j * 14, GY - 60 - dk * 300 + q * 120, 8, 4, "#fffaf0", 2)
        if mode not in ("diam", "muter"): debu(c, x - 150, GY + 34, t, 7)
        mobil(c, x, y, t if mode not in ("diam",) else 0 * t, r, 1.12, m1, m2, mode not in ("diam", "parkir"))
        if mode not in ("diam", "parkir"): garis_cepat(c, t, "#bfb4ff")
        w = {"loncat": ("JLEB!", "#ffe14d"), "goyang": ("AAAAA!", "#ff9ad1"), "muter": ("WIIIING!", "#6fe3ff"), "parkir": ("CIIIT!", "#ffe14d")}.get(mode)
        if w and t < 1.1: c.teks(360, 330, w[0], 88, w[1], 9, rot=7 * sin(t * 26))
    elif nama == "panik":
        hit = max(0, 1 - t / .5); c.kam(330, 650, 1.1 + .5 * ease(t / .35), .05 * sin(t * 26) * hit, sin(t * 60) * 20 * hit, 0); rumah(c, 200)
        tokoh(c, "istri", 330, GY + 20 - abs(sin(t * 9)) * 60, t * 14, "joget", "takut", m, 1.25, .08 * sin(t * 16)); kecoa(c, 590 + 26 * sin(t * 5), GY + 10, t, .8, 0)
    elif nama == "jagoan":
        c.kam(350, 660, 1.0 + .35 * ease(k), -.03 * sin(t * 2), 0, 0); rumah(c, 420 + 30 * t)
        for i in range(14): a = i / 14 * 2 * pi + t * .7; c.poly([(330 + 210 * cos(a), 650 + 210 * sin(a)), (330 + 900 * cos(a - .07), 650 + 900 * sin(a - .07)), (330 + 900 * cos(a + .07), 650 + 900 * sin(a + .07))], "#ffe9a8")
        tokoh(c, "istri", 120, GY + 16, t * 12, "diam", "takut", 0, .95, .1 * sin(t * 14)); tokoh(c, "gue", 350, GY + 20 + 60 * (1 - ease(t / .3)), t * 4, "diam", "senang" if m < .1 else "marah", m, 1.3, .03 * sin(t * 6), 1, "sandal", ((-62, -120), (70, -270 + 10 * sin(t * 8))))
    elif nama == "terbang":
        c.kam(360, 640, 1.0 + .1 * sin(t * 3), .1 * sin(t * 4), 0, 0); rumah(c, 600 + 200 * t); a = t * 5.5
        x, y = 380 + 210 * cos(a), 560 + 120 * sin(a * 2); tokoh(c, "gue", 330, GY + 24, t * 14, "diam", "takut", m, 1.15, .12 * sin(t * 13), 1 if x > 330 else -1, None, ((-70, -230 + 20 * sin(t * 20)), (72, -230 - 20 * sin(t * 20))))
        for i in range(8): c.ell(380 + 210 * cos(a - i * .14), 560 + 120 * sin((a - i * .14) * 2) + 10, 10 - i, 10 - i, "#fff3d6")
        kecoa(c, x, y, t, 1.5 + .5 * sin(a), .5 * cos(a * 2)); c.teks(360, 320, "NGEEEENG!", 82, "#ffe14d", 9, rot=8 * sin(t * 24))
    elif nama.startswith("dikejar"):
        off = t * v + 500; c.kam(360, 655 + 10 * sin(t * 12), 1.02 + .1 * sin(t * 2.3), .045 * sin(t * 4.4), -masuk, 0); lu = nama == "dikejar_gang"; (gang if lu else rumah)(c, off)
        j = 50 * sin(t * 2.2)
        if lu:
            for i in range(3): ayam(c, 610 - i * 30 + 40 * sin(t * 3 + i), GY + 60 + i * 22, t * 13 + i, .9)
        debu(c, 300, GY + 14, t); tokoh(c, "istri", 330 + j, GY + 12, t * 18, "lari", "takut", m if SIAPA[0] == "istri" else .6, .98, .2); tokoh(c, "gue", 540 - j * .6, GY + 16, t * 17, "lari", "takut", m if SIAPA[0] == "gue" else .6, .98, .2)
        kecoa(c, 120 + 50 * sin(t * 3), 600 + 70 * sin(t * 6), t, 1.5, .15 * sin(t * 8)); garis_cepat(c, t, "#bfb4ff" if lu else "#fff3d6")
    elif nama == "ayam_hero":
        c.kam(400, 620, 1.05 + .3 * ease(t / .5), .05 * sin(t * 5), 0, 0); gang(c, 900 + 60 * t); u = min(1, t / .55); h = sin(u * pi * .62)
        ax, ay = 40 + 330 * ease(u), GY + 40 - 330 * h + (180 * ease((t - .7) / .4) if t > .7 else 0)
        for i in range(16): a = i / 16 * 2 * pi + t; c.poly([(430 + 130 * cos(a), 560 + 130 * sin(a)), (430 + 900 * cos(a - .05), 560 + 900 * sin(a - .05)), (430 + 900 * cos(a + .05), 560 + 900 * sin(a + .05))], "#ffb13b" if i % 2 else "#ff5f7a")
        ayam(c, ax, ay + 60, t * 10, 2.5)
        if t < .55: kecoa(c, 520, 560 + 20 * sin(t * 20), t, 1.4)
        else:
            c.teks(420, 330, "HAP!", 130, "#ffe14d", 10, rot=6 * sin(t * 26))
            for i in range(10): a = i / 10 * 2 * pi; q = (t - .55) * 420; c.ell(500 + cos(a) * q, 570 + sin(a) * q + 200 * (t - .55) ** 2, 9, 9, "#8a4a24", 3)
    elif nama == "satpam":
        c.kam(360, 650, 1.05 + .06 * abs(sin(t * 6)), .035 * sin(t * 3), 0, 0); gang(c, 1200 + 90 * t, True)
        tokoh(c, "gue", 150, GY + 34, t * 10, "joget", "senang", m, 1.0, .14 * sin(t * 5)); tokoh(c, "istri", 575, GY + 34, t * 10 + 1, "joget", "senang", 0, 1.0, -.14 * sin(t * 5), -1); ayam(c, 350, GY + 40, t * 9, 2.2)
        hy = GY + 40 - abs(sin(t * 9)) * 75 - 212; c.poly([(372, hy + 14), (458, hy + 14), (450, hy - 22), (380, hy - 22)], "#23366b", 5); c.poly([(440, hy + 14), (490, hy + 20), (440, hy + 24)], "#16224f", 4); c.ell(414, hy - 4, 9, 9, "#ffe14d", 2)
    else:  # joget
        c.kam(360, 650, 1.05 + .07 * abs(sin(t * 6)), .04 * sin(t * 3), 0, 0); gang(c, 3000 + 120 * t, True); mb = "martabak" if nama == "joget" else None
        gerobak(c, 360, GY - 40, t) if mb else mobil(c, 360, GY - 50, 0, 0, .9, 0, 0, False, False)
        tokoh(c, "gue", 190, GY + 40, t * 10, "joget", "senang", m, 1.05, .16 * sin(t * 5), 1, mb); tokoh(c, "istri", 535, GY + 40, t * 10 + 1.2, "joget", "senang", 0, 1.05, -.16 * sin(t * 5), -1, mb)
        for i in range(34):
            u = (t * acak(i, .35, .7) + acak(i + 7)) % 1; x = acak(i + 70, 0, W) + 40 * sin(t * 3 + i); y = -20 + u * 1000; q = putar(x, y, t * 6 + i, [(-9, -5), (9, -5), (9, 5), (-9, 5)]); c.d.polygon([(a * S, b * S) for a, b in q], fill=("#ffe14d", "#ff5f7a", "#6fe3ff", "#7dff9a")[i % 4])
    return c


# ---------------------------------------------------------------- suara
def tts(teks, siapa, wav, tmp, i, emo=(0, 0)):
    voice = "id-ID-GadisNeural" if siapa == "istri" else "id-ID-ArdiNeural"
    mp3 = os.path.join(tmp, f"a{i}.mp3"); ok = False
    if os.environ.get("TTS_PALSU") != "1":
        for ke in range(6):
            if ke: time.sleep(10 * ke)  # layanan suara kadang gangguan sesaat
            r = subprocess.run([sys.executable, "-m", "edge_tts", "--voice", voice, f"--rate={8 + emo[0]:+d}%", f"--pitch={emo[1]:+d}Hz", "--text", teks, "--write-media", mp3], capture_output=True, text=True)
            ok = r.returncode == 0 and os.path.exists(mp3) and os.path.getsize(mp3) > 1000
            if ok: break
        if not ok: raise RuntimeError("Suara edge-tts gagal: " + r.stderr[-300:])
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-af", "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse", "-ar", str(SR), "-ac", "1", wav], check=True)
        with wave.open(wav) as w: return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    n = int(max(1.2, len(teks.split()) * .34) * SR); return (np.sin(np.arange(n) / SR * 25) * .01).astype(np.float32)


def sfx(nama):
    r = np.random.default_rng(3)
    if nama == "wus":
        n = int(.45 * SR); x = np.arange(n) / n; s = np.convolve(r.standard_normal(n), np.ones(24) / 24, "same") * np.sin(x * pi) ** 2 * 1.4
    elif nama == "bruk":
        n = int(.5 * SR); t = np.arange(n) / SR; s = np.sin(2 * pi * (120 - 90 * t) * t) * np.exp(-t * 9) * .9 + r.standard_normal(n) * np.exp(-t * 30) * .3
    elif nama == "cit":
        n = int(.55 * SR); t = np.arange(n) / SR; s = np.sin(2 * pi * (1500 * t + 260 * t * t) + 3 * np.sin(2 * pi * 38 * t)) * np.exp(-t * 3) * .28
    elif nama == "kring":
        n = int(.7 * SR); t = np.arange(n) / SR; s = (np.sin(2 * pi * 2100 * t) + np.sin(2 * pi * 2650 * t)) * (np.sin(2 * pi * 18 * t) > 0) * np.exp(-t * 4) * .2
    else:
        n = int(.6 * SR); t = np.arange(n) / SR; s = sum(np.sin(2 * pi * f * t) * (t > i * .09) * np.exp(-np.maximum(t - i * .09, 0) * 7) for i, f in enumerate((660, 880, 1320))) * .22
    return s.astype(np.float32)


def takarir(c, teks, t, dur, kuning):
    g = [[]]
    for w in teks.split():
        if g[-1] and (len(g[-1]) >= 3 or len(" ".join(g[-1] + [w])) > 19): g.append([])
        g[-1].append(w)
    bobot = [sum(len(w) + 2 for w in x) for x in g]; tot = sum(bobot); a = 0
    for x, b in zip(g, bobot):
        z = a + b / tot * dur
        if a <= t < z or (x is g[-1] and t >= a):
            k = ease((t - a) / .12); n = int(58 * (.7 + .3 * k)); f = font(n * S)
            while f.getlength(" ".join(x)) > 640 * S: n -= 3; f = font(n * S)
            xx = 360 - f.getlength(" ".join(x)) / S / 2
            for w in x:
                c.d.text((xx * S, 1000 * S), w, font=f, fill="#ffe14d" if w.strip(".,!?").lower() in kuning else "white", stroke_width=8 * S, stroke_fill=OL, anchor="lm"); xx += f.getlength(w + " ") / S
            return
        a = z


def render(path, out):
    ce = json.load(open(path, encoding="utf-8")); ad = ce["adegan"]
    with tempfile.TemporaryDirectory() as tmp:
        su = [tts(a["teks"], a.get("siapa", "gue"), os.path.join(tmp, f"{i}.wav"), tmp, i, a.get("emosi", (0, 0))) for i, a in enumerate(ad)]
        durs = [len(s) / SR + a.get("jeda", .18) + .06 for s, a in zip(su, ad)]; tot = sum(durs)
        mix = np.zeros(int((tot + 1) * SR), np.float32); pos = 0; env = []
        for s, d, a in zip(su, durs, ad):
            i = int((pos + .06) * SR); mix[i:i + len(s)] += s / max(.05, np.abs(s).max()) * .85
            for nm in a.get("sfx", []):
                q = sfx(nm); j = int((pos + (.3 * d if nm == "wus" and a["shot"] == "sandal" else 0)) * SR); mix[j:j + len(q)] += q[:len(mix) - j] * .55
            e = np.abs(s); w = SR // FPS; env.append([min(1, float(e[n:n + w].mean()) * 7 / max(.2, e.max())) for n in range(0, len(e), w)]); pos += d
        mu = musik.buat(ce.get("musik", "ceria"), tot + 1); n = min(len(mu), len(mix)); mix[:n] += mu[:n] * .13; mix /= max(1, np.abs(mix).max() / .95)
        wav = os.path.join(tmp, "m.wav")
        with wave.open(wav, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav, "-vf", "scale=1080:1920:flags=lanczos", "-c:v", "libx264", "-preset", "veryfast", "-b:v", ce.get("bitrate", "750k"), "-maxrate", "1400k", "-bufsize", "3M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-t", f"{tot:.2f}", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
        T = 0; sudah = 0
        for a, d, e in zip(ad, durs, env):
            T += d; nf = int(round(T * FPS)) - sudah; sudah += nf
            for f in range(nf): ff.stdin.write(bingkai(ce, a, f / FPS, d, e, a is ad[0]).tobytes())
        ff.stdin.close(); ff.wait()
    print(f"selesai {out} ({tot:.1f} dtk)")


def bingkai(ce, a, t, d, e, awal):
    i = int((t - .06) * FPS); m = e[i] if 0 <= i < len(e) else 0
    SIAPA[0] = a.get("siapa", "gue")
    c = shot(a["shot"], t, d, m)
    if awal:
        for j, b in enumerate(ce["judul_layar"]): c.teks(360, 190 + j * 84, b, (50, 74)[j], ("white", "#ffe14d")[j], 9, sk=ease((t + .15) / .25))
    takarir(c, a["teks"], max(0, t - .06), d - .24, [k.lower() for k in a.get("kuning", [])])
    return c.hasil()


if __name__ == "__main__":
    if sys.argv[2:3] == ["--still"]:  # python aksi.py cerita.json --still out.jpg
        ce = json.load(open(sys.argv[1], encoding="utf-8")); ims = []
        for a in ce["adegan"]:
            for k in (.3, .7): ims.append(bingkai(ce, a, 2.2 * k, 2.2, [.6] * 60, a is ce["adegan"][0]).resize((270, 480)))
        n = (len(ims) + 1) // 2; sh = Image.new("RGB", (270 * n, 960))
        for i, im in enumerate(ims): sh.paste(im, (i % n * 270, i // n * 480))
        sh.save(sys.argv[3 + 0])
    else: render(sys.argv[1], sys.argv[2])
