// Автономный логгер струнного вибрационного датчика.
// Проснуться -> возбудить струну -> измерить частоту и температуру ->
// записать во внутреннюю flash -> уснуть до следующей отметки времени.
//
// Вариант схемы выбирается в config.h (HW_AD620). Внешние библиотеки не нужны.
// Нажмите RST: логгер сделает замер, мигнёт светодиодом (3 коротких = струна
// отвечает, 1 длинный = нет) и 60 с будет ждать команд в Serial 115200.

#include <Arduino.h>
#include <LittleFS.h>
#include <Preferences.h>
#include <Wire.h>
#include <esp_sleep.h>
#include <sys/time.h>
#include "config.h"
#include "record.h"
#include "vw_dsp.h"

static const char *LOG_PATH = "/log.bin";
constexpr uint8_t DS3231_ADDR = 0x68;

struct Settings {
  uint32_t interval;
  float fmin, fmax, gf;
} cfg;

RTC_DATA_ATTR static uint32_t nextWake = 0;  // переживает глубокий сон
static Preferences prefs;
static bool fsOk = false;

// ---------------------------------------------------------------- настройки

static void loadSettings() {
  prefs.begin("vw", false);
  cfg.interval = prefs.getUInt("int", DEF_INTERVAL_S);
  cfg.fmin = prefs.getFloat("fmin", DEF_FMIN);
  cfg.fmax = prefs.getFloat("fmax", DEF_FMAX);
  cfg.gf = prefs.getFloat("gf", DEF_GF);
}

// ------------------------------------------------- питание аналоговой части

static void analogOn() {
  pinMode(PIN_EXC_A, INPUT);
  pinMode(PIN_EXC_B, INPUT);
  digitalWrite(PIN_PWR_N, LOW);
  pinMode(PIN_PWR_N, OUTPUT);
  digitalWrite(PIN_PWR_N, LOW);
  delay(120);  // заряд опор и разделительных ёмкостей
  Wire.begin(PIN_SDA, PIN_SCL, 100000);
  Wire.setTimeOut(50);
}

static void analogOff() {
  Wire.end();
  pinMode(PIN_SDA, INPUT);
  pinMode(PIN_SCL, INPUT);
  pinMode(PIN_EXC_A, INPUT);
  pinMode(PIN_EXC_B, INPUT);
  pinMode(PIN_PWR_N, INPUT);  // R16 закрывает транзистор
}

// -------------------------------------------------------------- часы DS3231

static uint8_t bcd(int v) { return (v / 10 << 4) | (v % 10); }
static int unbcd(uint8_t v) { return (v >> 4) * 10 + (v & 15); }

static bool rtcRegs(uint8_t reg, uint8_t *buf, int n) {
  Wire.beginTransmission(DS3231_ADDR);
  Wire.write(reg);
  if (Wire.endTransmission() != 0) return false;
  if (Wire.requestFrom((int)DS3231_ADDR, n) != n) return false;
  for (int i = 0; i < n; i++) buf[i] = Wire.read();
  return true;
}

static bool rtcRead(uint32_t &t) {
  uint8_t b[7], st;
  if (!rtcRegs(0x0F, &st, 1) || (st & 0x80)) return false;  // OSF: часы стояли
  if (!rtcRegs(0x00, b, 7)) return false;
  t = toEpoch(2000 + unbcd(b[6]), unbcd(b[5] & 0x1F), unbcd(b[4]),
              unbcd(b[2] & 0x3F), unbcd(b[1]), unbcd(b[0] & 0x7F));
  return true;
}

static bool rtcWrite(int y, int mo, int d, int h, int mi, int s) {
  int dow = (int)((daysFromCivil(y, mo, d) + 3) % 7) + 1;  // 1 = понедельник
  Wire.beginTransmission(DS3231_ADDR);
  Wire.write((uint8_t)0x00);
  for (int v : {s, mi, h, dow, d, mo, y - 2000}) Wire.write(bcd(v));
  if (Wire.endTransmission() != 0) return false;
  Wire.beginTransmission(DS3231_ADDR);
  Wire.write((uint8_t)0x0F);
  Wire.write((uint8_t)0x00);  // сброс OSF, выход 32 кГц выключен
  return Wire.endTransmission() == 0;
}

