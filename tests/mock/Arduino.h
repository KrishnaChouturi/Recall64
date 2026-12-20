#pragma once
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cassert>
#define INPUT_PULLUP 2
#define LOW 0
static int pins[4] = {1, 1, 1, 1};
static unsigned long now = 0;
inline unsigned long millis() { return now; }
inline unsigned long micros() { return now * 1000; }
inline void delay(unsigned long n) { now += n; }
inline void pinMode(int, int) {}
inline int digitalRead(int i) { return pins[i]; }
inline void randomSeed(unsigned seed) { srand(seed); }
inline int random(int n) { return rand() % n; }
