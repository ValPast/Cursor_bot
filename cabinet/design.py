#!/usr/bin/env python3
"""Printer cabinet: single source of dimensions (inches). Writes parts.csv, cabinet.pdf, front.png."""
import csv, json, sys
from collections import Counter
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle as R
from matplotlib.backends.backend_pdf import PdfPages

WALL_W, WALL_H = 101, 85
T, D, H, KICK = .75, 24.375, 79.5, 3
KERF, SHEET_L, SHEET_W = .125, 97, 49
MID0, MID1 = 44, 45.5                 # double printer shelf
BOT, TOP = KICK+T, H-T
MB0, MB1 = 48.25, 49.75               # section B shelf sits higher: the H2D stands on a drawer
CK = 4; CB = CK+T; MC0, MC1 = 45, 46.5 # section C: 4" kick for the warm-air duct, shelf 1" higher
GAP = 1.5                              # cabinet stands off the wall on a flat 2x4 ledger
PB0, PB1 = 5.5, 7                      # H2D platform (double)
MODS = [("A", "филамент", 35), ("B", "H2D + филамент", 24), ("C", "A2L + 2 × P1S", 36)]
mm = lambda v: v/25.4
boxes, parts = [], []                  # boxes: name,kind,x,y,z,dx,dy,dz ; y=0 is the front
def box(n, k, x, y, z, a, b, c): boxes.append((n, k, x, y, z, a, b, c))
def part(m, n, l, w, q=1): parts.append((m, n, l, w, q))

x = 0; org = {}
for m, _, w in MODS:
    org[m] = x+T
    box(m+" side", "wood", x, 0, 0, T, D, H); box(m+" side", "wood", x+T+w, 0, 0, T, D, H)
    i = x+T; lo, hi = {"A": (MID0, MID1), "B": (MB0, MB1), "C": (MC0, MC1)}[m]
    part(m, "Боковина", H, D, 2)
    if m == "C": part(m, "Дно", w, D); part(m, "Цоколь передний", w, CK)
    if m == "A":
        box(m+" bottom", "wood", i, 0, KICK, w, D, T)
        box(m+" kick", "wood", i, 2, 0, w, T, KICK); box(m+" kick", "wood", i, D-T, 0, w, T, KICK)
        part(m, "Дно", w, D); part(m, "Цоколь (перед, зад)", w, 3, 2)
    if m != "C": box(m+" top", "wood", i, 0, TOP, w, D, T); part(m, "Крышка", w, D)
    box(m+" rail", "wood", i, D-T, TOP-5, w, T, 5); part(m, "Задняя планка верхняя", w, 5)
    if m != "C": box(m+" printer shelf", "wood", i, 0, lo, w, D, hi-lo)
    box(m+" rail", "wood", i, D-T, lo-5, w, T, 5)
    part(m, "Полка средняя (2 слоя)", w, D, 2); part(m, "Задняя планка средняя", w, 5)
    part(m, "Опорный брусок под полку", 22, 1.5, 2)
    for xx in (i, i+w-T): box(m+" cleat", "wood", xx, .5, lo-1.5, T, 22, 1.5)
    x += w+2*T
TOTAL = x
# A: filament. Lower half: 2 bays x 4 pull-out trays. Upper half: 2 bays x 2 loose shelves. Both dividers come out.
VARIANT = len(sys.argv) > 1            # any argument: fifth printer in the upper filament bay (render only)
bayA = (35-T)/2; a = org["A"]; NT = 4; pitch = (MID0-BOT)/NT; tw = bayA-1; TL = 22; NA = 2
cellA = (TOP-MID1-NA*T)/(NA+1); shelvesA = [MID1+(k+1)*cellA+k*T for k in range(NA)]
box("A divider", "wood", a+bayA, 0, BOT, T, D-T, MID0-BOT); part("A", "Перегородка нижняя (съёмная)", MID0-BOT, D-T)
if not VARIANT: box("A divider", "wood", a+bayA, 0, MID1, T, D-T, TOP-MID1)
part("A", "Перегородка верхняя (съёмная)", TOP-MID1, D-T)
trays = []
for bi, bb in enumerate((a, a+bayA+T)):
    for k in range(NT):
        X, Z, y = bb+.5, BOT+.25+k*pitch, (-14 if (bi, k) == (1, 2) else .25)
        trays.append((X, Z, y))
        box("A tray", "adj", X, y, Z, tw, TL, T)
        for xx in (X, X+tw-T): box("A tray side", "adj", xx, y, Z+T, T, TL, 2.5)
        for yy in (y, y+TL-T): box("A tray lip", "adj", X+T, yy, Z+T, tw-2*T, T, 2.5)
    if not VARIANT:
        for z in shelvesA: box("A shelf", "adj", bb, 0, z, bayA, D, T)
