// Математика струнного датчика. Без Arduino-зависимостей: тестируется на ПК (tests/).
#pragma once
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <algorithm>

struct VwFit {
  bool ok = false;
  double freq = 0;      // Гц
  double residUs = 0;   // СКО фронтов от идеальной сетки, мкс (качество сигнала)
  int used = 0;         // сколько фронтов принято
};

constexpr int VW_MAX_EDGES = 1024;
constexpr int VW_MIN_EDGES = 64;

// Частота по моментам нарастающих фронтов: каждому фронту присваивается номер
// периода, затем прямая t = t0 + n*T методом наименьших квадратов.
// Пропущенные фронты допустимы, лишние (помехи) отбрасываются.
// ticks может переполняться: берутся разности uint32_t от первого фронта.
inline VwFit vwFitEdges(const uint32_t *ticks, int count, double ticksPerSec) {
  VwFit r;
  if (count < VW_MIN_EDGES) return r;
  if (count > VW_MAX_EDGES) count = VW_MAX_EDGES;

  static uint32_t d[VW_MAX_EDGES];
  for (int i = 1; i < count; i++) d[i - 1] = ticks[i] - ticks[i - 1];
  std::nth_element(d, d + (count - 1) / 2, d + count - 1);
  double T = d[(count - 1) / 2];
  if (T <= 0) return r;

  // Якорь - первый фронт, за которым следует нормальный период.
  int a = -1;
  for (int i = 0; i + 1 < count; i++) {
    double dt = (double)(uint32_t)(ticks[i + 1] - ticks[i]);
    if (fabs(dt - T) < 0.1 * T) { a = i; break; }
  }
  if (a < 0) return r;

  static float ns[VW_MAX_EDGES];
  static double ts[VW_MAX_EDGES];
  int m = 0;
  ns[0] = 0; ts[0] = 0; m = 1;
  for (int i = a + 1; i < count; i++) {
    double t = (double)(uint32_t)(ticks[i] - ticks[a]);
    double k = (t - ts[m - 1]) / T;
    double kr = floor(k + 0.5);
    if (kr < 1 || fabs(k - kr) > 0.2) continue;   // лишний фронт
    ns[m] = ns[m - 1] + (float)kr;
    ts[m] = t;
    m++;
  }

  double b = T, c = 0, rms = 0;
  double limit = INFINITY;
  int used = 0;
  for (int pass = 0; pass < 2; pass++) {
    double sn = 0, st = 0; used = 0;
    for (int i = 0; i < m; i++) {
      if (fabs(ts[i] - (c + b * ns[i])) > limit) continue;
      sn += ns[i]; st += ts[i]; used++;
    }
    if (used < VW_MIN_EDGES) return r;
    double mn = sn / used, mt = st / used, sxx = 0, sxy = 0;
    for (int i = 0; i < m; i++) {
      if (fabs(ts[i] - (c + b * ns[i])) > limit) continue;
      sxx += (ns[i] - mn) * (ns[i] - mn);
      sxy += (ns[i] - mn) * (ts[i] - mt);
    }
    double nb = sxy / sxx, nc = mt - nb * mn, se = 0;
    for (int i = 0; i < m; i++) {
      if (fabs(ts[i] - (c + b * ns[i])) > limit) continue;
      double e = ts[i] - (nc + nb * ns[i]);
      se += e * e;
    }
    b = nb; c = nc; rms = sqrt(se / used);
    limit = 3 * rms + 2;
  }

  r.freq = ticksPerSec / b;
  r.residUs = rms / ticksPerSec * 1e6;
  r.used = used;
  // Настоящая струна даёт ровную сетку; шум - нет.
  r.ok = used >= 0.7 * count && rms < 0.08 * b;
  return r;
}

// "Digits" большинства считывателей: f^2 / 1000.
inline double vwDigits(double f) { return f * f * 1e-3; }

// Термистор 3 кОм при 25 C (кривая YSI 44005), Стейнхарт-Харт.
inline double vwThermC(double ohm) {
  if (!(ohm > 0)) return NAN;
  double l = log(ohm);
  return 1.0 / (1.4051e-3 + 2.369e-4 * l + 1.019e-7 * l * l * l) - 273.2;
}
