#!/usr/bin/env python3
"""Рисует hardware/schematic.svg и .png.  pip install schemdraw matplotlib"""
import pathlib
import schemdraw
import schemdraw.elements as e

OUT = pathlib.Path(__file__).resolve().parent.parent / "hardware"
d = schemdraw.Drawing(show=False)
d.config(fontsize=11, unit=2.2, lw=1.3)


def tag(x, y, text, side="right"):
    d.add(e.Tag(width=1.5 if len(text) < 6 else 2.1, height=.55).at((x, y)).theta(0 if side == "right" else 180)
          .label("", loc="center").color("#1455a4"))
    w = 1.5 if len(text) < 6 else 2.1
    d.add(e.Label().at((x + (w / 2 + .1 if side == "right" else -w / 2 - .1), y - .02)).label(text, fontsize=10, color="#1455a4"))


def title(x, y, t):
    d.add(e.Label().at((x, y)).label(t, fontsize=14, halign="left", color="#8a2b06"))


def line(*pts):
    for a, b in zip(pts, pts[1:]):
        d.add(e.Line().at(a).to(b))


def dot(p):
    d.add(e.Dot().at(p))


def gnd(p):
    d.add(e.Ground().at(p))


def R(a, b, t, loc="top"):
    d.add(e.ResistorIEC().at(a).to(b).label(t, loc=loc, fontsize=10))


def C(a, b, t, loc="bottom"):
    d.add(e.Capacitor().at(a).to(b).label(t, loc=loc, fontsize=10))


def D(a, b, t, loc="bottom", cls=e.Schottky):
    d.add(cls().at(a).to(b).label(t, loc=loc, fontsize=10))


# ---------------------------------------------------------------- 1. вход
title(0, 23.6, "1. Разъём J1, защита, возбуждение катушки")
d.add(e.Rect(corner1=(0, 0), corner2=(2.3, 7.8)).theta(0).at((0, 14.8)))
d.add(e.Label().at((1.15, 22.75)).label("J1  M12-A 5-pin", fontsize=11))
pins = [("1  C+", 21.9), ("2  C−", 18.4), ("3  T+", 16.15), ("4  T−", 15.65), ("5  экран", 15.15)]
for t, y in pins:
    d.add(e.Label().at((.2, y - .08)).label(t, fontsize=11, halign="left"))
for y, n, r, tv, io in ((21.9, "A", "R1 47", "D1", "IO25"), (18.4, "B", "R2 47", "D2", "IO26")):
    line((2.3, y), (4, y)); dot((4, y))
    D((4, y), (4, y - 1.35), f"{tv}\nP6KE6.8CA", cls=e.DiodeTVS); gnd((4, y - 1.35))
    R((4, y), (7, y), r); line((7, y), (11.2, y)); dot((8, y)); dot((10, y))
    D((8, y), (8, y + 1.0), "BAT85", loc="top"); tag(8, y + 1.0, "VA")
    D((8, y - 1.35), (8, y), "BAT85"); gnd((8, y - 1.35))
    line((10, y), (10, y + .75)); tag(10, y + .75, io)
    tag(11.2, y, "EXC_" + n)
line((2.3, 16.15), (5.2, 16.15)); tag(5.2, 16.15, "THERM+"); line((2.3, 15.65), (3, 15.65), (3, 15.15), (2.3, 15.15)); dot((3, 15.15)); gnd((3, 15.15))

# ------------------------------------------------------------- 2. усилитель
title(15, 23.6, "2. Усилитель: AD623 (×101) → полосовой ×10 → компаратор")
for y, n, r, rb, cc in ((21.6, "A", "R3 1k", "R5 100k", "C1 1n"), (18.6, "B", "R4 1k", "R6 100k", "C2 1n")):
    tag(16.6, y, "EXC_" + n, "left"); R((16.6, y), (18.8, y), r); line((18.8, y), (21.4, y))
    dot((19, y)); dot((20.3, y))
    up = 1
    R((19, y), (19, y - 1.7), rb, loc="top"); d.add(e.Label().at((19, y - 2.05)).label("VCM", fontsize=10, color="#1455a4"))
    C((20.3, y), (20.3, y - 1.5), "" ); d.add(e.Label().at((20.45, y - .55)).theta(0).label(cc, fontsize=10, halign="left")); gnd((20.3, y - 1.5))
