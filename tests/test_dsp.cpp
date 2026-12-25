// Симуляция на ПК: струна (резонатор) + качание частоты как в прошивке +
// усилитель с наводкой/шумом + компаратор с гистерезисом -> vwFitEdges().
// g++ -O2 -std=c++17 tests/test_dsp.cpp -o /tmp/t && /tmp/t
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>
#include "../firmware/vw_logger/record.h"
#include "../firmware/vw_logger/vw_dsp.h"

static int fails = 0;
#define CHECK(c, ...) do { if (!(c)) { fails++; printf("FAIL: " __VA_ARGS__); puts(""); } } while (0)

struct Sim {
  double f0, Q, scaleV;      // резонанс, добротность, В на входе на ед. скорости
  double humV, noiseV;       // дифф. 60 Гц и белый шум (СКО в полосе 5 кГц), В на входе
  double x = 0, v = 0, t = 0;
  std::mt19937 g{1};
  double bpH = 0, bpPrev = 0, bpL = 0, nz = 0;
  bool out = false;
  static constexpr double dt = 1e-6;

  void step(double drive) {
    double w = 2 * M_PI * f0;
    v += dt * (-w * w * x - w / Q * v + drive * w * w * 1e-3);
    x += dt * v;
    t += dt;
  }
  void sweep(double a, double b, double ms) {
    double T = ms / 1000, tt = 0; bool lv = false; double s = t;
    while (tt < T) {
      lv = !lv;
      tt += 0.5 / (a + (b - a) * tt / T);
      while (t - s < tt) step(lv ? 1 : -1);
    }
    for (int i = 0; i < 25000; i++) step(0);
  }
  // Тракт: INA G=101, полосовой G=-10 (339 Гц...4.8 кГц), триггер +-16 мВ.
  int listen(double ms, uint32_t *e, double jitUs) {
    std::normal_distribution<double> n(0, 1);
    int c = 0; double s = t;
    const double aH = exp(-2 * M_PI * 339 * dt), aL = 1 - exp(-2 * M_PI * 4800 * dt);
    while (t - s < ms / 1000 && c < VW_MAX_EDGES) {
      step(0);
      double nn = noiseV * n(g) * sqrt(0.5 / dt / 5000);
      double in = 101 * (scaleV * v + humV * sin(2 * M_PI * 60 * t) + nn);
      in = std::max(-1.5, std::min(1.5, in));
      bpH = aH * (bpH + in - bpPrev); bpPrev = in;
      bpL += aL * (10 * bpH - bpL);
      double o = std::max(-1.6, std::min(1.6, bpL));
      bool was = out;
      if (o > 0.0165) out = true; else if (o < -0.0165) out = false;
      if (out && !was) e[c++] = (uint32_t)((t * 1e6 + fabs(n(g)) * jitUs) * 80) + 0xFFF00000u;
    }
    return c;
  }
};

// Тракт тестовой сборки: AD620 с усилением 500 -> 100 нФ/5 кОм, 2,2 кОм/10 нФ -> АЦП 10 кГц.
struct AdcSim {
  Sim &s; double gain;
  std::mt19937 g{7};
  double v1 = 0, v2 = 0;               // напряжения на 100 нФ и 10 нФ
  void capture(int16_t *x, uint32_t *t, int n) {
    std::normal_distribution<double> r(0, 1);
    for (int i = 0; i < n; i++) {
      for (int k = 0; k < 100; k++) {
        s.step(0);
        double in = gain * (s.scaleV * s.v + s.humV * sin(2 * M_PI * 60 * s.t) +
                            s.noiseV * r(g) * sqrt(0.5 / Sim::dt / 5000));
        in = std::max(-4.0, std::min(3.4, in));
        double c = (in - v1 - v2) / 2200;
        v1 += c / 100e-9 * Sim::dt;
        v2 += (c - v2 / 5000) / 10e-9 * Sim::dt;
        v2 = std::max(-1.9, std::min(1.9, v2));
      }
      double raw = 1650 / 0.8 + v2 * 1000 / 0.8 + 10 * r(g);
      x[i] = (int16_t)std::max(0.0, std::min(4095.0, raw));
      t[i] = (uint32_t)((s.t * 1e6 + 2 * r(g)) * 240) + 0xFFF00000u;
    }
  }
};

static VwFit runAdc(Sim &s, double lo, double hi) {   // повторяет readWire() при HW_AD620
  static int16_t x[VW_MAX_SAMPLES], q[2000];
  static uint32_t t[VW_MAX_SAMPLES], qt[2000];
  AdcSim a{s, 500};
  a.capture(q, qt, 2000);
  auto pluck = [&](double f0, double f1, double sw, int n) {
    s.sweep(f0, f1, sw);
    a.capture(x, t, n);
    VwFit r = vwFitSamples(x, t, n, 240e6, f0, f1);
    if (r.ok && r.amp < 2.5 * vwToneAmp(q, qt, 2000, 240e6, r.freq)) r.ok = false;
    if (r.freq < f0 * 0.9 || r.freq > f1 * 1.1) r.ok = false;
    return r;
  };
  VwFit c = pluck(lo, hi, 400, 2500);
  if (!c.ok) return c;
  double h = std::max(30.0, c.freq * 0.04);
  VwFit b = pluck(c.freq - h, c.freq + h, 200, 6000);
  return b.ok ? b : c;
}