// Время от DS3231, а при его отказе - от внутренних часов ESP32.
static uint32_t nowTime(bool &rtcOk) {
  uint32_t t;
  rtcOk = rtcRead(t);
  if (rtcOk) {
    timeval tv = {(time_t)t, 0};
    settimeofday(&tv, nullptr);
    return t;
  }
  return (uint32_t)time(nullptr);
}

// --------------------------------------------------------- струнный датчик

#if !HW_AD620
static uint32_t edgeBuf[VW_MAX_EDGES];
static volatile int edgeCount = 0;

static void IRAM_ATTR onEdge() {
  uint32_t c = ESP.getCycleCount();
  int n = edgeCount;
  if (n < VW_MAX_EDGES) {
    edgeBuf[n] = c;
    edgeCount = n + 1;
  }
}

// Слушаем компаратор не дольше ms миллисекунд.
static int listen(uint32_t ms) {
  edgeCount = 0;
  attachInterrupt(digitalPinToInterrupt(PIN_SIG), onEdge, RISING);
  uint32_t t0 = millis();
  while (millis() - t0 < ms && edgeCount < VW_MAX_EDGES) delay(1);
  detachInterrupt(digitalPinToInterrupt(PIN_SIG));
  return edgeCount;
}
#else
constexpr int QUIET_N = 2000;          // 0,2 с тишины перед возбуждением
constexpr uint32_t SAMPLE_US = 100;    // 10 кГц
static int16_t smp[VW_MAX_SAMPLES], quiet[QUIET_N];
static uint32_t smpT[VW_MAX_SAMPLES], quietT[QUIET_N];

// Отсчёты АЦП с фактическими моментами времени.
static void capture(int16_t *x, uint32_t *t, int n) {
  const uint32_t step = SAMPLE_US * getCpuFrequencyMhz();
  analogRead(PIN_SIG);                 // первая настройка канала медленная
  uint32_t next = ESP.getCycleCount();
  for (int i = 0; i < n; i++) {
    while ((int32_t)(ESP.getCycleCount() - next) < 0) {}
    t[i] = ESP.getCycleCount();
    x[i] = analogRead(PIN_SIG);
    next = t[i] + step;
  }
}

static float rmsMv(const int16_t *x, int n) {
  double m = vwMean(x, n), s = 0;
  for (int i = 0; i < n; i++) s += (x[i] - m) * (x[i] - m);
  return sqrt(s / n) * MV_PER_LSB;
}
#endif
static float lastMv = 0;               // амплитуда последнего замера на входе АЦП

// Противофазный меандр с линейно растущей частотой, затем выводы - в воздух.
static void sweep(float f0, float f1, uint32_t ms) {
  digitalWrite(PIN_EXC_A, LOW);
  digitalWrite(PIN_EXC_B, LOW);
  pinMode(PIN_EXC_A, OUTPUT);
  pinMode(PIN_EXC_B, OUTPUT);
  const double total = ms * 1000.0;
  const uint32_t t0 = micros();
  double t = 0;
  bool level = false;
  while (t < total) {
    level = !level;
    digitalWrite(PIN_EXC_A, level);
    digitalWrite(PIN_EXC_B, !level);
    t += 500000.0 / (f0 + (f1 - f0) * (t / total));
    while ((double)(uint32_t)(micros() - t0) < t) {}
  }
  pinMode(PIN_EXC_A, INPUT);
  pinMode(PIN_EXC_B, INPUT);
  delay(25);  // успокоение катушки и усилителя
}

static VwFit pluck(float f0, float f1, uint32_t sweepMs, uint32_t listenMs) {
  sweep(f0, f1, sweepMs);
#if HW_AD620
  const double tps = getCpuFrequencyMhz() * 1e6;
  int n = min((int)(listenMs * 1000 / SAMPLE_US), VW_MAX_SAMPLES);
  capture(smp, smpT, n);
  VwFit r = vwFitSamples(smp, smpT, n, tps, f0, f1);
  lastMv = r.amp * MV_PER_LSB;
  // То, что звучало и до возбуждения, - наводка, а не струна.
  if (r.ok && r.amp < 2.5 * vwToneAmp(quiet, quietT, QUIET_N, tps, r.freq)) r.ok = false;
#else
  int n = listen(listenMs);
  VwFit r = vwFitEdges(edgeBuf, n, getCpuFrequencyMhz() * 1e6);
#endif
  if (r.freq < f0 * 0.9 || r.freq > f1 * 1.1) r.ok = false;
  return r;
}

