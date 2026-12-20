#pragma once
#include <string>
#define U8G2_R0 0
#define U8X8_PIN_NONE 0
#define u8g2_font_6x12_tr 6
#define u8g2_font_helvB14_tr 11
struct U8G2_SSD1306_128X64_NONAME_F_HW_I2C {
  int width = 6;
  std::string top, middle, note, bottom;
  U8G2_SSD1306_128X64_NONAME_F_HW_I2C(int, int) {}
  void begin() {}
  void setFont(int w) { width = w; }
  int getStrWidth(const char* s) { return std::string(s).size() * width; }
  void drawStr(int x, int y, const char* s) {
    assert(x >= 0 && x + getStrWidth(s) <= 128 && y <= 63);
    if (y == 34) middle = s;
    if (y == 10) top = s;
    if (y == 50) note = s;
    if (y == 63) bottom = s;
  }
  void clearBuffer() {}
  void sendBuffer() {}
  void setDrawColor(int) {}
  void drawBox(int, int, int, int) {}
};