static VwFit run(Sim &s, double lo, double hi) {   // повторяет readWire()
  static uint32_t e[VW_MAX_EDGES];
  auto pluck = [&](double a, double b, double sw, double ls) {
    s.sweep(a, b, sw);
    int n = s.listen(ls, e, 3);
    VwFit r = vwFitEdges(e, n, 80e6);
    if (r.freq < a * 0.9 || r.freq > b * 1.1) r.ok = false;
    return r;
  };
  VwFit a = pluck(lo, hi, 400, 250);
  if (!a.ok) return a;
  double h = std::max(30.0, a.freq * 0.04);
  VwFit b = pluck(a.freq - h, a.freq + h, 200, 600);
  return b.ok ? b : a;
}

int main() {
  // Нормировка: амплитуда ~1 мВ после точного прохода при f0=800, Q=1000.
  Sim cal{800, 1000, 1, 0, 0};
  cal.sweep(768, 832, 200);
  double amp = 0;
  for (int i = 0; i < 2000; i++) { cal.step(0); amp = std::max(amp, fabs(cal.v)); }
  const double k = 1e-3 / amp;

  puts("f0      Q     сигнал hum    шум    ->  измерено    ошибка   СКО");
  struct Case { double f, Q, sig, hum, noise, lo, hi, tol; };
  for (Case c : std::vector<Case>{
         {450, 1000, 1, 0, 3e-6, 400, 1300, .05},   {800, 1000, 1, 0, 3e-6, 400, 1300, .05},
         {1250, 1000, 1, 0, 3e-6, 400, 1300, .05},  {800, 500, 1, .1e-3, 5e-6, 400, 1300, .15},
         {800, 1000, .5, .05e-3, 5e-6, 400, 1300, .05}, {812.345, 2000, 5, .1e-3, 5e-6, 400, 1300, .05},
         {2800, 1500, 1, .1e-3, 5e-6, 2200, 3600, .1}, {800, 1000, 20, 0, 5e-6, 400, 1300, .05}}) {
    Sim s{c.f, c.Q, k * c.sig, c.hum, c.noise};
    VwFit r = run(s, c.lo, c.hi);
    double fd = c.f * sqrt(1 - 0.25 / (c.Q * c.Q));
    printf("%-7.1f %-5.0f %4.1f мВ %3.0f мкВ %2.0f мкВ -> %9.4f Гц %+.4f %6.1f мкс n=%d %s\n", c.f, c.Q,
           c.sig, c.hum * 1e6, c.noise * 1e6, r.freq, r.freq - fd, r.residUs, r.used, r.ok ? "ok" : "НЕТ");
    CHECK(r.ok && fabs(r.freq - fd) < c.tol, "f=%.1f", c.f);
    Sim s2{c.f, c.Q, k * c.sig, c.hum, c.noise};
    r = runAdc(s2, c.lo, c.hi);
    printf("        АЦП + AD620:                  %9.4f Гц %+.4f %6.1f мкс %5.0f мВ %s\n",
           r.freq, r.freq - fd, r.residUs, r.amp * 0.8, r.ok ? "ok" : "НЕТ");
    CHECK(r.ok && fabs(r.freq - fd) < c.tol, "АЦП f=%.1f", c.f);
  }
  { Sim s{800, 1000, 0, 0, 5e-6}; CHECK(!run(s, 400, 1300).ok, "обрыв датчика принят за сигнал"); }
  { Sim s{800, 1000, 0, 2e-3, 5e-6}; CHECK(!run(s, 400, 1300).ok, "60 Гц приняты за сигнал"); }
  { Sim s{800, 1000, 0, 0, 100e-6}; CHECK(!run(s, 400, 1300).ok, "шум принят за сигнал"); }

  for (int seed = 1; seed <= 20; seed++) {
    Sim a{800, 1000, 0, 0, 5e-6}, b{800, 1000, 0, .5e-3, 5e-6}, c{800, 1000, 0, 0, 100e-6};
    a.g.seed(seed);
    CHECK(!runAdc(a, 400, 1300 + seed).ok, "АЦП: обрыв принят за сигнал");
    CHECK(!runAdc(b, 400, 1300 + seed).ok, "АЦП: 60 Гц приняты за сигнал");
    CHECK(!runAdc(c, 400, 1300 + seed).ok, "АЦП: шум принят за сигнал");
  }

  { // пропуски и лишние фронты
    std::vector<uint32_t> e; std::mt19937 g(2);
    for (int i = 0; i < 480; i++) {
      if (g() % 20 == 0) continue;
      e.push_back(i * 100000u + g() % 200);
      if (g() % 25 == 0) e.push_back(i * 100000u + 30000 + g() % 30000);
    }
    VwFit r = vwFitEdges(e.data(), e.size(), 80e6);
    CHECK(r.ok && fabs(r.freq - 800) < 0.01, "пропуски/помехи: %.4f", r.freq);
  }
  CHECK(fabs(vwThermC(3000) - 25) < 0.1, "термистор 3k: %.2f", vwThermC(3000));
  CHECK(fabs(vwThermC(9796) - 0) < 0.15, "термистор 9796: %.2f", vwThermC(9796));
  CHECK(toEpoch(2026, 12, 25, 14, 30, 5) == 1798209005u, "эпоха %u", toEpoch(2026, 12, 25, 14, 30, 5));
  for (uint32_t t = 1700000000u; t < 1900000000u; t += 86399 * 7) {
    int y, mo, d, h, mi, s; fromEpoch(t, y, mo, d, h, mi, s);
    if (toEpoch(y, mo, d, h, mi, s) != t) { CHECK(false, "календарь %u", t); break; }
  }
  { Record r = {1, 2, 3, 4, 5, 6, 0}; uint8_t c = recCrc(r); r.mHz ^= 1; CHECK(recCrc(r) != c, "crc"); }
  puts(fails ? "ЕСТЬ ОШИБКИ" : "Все проверки пройдены");
  return fails != 0;
}
