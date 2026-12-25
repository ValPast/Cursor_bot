#!/usr/bin/env python3
"""Пошаговая раскладка тестовой схемы: ESP32 38 выводов + модуль AD620.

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
RES = {"47": "жфчз", "100": "кччч", "2k2": "ККчк", "10k": "кччК", "100k": "кччо", "1M": "кччж"}  # 5 полос, без допуска
BAND["з"] = "#c9a227"  # множитель 0,1 - золото
RED, BLK, BLU, GRN, ORG, VIO = "#d02020", "#222222", "#1f6fd0", "#1d9a4a", "#e07b00", "#8040b0"

# (шаг, вид, имя, отверстие1, отверстие2, номинал/цвет, изгиб дуги)
P = [
    (1, "W", "", "T-1", "B-1", BLK, 0), (1, "W", "", "T+2", "B+2", RED, 0),
    (1, "C", "C3", "B+25", "B-25", "100µ", 0), (1, "C", "C4", "B+28", "B-28", "100n", 0),
    (1, "F", "3V3", "T+6", None, RED, 1), (1, "F", "GND", "T-13", None, BLK, 1),
    (1, "F", "GND модуля", "T-28", None, BLK, 1),
    # вход усилителя; RX - временно вместо катушки
    (2, "R", "R1", "c4", "c8", "47", 0), (2, "W", "", "b8", "b11", ORG, 0),
    (2, "R", "RX", "c11", "c15", "100", 0), (2, "W", "", "b15", "b18", BLU, 0),
    (2, "R", "R2", "c18", "c22", "47", 0),
    (2, "R", "R4", "d8", "g8", "1M", 0), (2, "R", "R5", "d11", "g11", "100k", 0), (2, "R", "R6", "d15", "g15", "100k", 0),
    (2, "W", "", "j11", "B-11", BLK, 0), (2, "W", "", "j15", "B-15", BLK, 0),
    (2, "F", "25", "a4", None, ORG, 1), (2, "F", "26", "a22", None, BLU, 1), (2, "F", "27", "j8", None, VIO, -1),
    (2, "F", "S+", "a11", None, ORG, 1), (2, "F", "S−", "a15", None, BLU, 1),
    # от модуля к АЦП
    (3, "R", "R3", "c25", "c29", "2k2", 0), (3, "C", "C1", "c30", "c32", "100n", 0), (3, "W", "", "b29", "b30", GRN, 0),
    (3, "W", "", "b32", "b34", GRN, 0), (3, "W", "", "c34", "c37", GRN, 0),
    (3, "R", "R9", "T+34", "a34", "10k", 0), (3, "D", "D1", "a37", "T+37", "1N5819", 0),
    (3, "C", "C2", "d32", "g32", "10n", 0), (3, "R", "R10", "d34", "g34", "10k", 0), (3, "D", "D2", "g37", "d37", "1N5819", 0),
    (3, "W", "", "j32", "B-32", BLK, 0), (3, "W", "", "j34", "B-34", BLK, 0), (3, "W", "", "j37", "B-37", BLK, 0),
    (3, "F", "Vout", "a25", None, GRN, 1), (3, "F", "35", "a32", None, GRN, 1),
    # датчик
    (4, "R", "R14", "T+41", "a41", "10k", 0), (4, "W", "", "b41", "b43", GRN, 0), (4, "W", "", "c43", "c45", GRN, 0),
    (4, "F", "36", "a43", None, GRN, 1),
    (4, "F", "C+ красный", "a8", None, RED, 1), (4, "F", "C− чёрный", "a18", None, BLK, 1),
    (4, "F", "T+ зелёный", "a45", None, GRN, 1), (4, "F", "T− белый", "T-39", None, "#888888", 1),
]
TEMP = {"RX"}   # на последнем шаге вынимается

NETS = {  # ожидаемые цепи: по одной точке на каждый вывод
    "3V3": "T+1 B+1".split(), "GND": "T-1 B-1 h11 h15 h32 h34 h37".split(),
    "EXC_A": ["e4"], "EXC_B": ["e22"], "C+": "e8 e11".split(), "C-": "e15 e18".split(), "TEST": ["f8"],
    "VOUT": ["e25"], "RC": "e29 e30".split(), "SIG": "e32 e34 e37".split(), "THERM": "e41 e43 e45".split(),
}
PARTS = {  # деталь -> между какими цепями она стоит (у диодов порядок: анод, катод)
    "R1": ("EXC_A", "C+"), "R2": ("EXC_B", "C-"), "RX": ("C+", "C-"), "R4": ("C+", "TEST"),
    "R5": ("C+", "GND"), "R6": ("C-", "GND"), "R3": ("VOUT", "RC"), "C1": ("RC", "SIG"), "C2": ("SIG", "GND"),
    "R9": ("3V3", "SIG"), "R10": ("SIG", "GND"), "D1": ("SIG", "3V3"), "D2": ("GND", "SIG"),
    "R14": ("3V3", "THERM"), "C3": ("3V3", "GND"), "C4": ("3V3", "GND"),
}
FLAGS = {"3V3": "3V3", "GND": "GND", "GND модуля": "GND", "25": "EXC_A", "26": "EXC_B", "27": "TEST", "35": "SIG", "36": "THERM",
         "S+": "C+", "S−": "C-", "Vout": "VOUT",
         "C+ красный": "C+", "C− чёрный": "C-", "T+ зелёный": "THERM", "T− белый": "GND"}
ESP = {"3V3": 1, "36": 3, "35": 6, "25": 9, "26": 10, "27": 11, "GND": 14}   # флажок -> номер вывода на распечатке
MODULE = {"GND модуля": "GND", "S+": "S+", "S−": "S−", "Vout": "Vout"}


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
        if k == "D":
            assert (root[find(strip(a))], root[find(strip(b))]) == PARTS[n], n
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
    ax.set_xlim(-1.5, 49.5); ax.set_ylim(-7.4, 19.4); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(FancyBboxPatch((0, -4.4), 47.6, 19.8, boxstyle="round,pad=.3", fc="#f6f3ea", ec="#b9b39f"))
    ax.add_patch(Rectangle((.2, 5.1), 47.2, .8, fc="#e2ddcd", ec="none"))
    for r, col in (("T+", RED), ("T-", BLU), ("B+", RED), ("B-", BLU)):
        off = .55 if r[1] == "+" else -.55
        ax.plot([1, 47], [Y[r] + off] * 2, color=col, lw=1)
        ax.text(.2, Y[r], "+" if r[1] == "+" else "−", color=col, ha="center", va="center", fontsize=13, weight="bold")
    for r, y in Y.items():
        ax.scatter(range(1, 48), [y] * 47, s=8, color="#aaa595", zorder=1)
        if len(r) == 1:
            for x in (.2, 47.7):
                ax.text(x, y, r, ha="center", va="center", fontsize=9, color="#555")
    for c in [1] + list(range(5, 48, 5)):
        for y in (12.1, -1.1):
            ax.text(c, y, c, ha="center", va="center", fontsize=8, color="#555")

    for st, k, n, a, b, v, bend in sorted(P, key=lambda p: "WRCDF".index(p[1])):
        if st > step or (n in TEMP and step >= 4):
            continue
        al = 1 if final or st == step else .3
        z = 3 if st == step else 2
        x1, y1 = xy(a)
        if k == "F":
            sensor = st == 4 and n[:2] in ("C+", "C−", "T+", "T−")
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
        if (a[1] in "+-") != (b[1] in "+-"):      # деталь к шине: тело между шиной и рядом
            my = {True: 12.4, False: -1.2}[max(y1, y2) > 12] if len(set((a[0], b[0])) & set("TB")) == 1 else my
        if k == "D":
            ax.add_patch(Rectangle((mx - .4, my - .8), .8, 1.6, fc="#222", ec="black", alpha=al, zorder=z + 4))
            ax.add_patch(Rectangle((mx - .4, my + (.35 if y2 > y1 else -.65)), .8, .3, fc="#ddd", alpha=al, zorder=z + 5))
        elif k == "R":
            L, W = (2.3, .85)
            w, h = (L, W) if horiz else (W, L if abs(y1 - y2) > 2.5 else 1.9)
            ax.add_patch(FancyBboxPatch((mx - w / 2, my - h / 2), w, h, boxstyle="round,pad=.05", fc="#a9d3ec", ec="#4a7a99", alpha=al, zorder=z + 4))
            for i, c in enumerate(RES[v]):
                t = -.75 + i * .42
                q = (mx + t - .11, my - W / 2 - .03, .22, W + .06) if horiz else (mx - W / 2 - .03, my - t - .11, W + .06, .22)
                ax.add_patch(Rectangle(q[:2], q[2], q[3], fc=BAND[c], alpha=al, zorder=z + 5))
        else:
            small = abs(y1 - y2) == 1
            ax.add_patch(Circle((mx, my), .42 if small else .62, fc="#4a7fb5" if v == "100µ" else "#d98a3d", ec="#7a4a14", alpha=al, zorder=z + 4))
        lab = f"{n} {v}"
        kw = dict(fontsize=8.2, weight="bold", alpha=al, zorder=9, bbox=dict(fc="white", ec="none", pad=.6, alpha=.85 * al))
        if horiz:
            ax.text(mx, my + (-.95), lab, ha="center", va="center", **kw)
        elif abs(y1 - y2) == 1:
            ax.text(mx + .7, my, lab, ha="left", va="center", **kw)
        else:
            left = n in ("R9", "R4", "C2")
            ax.text(mx + (-.6 if left else .6), my + (-.95 if n == "R10" else .95 if n == "D2" else 0),
                    lab, ha="right" if left else "left", va="center", **kw)


STEPS = {
    1: ("Питание", "Сначала уберите ВСЕ старые провода, USB отключён. ESP32 и модуль AD620 оставьте на той макетке, где стоят. "
        "Мелкие детали собираем на второй, пустой. Минус C3 (светлая полоса на корпусе) – в «−». "
        "Отдельный провод: вывод 19 (VIN 5V) ESP32 – к Vin модуля. Это единственный провод с 5 В, в шины его НЕ втыкать.",
        "Подключите USB, чёрный щуп на «−». Шины «+» сверху и снизу: 3,3 В. Vin модуля: 4,5–5 В. "
        "Вывод V− модуля: примерно от −4 до −5 В, с минусом. Если что-то греется или цифры не те – отключить USB."),
    2: ("Вход усилителя", "RX 100 Ом временно заменяет катушку датчика, на шаге 4 его вынем. "
        "Флажки S+ и S− идут к модулю, флажки 25, 26, 27 – к ESP32.",
        "USB включён. Щупы на Vout и GND модуля. Крутите винт НОЛЬ (тот, что ближе к S+, на корпусе W103), "
        "пока не станет 0 В ± 0,2. Винт многооборотный, до 25 оборотов. Не доходит до нуля – убавьте усиление вторым винтом (W104)."),
    3: ("Сигнал в ESP32", "У диодов важна полоска: у D1 она в сторону «+», у D2 – в сторону ряда 37 сверху. "
        "Провод 35 подключайте последним, после измерения справа.",
        "Ряд 32 сверху: 1,5–1,8 В, тогда подключите провод 35. В мониторе порта (115200) нажмите EN и наберите test. "
        "Крутите винт УСИЛЕНИЕ (W104), пока не появится ХОРОШО. Частота должна быть 800 Гц. Потом снова проверьте ноль, как на шаге 2."),
    4: ("Датчик", "Выньте RX (100 Ом). Прозвоните датчик мультиметром: катушка обычно 50–200 Ом, термистор около 3 кОм. "
        "C+ и C− – катушка, T+ и T− – термистор. Цвета у вашего датчика могут отличаться. Экран – в «−».",
        "Команда read: температура похожа на комнатную. Команда scan: в одном диапазоне появится частота. "
        "Команда monitor: частота стоит на месте. Слегка нажмите на датчик – частота меняется, отпустите – возвращается."),
}
LAST = len(STEPS)
NEED = ("Берём из того, что у вас есть", [
    ("Плата ESP32 на 38 выводов (ESP-32D)", "1"), ("Синий модуль AD620", "1"), ("Макетная плата на 830 точек (снимите с неё Arduino Nano)", "1"),
    ("47 Ом  R1, R2", "2"), ("100 Ом  RX", "1"), ("2,2 кОм  R3", "1"), ("10 кОм  R9, R10, R14", "3"),
    ("100 кОм  R5, R6", "2"), ("1 МОм  R4", "1"),
    ("10 нФ  [103]  C2", "1"), ("100 нФ  [104]  C1, C4", "2"), ("100 мкФ 16 В  C3", "1"),
    ("Диод 1N5819  D1, D2", "2"), ("Провода-перемычки, мультиметр, кабель USB-C", "")])


CNAME = {RED: "красный", BLK: "чёрный", BLU: "синий", GRN: "зелёный", ORG: "оранжевый", VIO: "фиолетовый"}


def hole(h):
    r, c = split(h)
    return h if len(r) == 1 else ("верхний " if r[0] == "T" else "нижний ") + ("«+»" if r[1] == "+" else "«−»")


SENSOR = {"C+ красный", "C− чёрный", "T+ зелёный", "T− белый"}


def placement(step):
    out = []
    for st, k, n, a, b, v, _ in P:
        if st != step:
            continue
        if k == "D":
            out.append((1, f"{n} {v}: {hole(a)} — {hole(b)} (полоска здесь)"))
        elif k in "RC":
            out.append((1, f"{n} {v}: {hole(a)} — {hole(b)}"))
        elif k == "W":
            out.append((2, f"провод {CNAME[v]}: {hole(a)} — {hole(b)}"))
        else:
            to = f"датчик {n}" if st == 4 and n in SENSOR else f"модуль AD620, {MODULE[n]}" if n in MODULE else \
                f"ESP32, вывод {ESP[n]} ({n if not n.isdigit() else 'GPIO' + n})"
            out.append((3, f"{hole(a)} — {to}"))
    if step == 1:
        out.append((3, "ESP32, вывод 19 (5V) — модуль, Vin"))
    if step == LAST:
        out.append((0, "вынуть RX 100 Ом (c11 — c15)"))
    return [t for _, t in sorted(out, key=lambda x: x[0])]


def page(step):
    fig = plt.figure(figsize=(16, 12.2), facecolor="white")
    ax = fig.add_axes([.005, .40, .99, .55]); draw(ax, step, step > LAST)
    if step > LAST:
        fig.text(.02, .96, "Готовая сборка целиком", fontsize=24, weight="bold")
        rows = ["Квадратные флажки с цифрами – GPIO на ESP32; S+, S−, Vout, GND модуля – выводы AD620; скруглённые – провода датчика.",
                "Мимо макетки идёт один провод: вывод 19 (VIN 5V) ESP32 – Vin модуля.",
                "Питание только от USB, датчик на коротком кабеле и в помещении: защиты от грозы здесь нет.",
                "Сообщение «DS3231 не отвечает» и флаг 8 в данных – это нормально, часов в сборке нет."]
        for i, t in enumerate(rows):
            fig.text(.02, .34 - i * .035, t, fontsize=15)
        return fig
    t, do, chk = STEPS[step]
    fig.text(.02, .96, f"Шаг {step} из {LAST}. {t}", fontsize=24, weight="bold")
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
    fig = plt.figure(figsize=(16, 12.2), facecolor="white")
    fig.text(.03, .945, "SciBIM: тестовая сборка из ваших деталей", fontsize=27, weight="bold")
    fig.text(.03, .895, NEED[0], fontsize=18, weight="bold", color="#1455a4")
    for i, (a, b) in enumerate(NEED[1]):
        fig.text(.03, .862 - i * .029, f"{b + ' ×' if b else '     '}  {a}", fontsize=13.5)
    fig.text(.03, .43, "Перед началом", fontsize=18, weight="bold", color="#1455a4")
    rules = ["Прошейте ESP32, пока к ней ничего не подключено (README, раздел «Прошивка»).",
             "Детали и провода вставляйте только при отключённом USB. Блок 12 В и ZK-4KX не нужны и НЕ подключаются.",
             "Пять отверстий ряда a–e соединены между собой, f–j тоже. Через середину соединения нет. Адрес c25 = линия c, ряд 25.",
             "Важно попасть в свой ряд и свою половину; буква внутри половины может быть другой. Номер отверстия в шинах «+» и «−» не важен.",
             "Плата ESP32 и модуль остаются на своей макетке. Провод к ним втыкайте в свободное отверстие того же ряда, что и нужный вывод.",
             "Резисторы перед установкой проверяйте мультиметром: на синих корпусах цвета легко перепутать.",
             "Шаг не прошёл проверку – дальше не идите, пришлите фото и показания."]
    y = .397
    for r in rules:
        t = textwrap.fill(r, 135)
        fig.text(.03, y, "•", fontsize=13.5, va="top"); fig.text(.042, y, t, fontsize=13.5, va="top", linespacing=1.3)
        y -= .029 + .022 * t.count("\n") + .008
    fig.text(.03, .045, "Красный модуль TB6612, транзисторы и Arduino Nano в этой сборке не участвуют. TB6612 пригодится, если сигнал датчика окажется слабым.",
             fontsize=13, color="#555")

    ax = fig.add_axes([.42, .44, .57, .47]); ax.set_xlim(0, 32); ax.set_ylim(0, 21.5); ax.axis("off")
    ax.text(6.3, 21, "ESP32, разъём USB внизу", ha="center", fontsize=14, weight="bold")
    ax.add_patch(FancyBboxPatch((4.6, .8), 5.4, 19.3, boxstyle="round,pad=.1", fc="#2b2b2b"))
    ax.add_patch(Rectangle((5.5, 11.5), 3.6, 6.5, fc="#aaa")); ax.text(7.3, 14.7, "ESP-32D", ha="center", fontsize=11)
    ax.add_patch(Rectangle((6.3, 0), 2, 2, fc="#bbb")); ax.text(7.3, .9, "USB", ha="center", fontsize=9)
    use = {1: ("3V3", RED), 3: ("GPIO36", GRN), 6: ("GPIO35", GRN), 9: ("GPIO25", ORG), 10: ("GPIO26", BLU), 11: ("GPIO27", VIO),
           14: ("GND", BLK), 19: ("VIN 5V", "#a00000")}
    assert {n: ESP[k] for k, n in (("3V3", "3V3"), ("36", "36"), ("35", "35"), ("25", "25"), ("26", "26"), ("27", "27"), ("GND", "GND"))} \
        == {t.replace("GPIO", ""): p for p, (t, _) in use.items() if p != 19}
    for p in range(1, 20):
        y = 20.3 - p
        ax.add_patch(Circle((5, y), .22, fc=use[p][1] if p in use else "#888", ec="white", zorder=4))
        ax.add_patch(Circle((9.6, y), .22, fc="#888", ec="white"))
        if p in use:
            ax.text(4.2, y, f"{use[p][0]}  вывод {p}", ha="right", va="center", fontsize=11.5, color=use[p][1], weight="bold")
    ax.text(22.6, 21, "Модуль AD620 (винты сверху)", ha="center", fontsize=14, weight="bold")
    ax.add_patch(FancyBboxPatch((17.5, 3.4), 10, 14.6, boxstyle="round,pad=.1", fc="#17457c"))
    for i, (t, c, to) in enumerate((("S+", ORG, "ряд 11"), ("S−", BLU, "ряд 15"), ("GND", BLK, "«−»"), ("Vin", "#a00000", "5V ESP32"))):
        x = 19 + i * 2.35
        ax.add_patch(Circle((x, 17.2), .3, fc=c, ec="white")); ax.text(x, 16.1, t, color="white", ha="center", fontsize=11, weight="bold")
        ax.text(x, 18.8 + .85 * (i % 2), to, color=c, ha="center", fontsize=11, weight="bold"); ax.plot([x, x], [17.5, 18.6 + .85 * (i % 2)], color=c, lw=2)
    for x, t, w in ((18.1, "НОЛЬ", "W103"), (21.5, "УСИЛЕНИЕ", "W104")):
        ax.add_patch(Rectangle((x, 7), 3, 6.4, fc="#3f8fe0", ec="#0a2a55")); ax.add_patch(Circle((x + 1.5, 8.2), .7, fc="#d8b04a", ec="#7a5a10"))
        ax.plot([x + 1, x + 2], [7.9, 8.5], color="#7a5a10", lw=2)
        ax.text(x + 1.5, 11.4, w, ha="center", fontsize=11); ax.text(x + 1.5, 10, t, ha="center", fontsize=9.5 if len(t) > 5 else 11, weight="bold")
    for i, (t, c, to) in enumerate((("GND", "#888", ""), ("Vout", GRN, "ряд 25"), ("GND", "#888", ""), ("V−", "#888", "только измерить"))):
        x = 19 + i * 2.35
        ax.add_patch(Circle((x, 4.2), .3, fc=c, ec="white")); ax.text(x, 5.1, t, color="white", ha="center", fontsize=11, weight="bold")
        ax.text(x, 2.1, to, color=c if c == GRN else "#555", ha="center", fontsize=11, weight="bold")
    return fig


if __name__ == "__main__":
    verify()
    OUT.mkdir(parents=True, exist_ok=True)
    with PdfPages(OUT / "breadboard.pdf") as pdf:
        for name, f in [("0_parts", cover())] + [(f"step_{s}" if s <= LAST else "complete", page(s)) for s in range(1, LAST + 2)]:
            f.savefig(OUT / f"{name}.png", dpi=100)
            pdf.savefig(f)
            plt.close(f)
