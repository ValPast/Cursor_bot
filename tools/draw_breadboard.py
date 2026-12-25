#!/usr/bin/env python3
"""Пошаговая раскладка тестовой схемы на макетной плате 830 точек.

Перед рисованием проверяет: отверстия не заняты дважды, а соединения
совпадают с ожидаемыми цепями.   pip install matplotlib
"""
import pathlib
import textwrap
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

OUT = pathlib.Path(__file__).resolve().parent.parent / "hardware" / "breadboard"
Y = dict(a=11, b=10, c=9, d=8, e=7, f=4, g=3, h=2, i=1, j=0)
Y.update({"T+": 14.6, "T-": 13.6, "B+": -2.6, "B-": -3.6})

BAND = dict(ч="#111111", к="#7a4a21", К="#d02020", о="#f08020", ж="#f0d020", з="#20a040", ф="#8040a0")
RES = {"47": "жфч", "1k": "кчК", "10k": "кчо", "22k": "ККо", "100k": "кчж", "1M": "кчз"}
RED, BLK, BLU, GRN, ORG, VIO = "#d02020", "#222222", "#1f6fd0", "#1d9a4a", "#e07b00", "#8040b0"

# (шаг, вид, имя, отверстие1, отверстие2, номинал/цвет, изгиб дуги)
P = [
    (1, "W", "", "T+60", "B+60", RED, 0), (1, "W", "", "T-61", "B-61", BLK, 0),
    (1, "C", "C3", "T+46", "T-46", "10µ", 0), (1, "C", "C4", "T+36", "T-36", "100n", 0),
    (1, "C", "C4", "B+19", "B-19", "100n", 0),
    (1, "F", "3V3", "T+56", None, RED, 1), (1, "F", "GND", "T-53", None, BLK, 1),
    # опоры
    (2, "R", "R7", "B+7", "h7", "22k", 0), (2, "R", "R8", "h9", "B-9", "10k", 0),
    (2, "C", "C8", "h11", "B-11", "1µ", 0),
    (2, "W", "", "g7", "g9", GRN, 0), (2, "W", "", "f9", "f11", GRN, 0),
    (2, "I", "U2", 33, 14, "MCP6004", 0),
    (2, "W", "", "a36", "T+37", RED, 0), (2, "W", "", "j36", "B-36", BLK, 0),
    (2, "R", "R9", "T+27", "a27", "10k", 0), (2, "R", "R10", "a29", "T-29", "10k", 0),
    (2, "C", "C5", "a31", "T-31", "1µ", 0),
    (2, "W", "", "d27", "d29", BLU, 0), (2, "W", "", "c29", "c31", BLU, 0), (2, "W", "", "d31", "a35", BLU, .3),
    (2, "W", "", "d33", "d34", VIO, 0), (2, "W", "", "g33", "g34", VIO, 0),
    (2, "W", "", "c33", "c37", VIO, 0), (2, "W", "", "b33", "b23", VIO, 0),
    (2, "W", "", "e23", "f23", VIO, 0), (2, "W", "", "h23", "h35", VIO, 0), (2, "W", "", "g35", "g38", VIO, 0),
    (2, "F", "39", "a33", None, VIO, 1),
    # вход и первый усилитель
    (3, "R", "R1", "c2", "c6", "47", 0), (3, "R", "R2", "c8", "c12", "47", 0),
    (3, "R", "R5", "d6", "g6", "100k", 0), (3, "R", "R6", "d12", "g12", "100k", 0),
    (3, "W", "", "f6", "f7", GRN, 0), (3, "W", "", "g11", "f12", GRN, 0),
    (3, "I", "U1", 18, 8, "AD623", 0),
    (3, "R", "R19", "d16", "g16", "1k", 0), (3, "W", "", "c16", "c18", BLU, 0), (3, "W", "", "h16", "h18", BLU, 0),
    (3, "W", "", "b6", "a20", ORG, .22), (3, "W", "", "b12", "b19", BLU, .22),
    (3, "W", "", "a21", "T-21", BLK, 0), (3, "W", "", "j19", "B+18", RED, 0),
    (3, "W", "", "g21", "g23", VIO, 0),
    (3, "F", "25", "a6", None, ORG, 1), (3, "F", "26", "a12", None, BLU, 1),
    # второй каскад и компаратор
    (4, "C", "C6", "i20", "i25", "47n", 0), (4, "R", "R11", "g25", "d25", "10k", 0),
    (4, "W", "", "c25", "a38", ORG, .28),
    (4, "R", "R12", "d38", "d43", "100k", 0), (4, "C", "C7", "b38", "b43", "330p", 0),
    (4, "W", "", "c39", "c43", BLU, 0), (4, "R", "R13", "e43", "g43", "10k", 0),
    (4, "W", "", "j37", "j43", ORG, .15), (4, "R", "R15", "i39", "i43", "1M", 0),
    (4, "F", "13", "h39", None, GRN, -1),
    # датчик
    (5, "R", "R14", "B+3", "h3", "10k", 0), (5, "F", "36", "j3", None, GRN, 0),
    (5, "F", "C+ красный", "a2", None, RED, 1), (5, "F", "C− чёрный", "b8", None, BLK, 1),
    (5, "F", "T+ зелёный", "g3", None, GRN, 0), (5, "F", "T− белый", "B-2", None, "#888888", -1),
]