part("A", "Дно лотка", tw, TL, 2*NT)
part("A", "Борт лотка боковой", TL, 2.5, 4*NT); part("A", "Борт лотка перед / зад", tw-2*T, 2.5, 4*NT)
part("A", "Полка съёмная", bayA-.125, D, 2*NA)
# B upper: 2 loose shelves over the H2D
b, c = org["B"], org["C"]; NB = 2; cellB = (TOP-MB1-NB*T)/(NB+1); shelvesB = [MB1+(k+1)*cellB+k*T for k in range(NB)]
for z in shelvesB: box("B shelf", "adj", b, 0, z, 24, D, T)
part("B", "Полка съёмная", 24-.125, D, NB)

# C: purge waste. Two slots behind the P1S pair drop into one front-opening drawer under the shelf.
SY0, SY1, SW = 16.75, 21.25, 13        # slot front, back, width
WZ, WH, WY = 39.25, 4, -9              # drawer bottom, height, how far it is drawn open
EDGE = .5                              # printers sit near the outer sides, leaving an arm gap
P1X = [c+EDGE, c+36-EDGE-mm(389)]; ARM_C = 36-2*EDGE-2*mm(389); ARM_B = 24-EDGE-mm(492)
assert ARM_C >= 4 and ARM_B >= 4
slots = [q+(mm(389)-SW)/2 for q in P1X]
box("C printer shelf", "wood", c, 0, MC0, 36, SY0, MC1-MC0); box("C printer shelf", "wood", c, SY1, MC0, 36, D-SY1, MC1-MC0)
e = c
for q in slots+[c+36]:
    box("C printer shelf", "wood", e, SY0, MC0, q-e, SY1-SY0, MC1-MC0); e = q+SW
box("C backboard", "wood", c, SY1, MC1, 36, T, 10); part("C", "Щиток за принтерами", 36, 10)
WX = c+.5
box("C waste drawer", "adj", WX, WY, WZ, 35, TL, T)
for xx in (WX, WX+35-T): box("C waste side", "adj", xx, WY, WZ+T, T, TL, WH-T)
for yy in (WY, WY+TL-T): box("C waste lip", "adj", WX+T, yy, WZ+T, 35-2*T, T, WH-T)
part("C", "Дно ящика для отходов", 35, TL); part("C", "Борт ящика боковой", TL, WH-T, 2); part("C", "Борт ящика перед / зад", 35-2*T, WH-T, 2)
assert .25+TL-T >= SY1 and WZ+WH < MC0-1.5   # closed drawer catches the whole slot, clears the cleats

# C: warm air from the wall register. A lined duct under the bottom panel leads it out through the front kick.
HX, HW, HY = c+14, 20, 21.75           # duct left edge, inner width, front edge of the slot in the bottom panel
for X0, X1, y1 in ((c, HX, D), (HX, HX+HW, HY), (HX+HW, c+36, D)): box("C bottom", "wood", X0, 0, CK, X1-X0, y1, T)
for X0, X1 in ((c, HX), (HX+HW, c+36)): box("C kick", "wood", X0, 2, 0, X1-X0, T, CK)
box("C kick", "wood", HX, 2, 0, HW, T, .375); box("C kick", "wood", HX, 2, CK-.375, HW, T, .375)
box("C grille", "ams", HX, 2.1, .375, HW, .3, CK-.75)
for X0 in (HX-T, HX+HW): box("C runner", "wood", X0, 2+T, 0, T, D-2-T, CK)
part("C", "Стенка воздуховода", D-2-T, CK, 2)
box("C hood", "ams", HX, HY+.05, CB, HW, D+GAP-HY-.1, 12)
assert HX+HW+T <= c+36 and .5+mm(529) < HY

