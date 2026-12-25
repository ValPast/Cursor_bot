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
  int used = 0;         // сколько фронтов (отсчётов) принято
  double amp = 0;       // амплитуда сигнала, единицы АЦП (только vwFitSamples)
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

// ---- Вариант с АЦП вместо компаратора (модуль AD620) ----

constexpr int VW_MAX_SAMPLES = 6000;

// Амплитуда тона f в записи. Окно Ханна подавляет соседние частоты.
// Моменты отсчётов берутся фактические, а не расчётные.
inline void vwTone(const int16_t *x, const uint32_t *t, int from, int n, uint32_t t0,
                   double tps, double mean, double f, double &re, double &im) {
  const double cyc = f / tps;
  float a = 0, b = 0, ws = 0;
  for (int i = 0; i < n; i++) {
    float w = 0.5f - 0.5f * cosf(2 * (float)M_PI * (i + 0.5f) / n);
    double k = (double)(uint32_t)(t[from + i] - t0) * cyc;
    float ph = 2 * (float)M_PI * (float)(k - floor(k));
    float v = (float)(x[from + i] - mean) * w;
    a += v * cosf(ph); b -= v * sinf(ph); ws += w;
  }
  re = 2 * a / ws; im = 2 * b / ws;
}

inline double vwMean(const int16_t *x, int n) {
  double s = 0;
  for (int i = 0; i < n; i++) s += x[i];
  return s / n;
}

inline double vwToneAmp(const int16_t *x, const uint32_t *t, int n, double tps, double f) {
  double re, im;
  vwTone(x, t, 0, n, t[0], tps, vwMean(x, n), f, re, im);
  return sqrt(re * re + im * im);
}

// Частота струны по отсчётам АЦП: пик спектра в [f0, f1], затем набег фазы
// по коротким отрезкам и взвешенная прямая фаза(время).
inline VwFit vwFitSamples(const int16_t *x, const uint32_t *t, int n, double tps,
                          double f0, double f1) {
  VwFit r;
  if (n > VW_MAX_SAMPLES) n = VW_MAX_SAMPLES;
  if (n < 1000) return r;
  const double mean = vwMean(x, n);
  const double dur = (double)(uint32_t)(t[n - 1] - t[0]) / tps, dt = dur / (n - 1);
  if (f1 > 0.45 / dt) f1 = 0.45 / dt;
  if (f1 <= f0) return r;

  static float w[VW_MAX_SAMPLES], p[2048];
  for (int i = 0; i < n; i++)
    w[i] = (float)(x[i] - mean) * (0.5f - 0.5f * cosf(2 * (float)M_PI * i / n));
  const double step = std::max(0.5 / dur, (f1 - f0) / 2000);
  int bins = (int)((f1 - f0) / step) + 1, best = 0;
  for (int k = 0; k < bins; k++) {          // алгоритм Гёрцеля
    double om = 2 * M_PI * (f0 + k * step) * dt;
    float c = (float)cos(om), s = (float)sin(om), cr = 1, ci = 0, a = 0, b = 0;
    for (int i = 0; i < n; i++) {
      a += w[i] * cr; b += w[i] * ci;
      float q = cr * c - ci * s; ci = cr * s + ci * c; cr = q;
    }
    p[k] = a * a + b * b;
    if (p[k] > p[best]) best = k;
  }
  const double f = f0 + best * step, peak = p[best];
  std::nth_element(p, p + bins / 2, p + bins);
  const bool sharp = peak > 25 * (double)p[bins / 2];   // амплитуда в 5 раз выше фона

  const int len = (int)(0.040 / dt), hop = len / 2;
  double ph[64], tm[64], wt[64], prev = 0;
  int m = 0;
  for (int i = 0; i + len <= n && m < 64; i += hop, m++) {
    double re, im;
    vwTone(x, t, i, len, t[0], tps, mean, f, re, im);
    double q = atan2(im, re);
    if (m) q += 2 * M_PI * floor((prev - q) / (2 * M_PI) + 0.5);
    prev = ph[m] = q;
    tm[m] = (double)(uint32_t)(t[i + hop] - t[0]) / tps;
    wt[m] = re * re + im * im;
    r.amp = std::max(r.amp, sqrt(wt[m]));
  }
  double sw = 0, st = 0, sp = 0, sxx = 0, sxy = 0, se = 0;
  for (int i = 0; i < m; i++) { sw += wt[i]; st += wt[i] * tm[i]; sp += wt[i] * ph[i]; }
  if (m < 4 || !(sw > 0)) return r;
  st /= sw; sp /= sw;
  for (int i = 0; i < m; i++) {
    sxx += wt[i] * (tm[i] - st) * (tm[i] - st);
    sxy += wt[i] * (tm[i] - st) * (ph[i] - sp);
  }
  const double sl = sxy / sxx;
  for (int i = 0; i < m; i++) {
    double e = ph[i] - sp - sl * (tm[i] - st);
    se += wt[i] * e * e;
  }
  const double rms = sqrt(se / sw);
  r.freq = f + sl / (2 * M_PI);
  r.residUs = rms / (2 * M_PI * r.freq) * 1e6;
  r.used = n;
  r.ok = sharp && rms < 0.35 && r.amp > 3;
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