// Грубый проход по всему диапазону, затем точный возле найденной частоты.
static VwFit readWire(float f0, float f1, uint8_t &flags) {
#if HW_AD620
  capture(quiet, quietT, QUIET_N);
  if (rmsMv(quiet, QUIET_N) > 300) flags |= FLAG_NOISE;
#else
  if (listen(60) > 12) flags |= FLAG_NOISE;
#endif
  VwFit a = pluck(f0, f1, 400, 250);
  if (!a.ok) {
    flags |= FLAG_NO_SIGNAL;
    return a;
  }
  float half = max(30.0, a.freq * 0.04);
  VwFit b = pluck(a.freq - half, a.freq + half, 200, 600);
  if (b.ok) return b;
  flags |= FLAG_WEAK;
  return a;
}

// ----------------------------------------------------- термистор и батарея

static float avgMv(int pin) {
  uint32_t s = 0, n = 0, t0 = millis();
  // С АЦП на сигнальном выводе усредняем целое число периодов сети.
  do { s += analogReadMilliVolts(pin); n++; } while (n < 32 || (HW_AD620 && millis() - t0 < 100));
  return (float)s / n;
}

static float readThermC() {
  float va = 2 * avgMv(PIN_VMID), v = avgMv(PIN_THERM);
  if (va < 2000 || v < 0.02f * va || v > 0.95f * va) return NAN;
  return vwThermC(R_THERM_REF * v / (va - v));
}

static uint16_t readBatMv() { return PIN_VBAT < 0 ? 0 : (uint16_t)(2 * avgMv(PIN_VBAT)); }

static bool batteryLow() {
  uint16_t mv = readBatMv();
  return mv > BAT_PRESENT_MV && mv < BAT_MIN_MV;
}

// ------------------------------------------------------------------ журнал

static void mountLog() {
  fsOk = LittleFS.begin(false);
  // Форматируем только самый первый раз. Если раздел с данными однажды не
  // смонтировался, молча стирать его нельзя.
  if (!fsOk && !prefs.getBool("fmt", false)) fsOk = LittleFS.begin(true);
  if (fsOk && !prefs.getBool("fmt", false)) prefs.putBool("fmt", true);
}

static size_t logCapacity() { return LittleFS.totalBytes() - 65536; }

static bool appendRecord(Record r) {
  if (!fsOk) return false;
  r.crc = recCrc(r);
  File f = LittleFS.open(LOG_PATH, "a");
  if (!f) return false;
  bool ok = f.size() + sizeof r <= logCapacity() &&
            f.write((const uint8_t *)&r, sizeof r) == sizeof r;
  f.close();
  return ok;
}

static size_t logCount() {
  if (!fsOk || !LittleFS.exists(LOG_PATH)) return 0;
  File f = LittleFS.open(LOG_PATH, "r");
  size_t n = f.size() / sizeof(Record);
  f.close();
  return n;
}

static void printHeader() {
  Serial.println("time,freq_hz,digits,strain_ue,temp_c,resid_us,bat_v,flags");
}

static void printRecord(const Record &r) {
  int y, mo, d, h, mi, s;
  fromEpoch(r.time, y, mo, d, h, mi, s);
  double f = r.mHz / 1000.0;
  Serial.printf("%04d-%02d-%02d %02d:%02d:%02d,", y, mo, d, h, mi, s);
  if (r.flags & FLAG_NO_SIGNAL) Serial.print(",,,");
  else if (cfg.gf > 0) Serial.printf("%.3f,%.2f,%.2f,", f, vwDigits(f), cfg.gf * vwDigits(f));
  else Serial.printf("%.3f,%.2f,,", f, vwDigits(f));
  if (r.centiC != INT16_MIN) Serial.printf("%.2f", r.centiC / 100.0);
  Serial.printf(",%.1f,%.3f,%u\n", r.residUs10 / 10.0, r.batMv / 1000.0, r.flags);
}