# B: same idea under the H2D: platform with a slot at the back, drawer below it instead of a kick
QY0, QY1, QW, QX = 20.75, 23.25, 17, b+4.9
part("B", "Подставка H2D (2 слоя)", 24, D, 2)
for X0, X1, y0, y1 in ((b, b+24, 0, QY0), (b, b+24, QY1, D), (b, QX, QY0, QY1), (QX+QW, b+24, QY0, QY1)):
    box("B platform", "wood", X0, y0, PB0, X1-X0, y1-y0, PB1-PB0)
for xx in (b, b+24-T): box("B leg", "wood", xx, 0, 0, T, D, PB0)
part("B", "Стойка под подставку", D, PB0, 2)
box("B backboard", "wood", b, QY1, PB1, 24, T, 10); part("B", "Щиток за H2D", 24, 10)
BZ, BY, BL = 1, -8, 24
BX, BW = b+T+.5, 24-2*T-1
box("B waste drawer", "adj", BX, BY, BZ, BW, BL, T)
for xx in (BX, BX+BW-T): box("B waste side", "adj", xx, BY, BZ+T, T, BL, WH-T)
for yy in (BY, BY+BL-T): box("B waste lip", "adj", BX+T, yy, BZ+T, BW-2*T, T, WH-T)
part("B", "Дно ящика для отходов", BW, BL); part("B", "Борт ящика боковой", BL, WH-T, 2); part("B", "Борт ящика перед / зад", BW-2*T, WH-T, 2)
assert QX >= BX+T and QX+QW <= BX+BW-T
assert .125+BL-T >= QY1 and BZ+WH < PB0

# printers (W,D,H mm)
def printer(n, X, z, w, d, h, ams=None):
    box(n, "printer", X, {"H2D": .25, "A2L": .5}.get(n, 1), z, mm(w), mm(d), mm(h))
    if ams: aw, ad, ah = map(mm, ams[1:]); box(ams[0], "ams", X+(mm(w)-aw)/2, 2.5, z+mm(h), aw, ad, ah)