NETS = {  # ожидаемые цепи: по одной точке на каждый вывод
    "3V3": "T+1 B+1 e36 f19".split(), "GND": "T-1 B-1 f36 e21".split(),
    "VCM": "f7 f9 f11 f6 f12".split(), "DIV": "e27 e29 e31 e35".split(),
    "VMID": "e33 e34 e37 f38 f35 f21".split(), "U2D": "f33 f34".split(),
    "EXC_A": "e6 e20".split(), "EXC_B": "e12 e19".split(), "C+": ["e2"], "C-": ["e8"],
    "RG1": "e16 e18".split(), "RG8": "f16 f18".split(), "AMP": ["f20"], "HP": ["f25"],
    "N": "e25 e38".split(), "BP": "e39 e43".split(), "CMP": "f37 f43".split(), "OUT": ["f39"], "THERM": ["f3"],
}
PARTS = {  # деталь -> между какими цепями она стоит
    "R1": ("C+", "EXC_A"), "R2": ("C-", "EXC_B"), "R5": ("EXC_A", "VCM"), "R6": ("EXC_B", "VCM"),
    "R7": ("3V3", "VCM"), "R8": ("VCM", "GND"), "R9": ("3V3", "DIV"), "R10": ("DIV", "GND"), "R11": ("HP", "N"),
    "R12": ("N", "BP"), "R13": ("BP", "CMP"), "R14": ("3V3", "THERM"), "R15": ("CMP", "OUT"), "R19": ("RG1", "RG8"),
    "C3": ("3V3", "GND"), "C4": ("3V3", "GND"), "C5": ("DIV", "GND"), "C6": ("AMP", "HP"), "C7": ("N", "BP"), "C8": ("VCM", "GND"),
}
FLAGS = {"3V3": "3V3", "GND": "GND", "25": "EXC_A", "26": "EXC_B", "39": "VMID", "13": "OUT", "36": "THERM",
         "C+ красный": "C+", "C− чёрный": "C-", "T+ зелёный": "THERM", "T− белый": "GND"}


def split(h):
    return (h[:2], int(h[2:])) if h[1] in "+-" else (h[0], int(h[1:]))


def strip(h):
    r, c = split(h)
    return r if len(r) == 2 else ("top" if r in "abcde" else "bot") + str(c)