static Record measure() {
  Record r = {};
  bool rtcOk;
  r.time = nowTime(rtcOk);
  if (!rtcOk) r.flags |= FLAG_RTC;
  float tc = readThermC();
  if (isnan(tc)) { r.flags |= FLAG_THERM; r.centiC = INT16_MIN; }
  else r.centiC = (int16_t)lroundf(tc * 100);
  r.batMv = readBatMv();
  uint8_t fl = 0;
  VwFit w = readWire(cfg.fmin, cfg.fmax, fl);
  r.flags |= fl;
  if (w.ok) r.mHz = (uint32_t)llround(w.freq * 1000);
  r.residUs10 = (uint16_t)min(65535.0, w.residUs * 10);
  return r;
}

// --------------------------------------------------------------------- сон

static void deepSleep(uint32_t seconds) {
  analogOff();
  if (fsOk) LittleFS.end();
  Serial.flush();
  esp_sleep_enable_timer_wakeup((uint64_t)seconds * 1000000ULL);
  esp_deep_sleep_start();
}

// Сон до следующей ровной отметки (:00, :05, :10 ... для 5 минут).
static void sleepToNextSlot() {
  bool ok;
  uint32_t now = nowTime(ok);
  nextWake = (now / cfg.interval + 1) * cfg.interval;
  if (nextWake - now < 3 && cfg.interval > 10) nextWake += cfg.interval;
  deepSleep(nextWake - now);
}

// Внутренний таймер ESP32 неточен: если проснулись раньше срока, доспать.
static void waitForSlot() {
  bool ok;
  uint32_t now = nowTime(ok);
  if (!ok || nextWake <= now || nextWake - now > cfg.interval) return;
  uint32_t left = nextWake - now;
  if (left > 3) deepSleep(left);
  while (left > 0 && left <= 3) {
    delay(50);
    now = nowTime(ok);
    left = (ok && nextWake > now) ? nextWake - now : 0;
  }
}

// ----------------------------------------------------------------- консоль

static void printHelp() {
  Serial.println(
      "Команды:\n"
      "  status               состояние и настройки\n"
      "  read                 один замер (без записи)\n"
      "  monitor              замеры подряд, любая клавиша - стоп\n"
      "  scan                 поиск неизвестного датчика по диапазонам\n"
      "  noise                уровень наводок без возбуждения\n"
#if HW_AD620
      "  test                 проверка усилителя: вместо катушки резистор 100 Ом\n"
#endif
      "  settime ГГГГ-ММ-ДД чч:мм:сс\n"
      "  interval <секунды>   период записи, 10...86400\n"
      "  range <Гц> <Гц>      диапазон возбуждения, 300...4000\n"
      "  gf <число>           мкε на digit из паспорта, 0 = выкл\n"
      "  dump                 журнал в CSV\n"
      "  erase yes            стереть журнал\n"
      "  start                уснуть и начать запись");
}

static void printStatus() {
  bool ok;
  uint32_t t = nowTime(ok);
  int y, mo, d, h, mi, s;
  fromEpoch(t, y, mo, d, h, mi, s);
  Serial.printf("Время:    %04d-%02d-%02d %02d:%02d:%02d%s\n", y, mo, d, h, mi, s,
                ok ? "" : "  (DS3231 не отвечает или не выставлен: settime)");
  Serial.printf("Батарея:  %.2f В\n", readBatMv() / 1000.0);
  Serial.printf("Питание аналоговой части: %.2f В\n", 2 * avgMv(PIN_VMID) / 1000);
  Serial.printf("Период:   %lu с\n", (unsigned long)cfg.interval);
  Serial.printf("Диапазон: %.0f-%.0f Гц\n", cfg.fmin, cfg.fmax);
  Serial.printf("GF:       %.5f мкε/digit%s\n", cfg.gf, cfg.gf > 0 ? "" : " (не задан)");
  if (fsOk) {
    size_t n = logCount(), cap = logCapacity() / sizeof(Record);
    Serial.printf("Журнал:   %u из %u записей\n", (unsigned)n, (unsigned)cap);
  } else {
    Serial.println("Журнал:   ОШИБКА, память не монтируется (erase yes - форматировать)");
  }
}

