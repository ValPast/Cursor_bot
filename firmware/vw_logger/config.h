// Выводы FireBeetle 2 ESP32-E (DFR0654). Схема: hardware/schematic.svg
#pragma once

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

constexpr float R_THERM_REF = 10000.0f;  // R14, Ом. Впишите измеренное значение

// Настройки по умолчанию; меняются командами и хранятся в NVS.
constexpr uint32_t DEF_INTERVAL_S = 300;   // 5 минут
constexpr float    DEF_FMIN = 400, DEF_FMAX = 1300;
constexpr float    DEF_GF = 0;             // мкε на digit; 0 = не считать деформацию

constexpr uint32_t CONSOLE_IDLE_MS = 60000; // после сброса ждём команд, потом спим
constexpr uint32_t BAT_MIN_MV = 3300;       // ниже - не измеряем, бережём батарею
constexpr uint32_t BAT_PRESENT_MV = 2500;   // ниже - батареи нет / делитель не собран
