// Запись журнала: 16 байт на измерение.
#pragma once
#include <stddef.h>
#include <stdint.h>

enum : uint8_t {
  FLAG_NO_SIGNAL = 1,    // струна не ответила
  FLAG_WEAK      = 2,    // точный проход не удался, частота с грубого прохода
  FLAG_THERM     = 4,    // обрыв/КЗ термистора
  FLAG_RTC       = 8,    // часы DS3231 недоступны или сброшены
  FLAG_NOISE     = 16,   // есть сигнал на входе без возбуждения (наводка)
};

struct __attribute__((packed)) Record {
  uint32_t time;     // секунды с 1970-01-01, в поясе, в котором выставлены часы
  uint32_t mHz;      // частота, 0.001 Гц
  int16_t  centiC;   // температура, 0.01 C; INT16_MIN = нет данных
  uint16_t residUs10;// СКО фронтов, 0.1 мкс
  uint16_t batMv;
  uint8_t  flags;
  uint8_t  crc;
};
static_assert(sizeof(Record) == 16, "Record must be 16 bytes");

inline uint8_t recCrc(const Record &r) {
  const uint8_t *p = (const uint8_t *)&r;
  uint8_t c = 0xFF;
  for (size_t i = 0; i < sizeof(Record) - 1; i++) {
    c ^= p[i];
    for (int b = 0; b < 8; b++) c = (c & 0x80) ? (c << 1) ^ 0x31 : c << 1;
  }
  return c;
}

// Календарь (алгоритм Howard Hinnant, days_from_civil).
inline int64_t daysFromCivil(int y, int m, int d) {
  y -= m <= 2;
  int64_t era = (y >= 0 ? y : y - 399) / 400;
  unsigned yoe = (unsigned)(y - era * 400);
  unsigned doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
  unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097 + (int64_t)doe - 719468;
}
inline uint32_t toEpoch(int y, int mo, int d, int h, int mi, int s) {
  return (uint32_t)(daysFromCivil(y, mo, d) * 86400 + h * 3600 + mi * 60 + s);
}
inline void fromEpoch(uint32_t t, int &y, int &mo, int &d, int &h, int &mi, int &s) {
  uint32_t sod = t % 86400;
  h = sod / 3600; mi = sod / 60 % 60; s = sod % 60;
  int64_t z = t / 86400 + 719468, era = z / 146097;
  unsigned doe = (unsigned)(z - era * 146097);
  unsigned yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
  unsigned doy = doe - (365 * yoe + yoe / 4 - yoe / 100), mp = (5 * doy + 2) / 153;
  d = doy - (153 * mp + 2) / 5 + 1;
  mo = mp < 10 ? mp + 3 : mp - 9;
  y = (int)(yoe + era * 400) + (mo <= 2);
}