d.add(e.Rect(corner1=(0, 0), corner2=(3, 4)).theta(0).at((22.6, 18.1)))
line((21.4, 21.6), (22.6, 21.6)); line((21.4, 18.6), (22.6, 18.6))
for x, y, t, a in ((22.7, 21.5, "3 +IN", "left"), (22.7, 18.5, "2 −IN", "left"), (25.5, 20.0, "OUT 6", "right"),
                   (22.7, 20.6, "1 RG", "left"), (22.7, 19.5, "8 RG", "left"), (25.5, 18.6, "REF 5", "right")):
    d.add(e.Label().at((x, y)).label(t, fontsize=9, halign=a))
d.add(e.Label().at((24.2, 21.1)).label("U1 AD623", fontsize=12))
line((22.6, 20.7), (21.9, 20.7)); line((22.6, 19.6), (21.9, 19.6)); R((21.9, 20.7), (21.9, 19.6), "R19\n1k", loc="top")
line((24.1, 22.1), (24.1, 22.4)); d.add(e.Label().at((24.1, 22.5)).label("7: VA", fontsize=10, color="#1455a4"))
line((24.1, 18.1), (24.1, 17.7)); gnd((24.1, 17.7)); d.add(e.Label().at((24.45, 17.7)).label("4", fontsize=9))
line((25.6, 18.7), (26.2, 18.7)); tag(26.2, 18.7, "VMID")
line((25.6, 20.1), (26.2, 20.1)); C((26.2, 20.1), (28, 20.1), "C6 47n", loc="top"); R((28, 20.1), (30, 20.1), "R11 10k")
line((30, 20.1), (31, 20.1)); dot((30.4, 20.1))
u = d.add(e.Opamp(leads=False).anchor("in1").at((31, 20.1)).label("U2B", loc="center", fontsize=10))
line(u.in2, (30.6, u.in2.y), (30.6, 17.6)); tag(30.6, 17.6, "VMID")
ox, oy = u.out.x, u.out.y
line((30.4, 20.1), (30.4, 23)); dot((30.4, 21.7))
R((30.4, 21.7), (ox + .5, 21.7), "R12 100k"); C((30.4, 23), (ox + .5, 23), "C7 330p", loc="top")
line((ox + .5, 23), (ox + .5, oy)); dot((ox + .5, 21.7)); dot((ox + .5, oy))
line((ox, oy), (ox + 1, oy)); R((ox + 1, oy), (ox + 3, oy), "R13 10k")
x2 = ox + 3; line((x2, oy), (x2 + .9, oy)); dot((x2 + .3, oy))
v = d.add(e.Opamp(leads=False).flip().anchor("in2").at((x2 + .9, oy)).label("U2C", loc="center", fontsize=10))
line(v.in1, (x2 + .5, v.in1.y), (x2 + .5, 17)); tag(x2 + .5, 17, "VMID")
line((x2 + .3, oy), (x2 + .3, 22)); R((x2 + .3, 22), (v.out.x + .4, 22), "R15 1M")
line((v.out.x + .4, 22), (v.out.x + .4, v.out.y)); dot((v.out.x + .4, v.out.y)); line(v.out, (v.out.x + .8, v.out.y))
R((v.out.x + .8, v.out.y), (v.out.x + 2.8, v.out.y), "R20 1k"); tag(v.out.x + 2.8, v.out.y, "IO13")

# --------------------------------------------------------------- 3. питание
title(0, 13.2, "3. Коммутируемое питание VA")
d.add(e.Label().at((1, 12.1)).label("3V3", fontsize=11, color="#1455a4"))
line((1, 11.9), (1, 11.4), (4, 11.4)); dot((2.4, 11.4))
q = d.add(e.BjtPnp(circle=True).theta(90).anchor("emitter").at((4, 11.4)))
d.add(e.Label().at((4.7, 12.0)).theta(0).label("Q1 2N3906", fontsize=10))
line(q.collector, (8.6, q.collector.y)); cy = q.collector.y
bx, by = q.base.x, q.base.y
line((2.4, 11.4), (2.4, 11.1)); R((2.4, 11.1), (2.4, 9.3), "R16\n100k", loc="bottom"); line((2.4, 9.3), (bx, 9.3)); line((bx, by), (bx, 9.3)); dot((bx, 9.3))
R((bx, 9.3), (bx, 7.4), "R18 2.2k", loc="bottom"); line((bx, 7.4), (bx + .8, 7.4)); tag(bx + .8, 7.4, "IO14")
for x, t in ((5.9, "C3 10µ"), (7.9, "C4 100n ×3")):
    dot((x, cy)); C((x, cy), (x, cy - 1.8), t); gnd((x, cy - 1.8))
tag(8.6, cy, "VA")