static void dumpLog() {
  printHeader();
  size_t bad = 0, n = 0;
  if (fsOk && LittleFS.exists(LOG_PATH)) {
    File f = LittleFS.open(LOG_PATH, "r");
    Record r;
    while (f.read((uint8_t *)&r, sizeof r) == sizeof r) {
      if (recCrc(r) != r.crc) { bad++; continue; }
      printRecord(r);
      n++;
    }
    f.close();
  }
  Serial.printf("#END records=%u bad=%u\n", (unsigned)n, (unsigned)bad);
}

static void printLive() {
  printRecord(measure());
  if (HW_AD620) Serial.printf("   сигнал около %.0f мВ\n", lastMv);
}

#if HW_AD620
static void showNoise() {
  capture(quiet, quietT, QUIET_N);
  double tps = getCpuFrequencyMhz() * 1e6;
  Serial.printf("Наводка: всего %.0f мВ, из них 60 Гц %.0f мВ, 50 Гц %.0f мВ. Середина %.2f В (нужно 1.5-1.8)\n",
                rmsMv(quiet, QUIET_N), vwToneAmp(quiet, quietT, QUIET_N, tps, 60) * MV_PER_LSB,
                vwToneAmp(quiet, quietT, QUIET_N, tps, 50) * MV_PER_LSB, avgMv(PIN_VMID) / 1000);
}

// Известный сигнал 800 Гц на вход усилителя: проверяет весь тракт без датчика.
static void selfTest() {
  while (Serial.available()) Serial.read();
  Serial.println("Вместо катушки должен стоять резистор 100 Ом. Любая клавиша - стоп.");
  digitalWrite(PIN_EXC_B, LOW);
  pinMode(PIN_EXC_B, OUTPUT);
  ledcAttach(PIN_TEST, 800, 8);
  ledcWrite(PIN_TEST, 128);
  while (!Serial.available()) {
    delay(200);
    capture(smp, smpT, 3000);
    VwFit r = vwFitSamples(smp, smpT, 3000, getCpuFrequencyMhz() * 1e6, 700, 900);
    float mv = r.amp * MV_PER_LSB, g = mv / TEST_MV_PER_GAIN;
    if (!r.ok) Serial.println("нет сигнала 800 Гц");
    else Serial.printf("%.2f Гц, %.0f мВ, усиление около %.0f %s\n", r.freq, mv, g,
                       g < 300 ? "- прибавьте" : g > 700 ? "- убавьте" : "- ХОРОШО");
  }
  while (Serial.available()) Serial.read();
  ledcDetach(PIN_TEST);
  pinMode(PIN_TEST, INPUT);
  pinMode(PIN_EXC_B, INPUT);
}
#endif

static void scanBands() {
  const float bands[][2] = {{400, 750}, {700, 1300}, {1200, 2300}, {2200, 3600}};
  for (auto &b : bands) {
    uint8_t fl = 0;
    if (HW_AD620) delay(1500);         // струна должна затихнуть
    VwFit r = readWire(b[0], b[1], fl);
    Serial.printf("%4.0f-%4.0f Гц: ", b[0], b[1]);
    if (r.ok) Serial.printf("%.3f Гц, разброс %.1f мкс, сигнал %.0f мВ%s\n", r.freq, r.residUs,
                            lastMv, fl & FLAG_NOISE ? ", НАВОДКА" : "");
    else Serial.println("нет ответа");
  }
  Serial.println(HW_AD620 ? "Верный диапазон - с наибольшим сигналом. Задайте его: range <Гц> <Гц>" :
                 "Верный диапазон - с наименьшим разбросом. Задайте его: range <Гц> <Гц>");
}