def verify():
    used, parent = {}, {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            x = parent[x]
        return x
    for st, k, n, a, b, v, _ in P:
        holes = [x for x in (a, b) if isinstance(x, str)]
        if k == "I":
            holes = [f"{r}{a + i}" for i in range(b // 2) for r in "ef"]
        for h in holes:
            assert h not in used, f"отверстие {h} занято дважды: {used.get(h)} и {n or k}"
            used[h] = n or k
            r, c = split(h)
            assert 1 <= c <= 63 and r in Y
        if k == "W":
            parent[find(strip(a))] = find(strip(b))
    root = {}
    for net, pts in NETS.items():
        rs = {find(strip(p)) for p in pts}
        assert len(rs) == 1, f"цепь {net} разорвана"
        r = rs.pop()
        assert r not in root, f"замыкание {net} и {root.get(r)}"
        root[r] = net
    seen = set()
    for st, k, n, a, b, v, _ in P:
        if k in "RC":
            got = {root[find(strip(a))], root[find(strip(b))]}
            assert got == set(PARTS[n]), f"{n}: {got}, ожидалось {PARTS[n]}"
            seen.add(n)
        if k == "F":
            assert root[find(strip(a))] == FLAGS[n], n
            seen.add(n)
        if k == "W":
            assert find(strip(a)) in root, f"лишний провод {a}-{b}"
    assert seen == set(PARTS) | set(FLAGS)
    print("Раскладка проверена:", len(used), "отверстий,", len(NETS), "цепей")


def xy(h):
    r, c = split(h)
    return c, Y[r]


def draw(ax, step, final=False):
    ax.set_xlim(-6.2, 65); ax.set_ylim(-7.4, 19.4); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(FancyBboxPatch((0, -4.4), 63.9, 19.8, boxstyle="round,pad=.3", fc="#f6f3ea", ec="#b9b39f"))
    ax.add_patch(Rectangle((.2, 5.1), 63.5, .8, fc="#e2ddcd", ec="none"))
    for r, col in (("T+", RED), ("T-", BLU), ("B+", RED), ("B-", BLU)):
        off = .55 if r[1] == "+" else -.55
        ax.plot([1, 63], [Y[r] + off] * 2, color=col, lw=1)
        ax.text(.2, Y[r], "+" if r[1] == "+" else "−", color=col, ha="center", va="center", fontsize=13, weight="bold")
    for r, y in Y.items():
        ax.scatter(range(1, 64), [y] * 63, s=5, color="#aaa595", zorder=1)
        if len(r) == 1:
            for x in (.2, 63.8):
                ax.text(x, y, r, ha="center", va="center", fontsize=9, color="#555")
    for c in [1] + list(range(5, 64, 5)):
        for y in (12.1, -1.1):
            ax.text(c, y, c, ha="center", va="center", fontsize=8, color="#555")

    for st, k, n, a, b, v, bend in sorted(P, key=lambda p: "IWRCF".index(p[1])):
        if st > step:
            continue
        al = 1 if final or st == step else .3
        z = 3 if st == step else 2
        if k == "I":
            w = b // 2
            ax.add_patch(Rectangle((a - .45, 4.35), w - .1, 2.3, fc="#2b2b2b", ec="black", alpha=al, zorder=z))
            ax.add_patch(Circle((a - .05, 4.95 + .9), .22, fc="#ddd", alpha=al, zorder=z + 1))
            ax.text(a + w / 2 - .4, 5.5, f"{n}\n{v}" if w < 5 else f"{n} {v}", color="white", ha="center", va="center",
                    fontsize=7.5 if w < 5 else 10, alpha=al, zorder=z + 1)
            for i in range(w):
                for y in (6.8, 4.2):
                    ax.add_patch(Rectangle((a + i - .15, y - .2), .3, .4, fc="#999", alpha=al, zorder=z))
            continue
        x1, y1 = xy(a)
        if k == "F":
            sensor = n[:2] in ("C+", "C−", "T+", "T−")
            xt = x1 if bend else -3.6
            yt = {1: 18.4 if sensor else 16.7, -1: -6, 0: y1}[bend]
            ax.plot([x1, xt], [y1, yt], color=v, lw=2.4, alpha=al, zorder=5)
            ax.add_patch(Circle((x1, y1), .27, fc=v, ec="white", alpha=al, zorder=6))
            ax.text(xt, yt, n, color="white" if al == 1 else "#333", fontsize=10, weight="bold", ha="center", va="center", zorder=9,
                    bbox=dict(boxstyle="round,pad=.3" if sensor else "square,pad=.35", fc=v, ec="none", alpha=al if al == 1 else .25))
            continue
        x2, y2 = xy(b)
        if k == "W":
            ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-", connectionstyle=f"arc3,rad={-bend if x2 > x1 else bend}",
                                         color=v, lw=2.6, alpha=al, zorder=8 if al == 1 else 4, shrinkA=0, shrinkB=0))
            for q in ((x1, y1), (x2, y2)):
                ax.add_patch(Circle(q, .24, fc=v, ec="white", lw=.6, alpha=al, zorder=8.5 if al == 1 else 5))
            continue
        ax.plot([x1, x2], [y1, y2], color="#777", lw=1.5, alpha=al, zorder=z + 3)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        horiz = y1 == y2
        if "T" in a + b or "B" in a + b:      # деталь к шине: тело между шиной и рядом
            my = {True: 12.4, False: -1.2}[max(y1, y2) > 12] if len(set((a[0], b[0])) & set("TB")) == 1 else my
        if k == "R":
            L, W = (2.3, .85)
            w, h = (L, W) if horiz else (W, L if abs(y1 - y2) > 2.5 else 1.9)
            ax.add_patch(FancyBboxPatch((mx - w / 2, my - h / 2), w, h, boxstyle="round,pad=.05", fc="#ead7ae", ec="#8d7a4c", alpha=al, zorder=z + 4))
            for i, c in enumerate(RES[v]):
                t = -.55 + i * .5
                q = (mx + t - .11, my - W / 2 - .03, .22, W + .06) if horiz else (mx - W / 2 - .03, my - t - .11, W + .06, .22)
                ax.add_patch(Rectangle(q[:2], q[2], q[3], fc=BAND[c], alpha=al, zorder=z + 5))
        else:
            small = abs(y1 - y2) == 1
            ax.add_patch(Circle((mx, my), .42 if small else .62, fc="#4a7fb5" if v == "10µ" else "#d98a3d", ec="#7a4a14", alpha=al, zorder=z + 4))
        lab = f"{n} {v}"
        kw = dict(fontsize=8.2, weight="bold", alpha=al, zorder=9, bbox=dict(fc="white", ec="none", pad=.6, alpha=.85 * al))
        if horiz:
            ax.text(mx, my + (.95 if n not in ("C6", "R12") else -.95), lab, ha="center", va="center", **kw)
        elif abs(y1 - y2) == 1:
            ax.text(mx + .7, my, lab, ha="left", va="center", **kw)
        else:
            left = n in ("R9", "R7", "R5", "R14")
            ax.text(mx + (-.6 if left else .6), my + (-.75 if n in ("R10", "R8") else .75 if n in ("C5", "C8") else 0),
                    lab, ha="right" if left else "left", va="center", **kw)


STEPS = {
    1: ("Питание", "USB пока НЕ подключайте. Соедините верхние и нижние шины: красный провод «+» с «+», чёрный «−» с «−». "
        "Поставьте конденсаторы. У C3 длинная ножка – в «+». Провода 3V3 и GND идут к одноимённым выводам FireBeetle.",
        "Подключите USB. Между «+» и «−» на верхних И нижних шинах: 3,3 В. На правом и левом краю шины одинаково "
        "(у части макеток шина разорвана посередине – тогда поставьте перемычку). Отключите USB."),
    2: ("Опорные напряжения", "U2 (MCP6004) ставьте выемкой/точкой ВЛЕВО: вывод 1 – в отверстии e33. "
        "Фиолетовые провода – опора 1,65 В, зелёные – 1,0 В. Провод 39 – к выводу 39 (A1) платы.",
        "USB включён. Чёрный щуп на «−». Красный на ряд 33 сверху: 1,6–1,7 В. На ряд 9 снизу: 0,95–1,1 В. "
        "Микросхема не должна греться. Не так – сразу отключить USB и проверить."),
    3: ("Возбуждение и первый усилитель", "U1 (AD623) – точкой ВЛЕВО: вывод 1 в e18. "
        "Провода 25 и 26 – к выводам 25 (D2) и 26 (D3) платы. Датчик пока не подключаем.",
        "USB включён. Ряд 20 снизу (выход U1): около 1,65 В. Ряды 6 и 12 сверху: около 1,0 В, "
        "но измеряйте через 1,5 минуты после включения, когда плата уснёт."),
    4: ("Второй усилитель и компаратор", "Провод 13 – к выводу 13 (D7) платы. "
        "Оранжевые провода длинные: кладите их плотно к плате, это чувствительные места.",
        "Подключите USB, откройте монитор порта (115200), нажмите RST. Команда noise: близко к 0. "
        "Коснитесь пальцем ряда 2 сверху и повторите noise: число может вырасти, значит усилитель слышит вход."),
    5: ("Датчик", "Сначала прозвоните датчик мультиметром: пара катушки 50–200 Ом, пара термистора около 3 кОм. "
        "C+ и C− – катушка, T+ и T− – термистор. Провод 36 – к выводу 36 (A0). Экран – в «−».",
        "Команда read: температура похожа на комнатную. Команда scan: в одном диапазоне появится частота. "
        "Команда monitor: частота стоит на месте. Слегка нажмите на датчик – частота меняется, отпустите – возвращается."),
}
NEED = ("Что нужно", [
    ("Плата FireBeetle 2 ESP32-E с припаянными штырями", "1"), ("Макетная плата на 830 точек", "1"),
    ("AD623AN (8 ножек) – U1", "1"), ("MCP6004-I/P (14 ножек) – U2", "1"),
    ("47 Ом  [жёлтый-фиолетовый-чёрный]  R1, R2", "2"), ("1 кОм  [коричневый-чёрный-красный]  R19", "1"),
    ("10 кОм  [коричневый-чёрный-оранжевый]  R8–R11, R13, R14", "6"), ("22 кОм  [красный-красный-оранжевый]  R7", "1"),
    ("100 кОм  [коричневый-чёрный-жёлтый]  R5, R6, R12", "3"), ("1 МОм  [коричневый-чёрный-зелёный]  R15", "1"),
    ("330 пФ  [надпись 331]  C7", "1"), ("47 нФ  [473]  C6", "1"), ("100 нФ  [104]  C4", "2"),
    ("1 мкФ  [105]  C5, C8", "2"), ("10 мкФ электролит  C3 (длинная ножка – плюс)", "1"),
    ("Провода-перемычки «папа-папа» и «папа-мама», мультиметр, USB-C кабель", "")])


CNAME = {RED: "красный", BLK: "чёрный", BLU: "синий", GRN: "зелёный", ORG: "оранжевый", VIO: "фиолетовый"}


def hole(h):
    r, c = split(h)
    return h if len(r) == 1 else ("верхний " if r[0] == "T" else "нижний ") + ("«+»" if r[1] == "+" else "«−»")


def placement(step):
    out = []
    for st, k, n, a, b, v, _ in P:
        if st != step:
            continue
        if k == "I":
            out.append((0, f"{n} {v}: вывод 1 в e{a}, точка слева"))
        elif k in "RC":
            out.append((1, f"{n} {v}: {hole(a)} — {hole(b)}"))
        elif k == "W":
            out.append((2, f"провод {CNAME[v]}: {hole(a)} — {hole(b)}"))
        else:
            sens = n[:2] in ("C+", "C−", "T+", "T−")
            out.append((3, f"{hole(a)} — " + (f"датчик {n}" if sens else f"вывод {n} платы")))
    return [t for _, t in sorted(out, key=lambda x: x[0])]


def page(step):
    fig = plt.figure(figsize=(16, 12.2), facecolor="white")
    ax = fig.add_axes([.005, .40, .99, .55]); draw(ax, step, step == 6)
    if step == 6:
        fig.text(.02, .96, "Готовая сборка целиком", fontsize=24, weight="bold")
        rows = ["Квадратные флажки – номера выводов на плате FireBeetle. Скруглённые C+ C− T+ T− – провода датчика.",
                "В тестовой сборке нет аккумулятора, часов DS3231 и защиты входа: питание только от USB,",
                "датчик на коротком кабеле, в помещении. Не подключайте её к датчику на объекте.",
                "Поэтому сообщение «DS3231 не отвечает» и флаг 8 в данных – это нормально."]
        for i, t in enumerate(rows):
            fig.text(.02, .34 - i * .035, t, fontsize=15)
        return fig
    t, do, chk = STEPS[step]
    fig.text(.02, .96, f"Шаг {step} из 5. {t}", fontsize=24, weight="bold")
    fig.text(.98, .965, "яркое – ставим сейчас, бледное – уже стоит", fontsize=12, ha="right", color="#666")
    for x, h, tx, c in ((.02, "Собираем", do, "#1455a4"), (.51, "Проверяем", chk, "#1d7a3c")):
        fig.text(x, .375, h, fontsize=16, weight="bold", color=c)
        fig.text(x, .362, textwrap.fill(tx, 80), fontsize=12.5, va="top", linespacing=1.35)
    fig.text(.02, .232, "Что в какие отверстия", fontsize=16, weight="bold", color="#1455a4")
    items = placement(step)
    n = -(-len(items) // 3)
    assert n <= 9, n
    for i, it in enumerate(items):
        fig.text(.02 + .33 * (i // n), .205 - .0225 * (i % n), "☐ " + it, fontsize=13, family=["Inter", "DejaVu Sans"])
    return fig


def cover():
    fig = plt.figure(figsize=(16, 10.2), facecolor="white")
    fig.text(.05, .91, "Тестовая сборка на макетной плате", fontsize=28, weight="bold")
    fig.text(.05, .855, NEED[0], fontsize=19, weight="bold", color="#1455a4")
    for i, (a, b) in enumerate(NEED[1]):
        fig.text(.05, .815 - i * .034, f"{b + ' ×' if b else '     '}  {a}", fontsize=13.5)
    fig.text(.05, .255, "Как устроена макетка", fontsize=19, weight="bold", color="#1455a4")
    for i, s in enumerate(["Пять отверстий одного ряда a–e соединены между собой. Так же соединены f–j. Через середину соединения нет.",
                           "Адрес отверстия – буква и номер: e33 = линия e, ряд 33. Важно попасть в свой ряд и свою половину, буква может быть другой.",
                           "Длинные линии «+» и «−» по краям – шины питания.",
                           "Сначала прошейте плату отдельно от макетки (инструкция в README, раздел «Прошивка»), потом собирайте.",
                           "Собирайте при отключённом USB. Полоски на резисторах даны для 4-полосных; у 5-полосных проверяйте мультиметром."]):
        fig.text(.05, .215 - i * .036, "• " + s, fontsize=13.5)
    return fig


if __name__ == "__main__":
    verify()
    OUT.mkdir(parents=True, exist_ok=True)
    with PdfPages(OUT / "breadboard.pdf") as pdf:
        for name, f in [("0_parts", cover())] + [(f"step_{s}" if s < 6 else "complete", page(s)) for s in range(1, 7)]:
            f.savefig(OUT / f"{name}.png", dpi=100)
            pdf.savefig(f)
            plt.close(f)