AMS, AMS2 = ("AMS", 368, 283, 224), ("AMS 2 Pro", 372, 280, 226)
printer("H2D", b+24-EDGE-mm(492), PB1, 492, 514, 626, AMS2)
for q in P1X: printer("P1S", q, MC1, 389, 389, 458, AMS)
printer("A2L", c+2.25, CB, 544, 529, 505)
box("AMS lite", "ams", c+2.25+mm(544)+.5, 5, CB, 11, 11, 15)
import random; random.seed(4)
cols = ["#e4572e","#f3a712","#29a36a","#3b7dd8","#8e5bc0","#444444","#e889b5","#c9a27a"]
def spools(X, w, z, rows=(1.2, 9.6)):
    n = int(w//2.9)
    for y in rows:
        col = random.choice(cols)
        for k in range(n): box("spool", random.choice(cols), X+.1+k*w/n, y, z, 2.7, 7.9, 7.9)
for X, Z, y in trays: spools(X+T, tw-2*T, Z+T, (y+1.5, y+11))
for z in [MB1]+[q+T for q in shelvesB]: spools(b, 24, z)
if VARIANT: printer("P1S (новый)", a+(35-mm(389))/2, MID1, 389, 389, 458, AMS)
else:
    for bb in (a, a+bayA+T):
        for z in [MID1]+[q+T for q in shelvesA]: spools(bb, bayA, z)

# ---- cut plan: strips 24 3/8 x 97 (two per sheet); narrow pieces from one strip
full = sorted([(l, f"{m} {n}") for m, n, l, w, q in parts if w > 20 for _ in range(q)], reverse=True)
def ffd(items, cap, kerf=KERF):
    bins = []
    for l, n in items:
        for bn in bins:
            if sum(i[0] for i in bn)+len(bn)*kerf+l <= cap: bn.append((l, n)); break
        else: bins.append([(l, n)])
    return bins
strips = ffd(full, SHEET_L)
nar = []                               # each: list of (width, row) in one strip
for w in (10, 5.5, 5, 4, 3.25, 3, 2.5, 1.5):
    for bn in ffd(sorted([(l, f"{m} {n}") for m, n, l, ww, q in parts if ww == w for _ in range(q)], reverse=True), SHEET_L):
        for st in nar:
            if sum(q[0]+KERF for q in st)+w <= D: st.append((w, bn)); break
        else: nar.append([(w, bn)])
assert sum(len(q[1]) for st in nar for q in st)+sum(map(len, strips)) == sum(p[4] for p in parts)
n_strips = len(strips)+len(nar); sheets = -(-n_strips//2)
# ---- checks
assert 2*D+KERF <= SHEET_W and TOTAL <= WALL_W-1
assert (H**2+D**2)**.5 < WALL_H
for bn in strips: assert sum(i[0] for i in bn)+(len(bn)-1)*KERF <= SHEET_L
sol = [q for q in boxes if q[1] in ("wood", "adj", "printer", "ams") or q[1][0] == "#"]
hit = 0
for i, p in enumerate(sol):
    for q in sol[i+1:]:
        if all(p[2+k]+p[5+k] > q[2+k]+1e-6 and q[2+k]+q[5+k] > p[2+k]+1e-6 for k in range(3)): hit += 1; print("OVERLAP", p[0], q[0])
assert not hit
def fr(v):
    n = round(v*16); w, r = divmod(n, 16)
    if not r: return f'{w}"'
    d = 16
    while r % 2 == 0: r //= 2; d //= 2
    return f'{w} {r}/{d}"'
def sag(P, L, h):  # simply supported, centre load, E=2.4 GPa particleboard, mm
    return P*9.81*(L*25.4)**3/(48*2400*(D*25.4)*(h*25.4)**3/12)
band = (6*H+(TOP-BOT)+(TOP-MID1)+2*(35+24+36)+4*(24+36)/2+35+4*bayA+2*24+8*tw+35)/12
print("total", TOTAL, "strips", n_strips, "sheets", sheets, "narrow", len(nar), "cellA", cellA, )
print("clear above AMS: H2D", MB0-PB1-mm(626+226), "P1S to ceiling", WALL_H-MC1-mm(458+224), "cellB", cellB)
print("big pieces:", sum(len(q) for q in strips), "rips:", sheets)
print("sag mm: C shelf 40kg@36 double", sag(40, 36, 1.5)*D/SY0, "B shelf 20kg@24", sag(20, 24, .75), "A 35in 18kg double", sag(18, 35, 1.5), "banding ft", band)
print("spools total", sum(1 for q in boxes if q[0] == "spool"))
with open("parts.csv", "w", newline="", encoding="utf-8-sig") as f:
    wr = csv.writer(f); wr.writerow(["Секция", "Деталь", "Длина, in", "Ширина, in", "Кол."])
    for m, n, l, w, q in parts: wr.writerow([m, n, fr(l), fr(w), q])
if VARIANT: json.dump(boxes, open(sys.argv[1], "w"))
if VARIANT: sys.exit()

# ---- drawings
plt.rcParams["font.family"] = "DejaVu Sans"
def dim(ax, p, q, t, off=0, v=False, fs=9):
    ax.annotate("", p, q, arrowprops=dict(arrowstyle="<->", lw=.8, color="#333"))
    ax.text((p[0]+q[0])/2+(-.8 if v else 0), (p[1]+q[1])/2+(0 if v else .7), t, ha="right" if v else "center", va="center" if v else "bottom", rotation=0, fontsize=fs, color="#111", bbox=dict(fc="white", ec="none", pad=.6))
def front():
    f, ax = plt.subplots(figsize=(11, 8.5))
    ax.add_patch(R((-(WALL_W-TOTAL)/2, 0), WALL_W, WALL_H, fc="#f4f6f8", ec="#999", ls="--"))
    for n, k, X, Y, Z, w, d_, h in sorted(boxes, key=lambda q: -q[3]):
        if n.endswith("rail") or n.endswith("cleat") or n == "C hood": continue
        fc = {"wood": "white", "adj": "#cfe3f7", "printer": "#5b6470", "ams": "#8b95a3"}.get(k, k)
        ax.add_patch(R((X, Z), w, h, fc=fc, ec="#333", lw=.7, alpha=.55 if k[0] == "#" else 1))
        if k in ("printer", "ams"): ax.text(X+w/2, Z+h/2, "тёплый воздух" if n == "C grille" else n, color="white", ha="center", va="center", fontsize=9)
    xx = 0
    for m, n, w in MODS:
        dim(ax, (xx, -3), (xx+w+2*T, -3), fr(w+2*T)); ax.text(xx+T+w/2, 81, f"{m}: {n}", ha="center", fontsize=10, weight="bold"); xx += w+2*T
    dim(ax, (0, -8), (TOTAL, -8), f"{fr(TOTAL)} (проём {WALL_W}\")")
    dim(ax, (-3, 0), (-3, H), fr(H), v=True)
    for z in ((PB1, MB0), (MB1, TOP)):
        xb = org["B"]+1.2; ax.annotate("", (xb, z[0]), (xb, z[1]), arrowprops=dict(arrowstyle="<->", lw=.8)); ax.text(xb+.4, z[1]-1.6, fr(z[1]-z[0]), fontsize=8, va="center", bbox=dict(fc="white", ec="none", pad=.4))
    X = TOTAL+3
    for z0, z1 in ((CB, MC0), (MC1, WALL_H)):
        ax.annotate("", (X, z0), (X, z1), arrowprops=dict(arrowstyle="<->", lw=.8)); ax.text(X+1, (z0+z1)/2, fr(z1-z0), fontsize=9, va="center")
    ax.set_xlim(-13, TOTAL+13); ax.set_ylim(-12, 88); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"Вид спереди. Глубина {fr(D)}. Голубое снимается", fontsize=13)
    return f
def table():
    f, ax = plt.subplots(figsize=(11, 8.5)); ax.axis("off"); f.suptitle('Детали: меламин 3/4"', fontsize=13, y=.985)
    t = ax.table([[m, n, fr(l), fr(w), q] for m, n, l, w, q in parts], colLabels=["Секция", "Деталь", "Длина", "Ширина", "Кол."], colWidths=[.1, .42, .16, .16, .1], loc="center", cellLoc="left")
    t.auto_set_font_size(False); t.set_fontsize(8.5); t.scale(1, 1.12); return f
def cuts():
    f, ax = plt.subplots(figsize=(11, 8.5)); ax.axis("off")
    ax.set_title(f'Раскрой: {sheets} листов 49×97", каждый сначала вдоль на 2 полосы по {fr(D)}', fontsize=13)
    rowh, gap = 5.2, 1.0
    for i in range(sheets*2):
        y = -(i*(rowh+gap)+(i//2)*1.6)
        ax.add_patch(R((0, y), SHEET_L, rowh, fc="#eee", ec="#888", hatch="//"))
        if i % 2 == 0: ax.text(-1.5, y-gap/2, f"Лист {i//2+1}", ha="right", va="center", fontsize=9)
        if i < len(strips):
            X = 0
            for l, n in strips[i]:
                ax.add_patch(R((X, y), l, rowh, fc="white", ec="#222"))
                s = n[0]+" "+n[2:].replace(" (2 слоя)", "")
                ax.text(X+l/2, y+rowh/2, f"{s}\n{fr(l)}", ha="center", va="center", fontsize=7 if l > 30 else 5.5); X += l+KERF
        elif i < n_strips: ax.text(SHEET_L/2, y+rowh/2, "узкие детали: см. следующую страницу", ha="center", va="center", fontsize=9, bbox=dict(fc="white", ec="none"))
        else: ax.text(SHEET_L/2, y+rowh/2, "запас", ha="center", va="center", fontsize=9, bbox=dict(fc="white", ec="none"))
    ax.set_xlim(-14, 99); ax.set_ylim(-(sheets*2*(rowh+gap)+sheets*1.6), 7); return f
def narrow():
    f, axs = plt.subplots(len(nar), 1, figsize=(11, 4.2*len(nar)), squeeze=False)
    for ax, st in zip(axs[:, 0], nar):
        ax.axis("off"); ax.set_title(f"Полоса с узкими деталями, {fr(D)} × 97\"", fontsize=12)
        ax.add_patch(R((0, 0), SHEET_L, D, fc="#eee", ec="#888", hatch="//")); y = 0
        for w, bn in st:
            X = 0
            for l, n in bn:
                ax.add_patch(R((X, y), l, w, fc="white", ec="#222")); s = n.split(" (")[0].replace("Задняя планка", "Планка").replace("Борт лотка", "Борт").replace("Борт ящика", "Ящик").replace("Стойка под подставку", "Стойка").replace("Опорный брусок под полку", "Брусок").replace("Стенка воздуховода", "Стенка возд.")
                ax.text(X+l/2, y+w/2, f"{s} {fr(l)}×{fr(w)}", ha="center", va="center", fontsize=6 if l > 30 else 4.5); X += l+KERF
            y += w+KERF
        ax.set_xlim(-2, 99); ax.set_ylim(-1, 26); ax.set_aspect("equal")
    return f
def section():
    f, (ax, ax2) = plt.subplots(1, 2, figsize=(12, 8.2))
    def b(ax, y, z, dy, dz, t="", fc="white", tc="#111", **k):
        ax.add_patch(R((y, z), dy, dz, fc=fc, ec="#333", lw=1, **k))
        if t: ax.text(y+dy/2, z+dz/2, t, ha="center", va="center", color=tc, fontsize=11)
    def drawer(ax, y, out, z, L):
        for y0, a_, st in ((y, 1, "-"), (y-out, .35, "--")):
            for q in ((y0, z, L, T), (y0, z+T, T, WH-T), (y0+L-T, z+T, T, WH-T)): b(ax, *q, fc="#cfe3f7", alpha=a_, ls=st)
    def drop(ax, y, z0, z1): ax.annotate("", (y, z1), (y, z0), arrowprops=dict(arrowstyle="-|>", lw=3, color="#e4572e"))
    P, A_ = "#5b6470", "#8b95a3"
    b(ax, 0, MC0, SY0, MC1-MC0); b(ax, SY1, MC0, D-SY1, MC1-MC0)
    b(ax, SY1, MC1, T, 10); b(ax, D-T, MC0-5, T, 5); b(ax, D-T, TOP-5, T, 5)
    b(ax, 1, MC1, mm(389), mm(458), "P1S", P, "white"); b(ax, 2.5, MC1+mm(458), mm(283), mm(224), "AMS", A_, "white")
    drawer(ax, .25, 14, WZ, TL); drop(ax, 19, MC1+9, WZ+1.2)
    ax.plot([-3, D+GAP], [WALL_H+.3]*2, color="#999", lw=4); ax.text(-3, WALL_H+1.2, "потолочный выступ, 85\"", fontsize=10)
    za = MC1+mm(458+224); ax.annotate("", (5, za), (5, WALL_H), arrowprops=dict(arrowstyle="<->")); ax.text(6, (za+WALL_H)/2, f"{WALL_H-za:.1f}\" над AMS", fontsize=10, va="center")
    ax.set_title("Справа вверху: P1S, шкаф без крышки", fontsize=12); ax.set_ylim(32, 92); ax.plot([D+GAP]*2, [32, WALL_H], color="#999", lw=4)
    ax = ax2
    b(ax, 0, PB0, QY0, PB1-PB0); b(ax, QY1, PB0, D-QY1, PB1-PB0); b(ax, QY1, PB1, T, 10); b(ax, 0, MB0, D, MB1-MB0); b(ax, D-T, MB0-5, T, 5)
    b(ax, .25, PB1, mm(514), mm(626), "H2D", P, "white"); b(ax, 2.5, PB1+mm(626), mm(280), mm(226), "AMS 2 Pro", A_, "white")
    drawer(ax, .125, 15, BZ, BL); drop(ax, 22, PB1+9, BZ+1.2)
    zb = PB1+mm(852); ax.annotate("", (5, zb), (5, MB0), arrowprops=dict(arrowstyle="<->")); ax.text(6, (zb+MB0)/2, f"{MB0-zb:.1f}\" над AMS", fontsize=10, va="center")
    ax.plot([-16, D+2], [-.3, -.3], color="#999", lw=4); ax.plot([D+GAP]*2, [0, 57], color="#999", lw=4)
    ax.set_title("Внизу в середине: H2D на подставке", fontsize=12); ax.set_ylim(-3, 57)
    for q in (axs_ for axs_ in f.axes): q.set_xlim(-17, 29); q.set_aspect("equal"); q.axis("off")
    return f
def heat():
    f, ax = plt.subplots(figsize=(11, 8))
    def b(y, z, dy, dz, t="", fc="white", tc="#111", **k):
        ax.add_patch(R((y, z), dy, dz, fc=fc, ec="#333", lw=1, **k))
        if t: ax.text(y+dy/2, z+dz/2, t, ha="center", va="center", color=tc, fontsize=12)
    b(0, CK, HY, T); b(2, 0, T, .375); b(2, CK-.375, T, .375); b(2.1, .375, .3, CK-.75, fc="#8b95a3")
    b(.5, CB, mm(529), mm(505), "A2L", "#5b6470", "white")
    W = D+GAP; b(HY+.05, CB, W-HY-.1, 12, fc="#fbe3cf"); b(2+T, .1, W-2-T-.1, CK-.2, fc="#fbe3cf")
    ax.add_patch(R((W, CB+3), .8, 8, fc="#e4572e", ec="#333"))
    ax.plot([W, W], [0, 30], color="#999", lw=4); ax.plot([-8, W], [-.2, -.2], color="#999", lw=4)
    g = dict(arrowstyle="-|>", lw=4, color="#e4572e")
    ax.plot([W-.2, HY+2, HY+2], [CB+7, CB+7, 2], color="#e4572e", lw=4); ax.annotate("", (-5, 2), (HY+2.1, 2), arrowprops=g)
    k = dict(arrowprops=dict(arrowstyle="->"), fontsize=11)
    ax.annotate("решётка отопления\nна стене (место примерное)", (W+.8, CB+7), (W+3, CB+14), **k)
    ax.annotate("металлический короб", (HY+1, CB+11.5), (W+3, 25), **k)
    ax.annotate("воздуховод под дном\n20 × 4\"", (12, .3), (9, -5.5), **k)
    ax.annotate("решётка в цоколе", (2.2, 3), (-9, 8), **k)
    ax.set_xlim(-10, 42); ax.set_ylim(-7, 31); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Правая секция, вид сбоку: отвод тёплого воздуха", fontsize=13); return f
heat().savefig("heat.png", dpi=150, bbox_inches="tight")
def access():
    f, axs = plt.subplots(1, 2, figsize=(11, 7.5), gridspec_kw=dict(width_ratios=[39, 27]))
    def b(ax, X, y, w, d_, t="", fc="white", tc="white", **k):
        ax.add_patch(R((X, y), w, d_, fc=fc, ec="#333", lw=1, **k)); ax.text(X+w/2, y+d_/2, t, ha="center", va="center", color=tc, fontsize=12)
    def arm(ax, x0, w, y, ends, t):
        g = "#2f8f5b"; X = x0+w/2; ax.plot([X, X], [-4, y], color=g, lw=5, zorder=5)
        for e in ends: ax.annotate("", (e, y), (X, y), arrowprops=dict(arrowstyle="-|>", lw=5, color=g, shrinkA=0), zorder=5)
        ax.text(max(X, 7), -6.5, t, ha="center", fontsize=11, color="#1f6f43")
    for ax, w in zip(axs, (36, 24)):
        b(ax, -T, 0, T, D); b(ax, w, 0, T, D); ax.plot([-2, w+2], [D+GAP]*2, color="#999", lw=4)
        ax.set_xlim(-3, w+3); ax.set_ylim(-9, 29); ax.set_aspect("equal"); ax.axis("off"); ax.text(w/2, D+GAP+.5, "стена", ha="center")
    ax = axs[0]; ax.set_title("Верх справа: два P1S (вид сверху)", fontsize=12)
    for q in P1X: b(ax, q-c, 1, mm(389), mm(389), "P1S", "#5b6470")
    for q in slots: b(ax, q-c, SY0, SW, SY1-SY0, "", "#f6d9d0")
    b(ax, 0, SY1, 36, T, "")
    ax.text(slots[0]-c+SW/2, 22.7, "щели для отходов", ha="center", fontsize=9)
    arm(ax, EDGE+mm(389), ARM_C, 19, (7, 29), f"проход для руки {ARM_C:.1f}\"")
    ax = axs[1]; ax.set_title("Низ в середине: H2D (вид сверху)", fontsize=12)
    b(ax, 24-EDGE-mm(492), .25, mm(492), mm(514), "H2D", "#5b6470"); b(ax, QX-org["B"], QY0, QW, QY1-QY0, "", "#f6d9d0"); b(ax, 0, QY1, 24, T, "")
    arm(ax, 0, ARM_B, 22, (15,), f"проход для руки {ARM_B:.1f}\"")
    return f
access().savefig("access.png", dpi=150, bbox_inches="tight")
section().savefig("waste.png", dpi=150, bbox_inches="tight")
front().savefig("front.png", dpi=170, bbox_inches="tight")
with PdfPages("cabinet.pdf") as p:
    for g in (front, section, heat, access, table, cuts, narrow): p.savefig(g())