// true = закончить консоль и начать запись
static bool runCommand(String line) {
  line.trim();
  int y, mo, d, h, mi, s;
  float a, b;
  if (line == "status") printStatus();
  else if (line == "read") { printHeader(); printLive(); }
  else if (line == "monitor") {
    printHeader();
    while (Serial.available()) Serial.read();
    while (!Serial.available()) { printLive(); delay(HW_AD620 ? 1500 : 500); }
    while (Serial.available()) Serial.read();
  }
  else if (line == "scan") scanBands();
#if HW_AD620
  else if (line == "noise") showNoise();
  else if (line == "test") selfTest();
#else
  else if (line == "noise") {
    int n = listen(1000);
    Serial.printf("Фронтов за 1 с без возбуждения: %d%s\n", n,
                  n >= VW_MAX_EDGES ? " (предел буфера)" : "");
  }
#endif
  else if (sscanf(line.c_str(), "settime %d-%d-%d %d:%d:%d", &y, &mo, &d, &h, &mi, &s) == 6) {
    bool ok = y >= 2024 && y < 2100 && mo >= 1 && mo <= 12 && d >= 1 && d <= 31 &&
              h >= 0 && h < 24 && mi >= 0 && mi < 60 && s >= 0 && s < 60;
    if (ok) {
      timeval tv = {(time_t)toEpoch(y, mo, d, h, mi, s), 0};
      settimeofday(&tv, nullptr);
    }
    Serial.println(!ok ? "ОШИБКА" : rtcWrite(y, mo, d, h, mi, s) ? "OK" :
                   "OK, но без модуля DS3231 время собьётся при отключении питания");
  }
  else if (sscanf(line.c_str(), "interval %f", &a) == 1) {
    if (a >= 10 && a <= 86400) {
      cfg.interval = (uint32_t)a;
      prefs.putUInt("int", cfg.interval);
      Serial.println("OK");
    } else Serial.println("ОШИБКА: 10...86400");
  }
  else if (sscanf(line.c_str(), "range %f %f", &a, &b) == 2) {
    if (a >= 300 && b <= 4000 && b > a + 50) {
      cfg.fmin = a; cfg.fmax = b;
      prefs.putFloat("fmin", a); prefs.putFloat("fmax", b);
      Serial.println("OK");
    } else Serial.println("ОШИБКА: 300...4000, второе больше первого");
  }
  else if (sscanf(line.c_str(), "gf %f", &a) == 1) {
    cfg.gf = a;
    prefs.putFloat("gf", a);
    Serial.println("OK");
  }
  else if (line == "dump") dumpLog();
  else if (line == "erase yes") {
    Serial.println("Стираю...");
    LittleFS.end();
    bool ok = LittleFS.format();
    fsOk = LittleFS.begin(false);
    Serial.println(ok && fsOk ? "OK" : "ОШИБКА");
  }
  else if (line == "start") return true;
  else printHelp();
  return false;
}

static void console() {
  Serial.println("\nЛоггер струнного датчика. help - список команд.");
  printStatus();
  Record r = measure();
  printHeader();
  printRecord(r);
  pinMode(PIN_LED, OUTPUT);
  bool good = !(r.flags & FLAG_NO_SIGNAL);
  for (int i = 0; i < (good ? 3 : 1); i++) {
    digitalWrite(PIN_LED, HIGH);
    delay(good ? 120 : 1200);
    digitalWrite(PIN_LED, LOW);
    delay(200);
  }
  String line;
  uint32_t last = millis();
  while (millis() - last < CONSOLE_IDLE_MS) {
    if (!Serial.available()) { delay(5); continue; }
    char c = Serial.read();
    last = millis();
    if (c == '\r' || c == '\n') {
      if (line.length()) {
        bool done = runCommand(line);
        line = "";
        last = millis();
        if (done) break;
      }
    } else if (line.length() < 80) line += c;
  }
  Serial.println("Начинаю запись, засыпаю.");
}

// ---------------------------------------------------------------------------

void setup() {
  setCpuFrequencyMhz(HW_AD620 ? 240 : 80);
  Serial.begin(115200);
  bool scheduled = esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_TIMER;
  loadSettings();
  pinMode(PIN_SIG, INPUT);
#if HW_AD620
  pinMode(PIN_TEST, INPUT);
#endif
  analogSetAttenuation(ADC_11db);
  analogOn();

  if (scheduled) {
    enableLoopWDT();  // зависание не должно высадить батарею
    waitForSlot();
    if (!batteryLow()) {
      Record r = measure();
      feedLoopWDT();
      mountLog();
      if (!appendRecord(r)) Serial.println("Запись не удалась: память полна или неисправна");
    }
    disableLoopWDT();
  } else {
    mountLog();
    console();
  }
  sleepToNextSlot();
}

void loop() {}