# ---------------------------------------------------------------- 4. опоры
title(12.3, 13.2, "4. Опорные напряжения")
def div(x, r1, r2, c):
    d.add(e.Label().at((x, 12.1)).label("VA", fontsize=11, color="#1455a4"))
    line((x, 11.95), (x, 11.7)); R((x, 11.7), (x, 9.7), r1, loc="bottom"); dot((x, 9.7)); R((x, 9.7), (x, 7.7), r2, loc="bottom"); gnd((x, 7.7))
    line((x, 9.7), (x + 1.3, 9.7)); C((x + 1.3, 9.7), (x + 1.3, 7.9), ""); d.add(e.Label().at((x + 1.42, 9.2)).theta(0).label(c, fontsize=10, halign="left")); gnd((x + 1.3, 7.9))
div(13.2, "R7\n22k", "R8\n10k", "C8 1µ"); line((14.5, 9.7), (14.9, 9.7)); dot((14.5, 9.7)); tag(14.9, 9.7, "VCM")
div(18.6, "R9\n10k", "R10\n10k", "C5 1µ"); dot((19.9, 9.7)); line((19.9, 9.7), (21, 9.7))
w = d.add(e.Opamp(leads=False).flip().anchor("in2").at((21, 9.7)).label("U2A", loc="center", fontsize=10))
line(w.in1, (20.6, w.in1.y), (20.6, 7.9), (w.out.x + .3, 7.9), (w.out.x + .3, w.out.y)); dot((w.out.x + .3, w.out.y))
line(w.out, (w.out.x + .7, w.out.y)); dot((w.out.x + .7, w.out.y)); line((w.out.x + .7, w.out.y), (w.out.x + .7, w.out.y + 1.1))
tag(w.out.x + .7, w.out.y + 1.1, "IO39"); tag(w.out.x + .7, w.out.y, "VMID")
d.add(e.Label().at((18, 5.9)).label("U2 = MCP6004: вывод 4 – VA, 11 – GND. U2D – повторитель VMID, выход свободен.", fontsize=10))

# ------------------------------------------------------------- 5. термистор
title(28, 13.2, "5. Термистор 3 кОм")
d.add(e.Label().at((31, 12.1)).label("VA", fontsize=11, color="#1455a4")); line((31, 11.95), (31, 11.7))
R((31, 11.7), (31, 9.7), "R14 10k 0.1%", loc="bottom"); dot((31, 9.7)); line((29.9, 9.7), (31, 9.7)); tag(29.9, 9.7, "THERM+", "left")
D((31, 9.7), (31, 7.9), "D3\nP6KE6.8CA", cls=e.DiodeTVS); gnd((31, 7.9))
R((31, 9.7), (34, 9.7), "R17 1k"); dot((34, 9.7)); C((34, 9.7), (34, 7.9), "C9 100n"); gnd((34, 7.9)); line((34, 9.7), (34.8, 9.7)); tag(34.8, 9.7, "IO36")

# ----------------------------------------------------------------- 6. модули
title(0, 5.0, "6. Модули")
def box(x, y, w, h, t, pins):
    d.add(e.Rect(corner1=(0, 0), corner2=(w, h)).theta(0).at((x, y)))
    d.add(e.Label().at((x + w / 2, y + h - .55)).label(t, fontsize=11))
    for i, (p, net) in enumerate(pins):
        yy = y + h - 1.2 - i * .75
        d.add(e.Label().at((x + w - .15, yy - .08)).label(p, fontsize=10, halign="right")); tag(x + w, yy, net)
box(0, 0, 4.6, 4.4, "FireBeetle 2 ESP32-E", [("3V3", "3V3"), ("GND", "GND"), ("21 / SDA", "SDA"), ("22 / SCL", "SCL")])
box(9, 0, 4.2, 4.4, "DS3231 + CR2032", [("VCC", "VA"), ("GND", "GND"), ("SDA", "SDA"), ("SCL", "SCL")])
box(17.4, 1.5, 4.6, 2.9, "18650 с платой защиты", [("+", "BAT+"), ("−", "BAT−")])
d.add(e.Label().at((25, 3.6)).label("BAT+/BAT− – в разъём JST PH 2.0 платы FireBeetle (проверьте полярность!)", fontsize=10, halign="left"))
d.add(e.Label().at((25, 2.8)).label("Напряжение батареи читается через делитель платы на IO34", fontsize=10, halign="left"))
d.add(e.Label().at((25, 2.0)).label("Экран кабеля соединять с GND только на логгере", fontsize=10, halign="left"))

d.save(str(OUT / "schematic.svg"))
d.save(str(OUT / "schematic.png"), dpi=110)
