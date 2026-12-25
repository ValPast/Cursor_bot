// Выводы платы и вариант схемы.
#pragma once

// 1 = тестовая сборка: ESP32 38 выводов + модуль AD620 (hardware/breadboard)
// 0 = полная схема: FireBeetle 2 ESP32-E + AD623 + MCP6004 (hardware/schematic.svg)
#ifndef HW_AD620
#define HW_AD620 1
#endif

#if HW_AD620
constexpr int PIN_EXC_A  = 25;  // вывод 9:  катушка, плечо A
constexpr int PIN_EXC_B  = 26;  // вывод 10: катушка, плечо B
constexpr int PIN_TEST   = 27;  // вывод 11: проверочный сигнал через 1 МОм
constexpr int PIN_SIG    = 35;  // вывод 6:  выход AD620, вход АЦП
constexpr int PIN_PWR_N  = 14;  // не подключён
constexpr int PIN_THERM  = 36;  // вывод 3:  делитель термистора
constexpr int PIN_VMID   = 35;  // средняя точка 3V3/2 там же, где сигнал
constexpr int PIN_VBAT   = -1;  // батареи нет
constexpr int PIN_SDA    = 21;
constexpr int PIN_SCL    = 22;
constexpr int PIN_LED    = 2;
constexpr float MV_PER_LSB = 0.8f;       // АЦП, приблизительно
// Команда test: меандр 3,3 В через 1 МОм на резистор 100 Ом = 0,21 мВ (первая
// гармоника 800 Гц); цепь между модулем и АЦП пропускает 0,64 амплитуды.
constexpr float TEST_MV_PER_GAIN = 0.21f * 0.64f;
#else
constexpr int PIN_EXC_A  = 25;  // D2: возбуждение катушки, плечо A
constexpr int PIN_EXC_B  = 26;  // D3: возбуждение катушки, плечо B
constexpr int PIN_SIG    = 13;  // D7: выход компаратора
constexpr int PIN_PWR_N  = 14;  // D6: питание аналоговой части, 0 = включено
constexpr int PIN_THERM  = 36;  // A0: делитель термистора
constexpr int PIN_VMID   = 39;  // A1: опора VA/2 (для измерения самого VA)
constexpr int PIN_VBAT   = 34;  // A2: делитель батареи 1:2 на самой плате
constexpr int PIN_SDA    = 21;
constexpr int PIN_SCL    = 22;
constexpr int PIN_LED    = 2;   // D9: светодиод платы
#endif

constexpr float R_THERM_REF = 10000.0f;  // R14, Ом. Впишите измеренное значение

// Настройки по умолчанию; меняются командами и хранятся в NVS.
constexpr uint32_t DEF_INTERVAL_S = 300;   // 5 минут
constexpr float    DEF_FMIN = 400, DEF_FMAX = 1300;
constexpr float    DEF_GF = 0;             // мкε на digit; 0 = не считать деформацию

constexpr uint32_t CONSOLE_IDLE_MS = 60000; // после сброса ждём команд, потом спим
constexpr uint32_t BAT_MIN_MV = 3300;       // ниже - не измеряем, бережём батарею
constexpr uint32_t BAT_PRESENT_MV = 2500;   // ниже - батареи нет / делитель не собран
