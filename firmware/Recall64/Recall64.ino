// Recall64. Adapted from Lichess Broadcasts under CC BY-SA 4.0.
// https://database.lichess.org/ | https://creativecommons.org/licenses/by-sa/4.0/
// Game excerpts and new questions. Individual sources in data/sources.csv.
// Recall64 v0.4 | Raspberry Pi Pico + SSD1306 128x64, SDA GP4, SCL GP5
#include <Arduino.h>
#include <Wire.h>
#include <U8g2lib.h>
#include <string.h>
#if !defined(ARDUINO_ARCH_MBED) && !defined(ARDUINO_ARCH_MBED_RP2040)
#include <EEPROM.h>
#define RECALL_STORE 1
#endif
struct Game;
#include "games.h"

U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE);
enum Key { GO_KEY, BACK_KEY, REVEAL_KEY, MODE_KEY };  // GP0 through GP3 to ground
enum Mode { RECALL, TACTICS, COMBINED };
enum Page { MENU, PLAYING, QUESTION, FEEDBACK, THINK, SOLUTION, FINISH, STATS, UNAVAILABLE };
const char* levels[] = {"Easy", "Medium", "Hard", "Auto"};
const char* modes[] = {"Recall", "Tactics", "Combined"};
int page = MENU, mode = RECALL, level = 3, skill = 0, streak = 0;
int gameIndex = 0, cursor = 0, questionIndex = 0, option = 0;
int correctCount = 0, attempts = 0, reviews = 0, hints = 0;
// Both sides, White only, Black only. Each selection keeps its own draw history.
const char* sides[] = {"Both", "White", "Black"};
int side = 0, lastGame = -1;
uint8_t played[GAME_COUNT] = {};

uint8_t rotation[GAME_COUNT] = {};
bool reviewed = false, showHint = false, answered = false, wasRight = false;
bool seeded = false;
bool storageOK = false;
// Each entry stores six draw bits plus the next question number in its top two bits.
// No writes while stepping through moves. Record the draw before showing move one.
#ifdef RECALL_STORE
static const int saveBytes = 16 + GAME_COUNT;
static_assert(saveBytes <= 4096, "History exceeds EEPROM region");
uint32_t checkHistory() {
  uint32_t v=1;
  for(int i=4;i<saveBytes;i++) v=v*33u+EEPROM.read(i);
  return v;
}
#endif
void restoreHistory() {
#ifdef RECALL_STORE
  EEPROM.begin(saveBytes);
  storageOK = true;
  uint32_t check=0, id=0;
  EEPROM.get(0,check); EEPROM.get(4,id);
  if (id!=PACK_ID || check!=checkHistory()) return;
  int prev=EEPROM.read(8)+256*EEPROM.read(9);
  if(prev>=GAME_COUNT || EEPROM.read(10)>2 || EEPROM.read(11)>3 || EEPROM.read(12)>2) return;
  lastGame=prev;mode=EEPROM.read(10);level=EEPROM.read(11);side=EEPROM.read(12);
  for (int i=0;i<GAME_COUNT;i++) {
    uint8_t v=EEPROM.read(16+i);
    played[i]=v&63;
    rotation[i]=(v>>6)%3;
  }
#endif
}
void saveHistory() {
#ifdef RECALL_STORE
  EEPROM.put(4,PACK_ID);
  EEPROM.write(8,lastGame & 255);EEPROM.write(9,lastGame>>8);
  EEPROM.write(10,mode);EEPROM.write(11,level);EEPROM.write(12,side);
  for(int i=0;i<GAME_COUNT;i++) EEPROM.write(16+i,played[i]|(rotation[i]<<6));
  uint32_t sum=checkHistory();
  EEPROM.put(0,sum);
  storageOK=EEPROM.commit();
#endif
}

// Auto uses first-attempt recall only. It never scores blindly guessed tactics.
void grade(bool right) {
  if (reviewed) {
    ++reviews;
    return;
  }
  ++attempts;
  if (right) ++correctCount;
  if (level != 3) return;
  streak = right ? (streak > 0 ? streak + 1 : 1) : (streak < 0 ? streak - 1 : -1);
  if (streak >= 2) {
    if (skill < 2) ++skill;
    streak = 0;
  }
  if (streak <= -2) {
    if (skill > 0) --skill;
    streak = 0;
  }
}
bool matches(int i, int tier) {
  return games[i].level == tier && (mode == RECALL || games[i].theme[0])
      && (!side || games[i].cut % 2 == side - 1);
}

void startRound() {
  if (!seeded) {
    randomSeed(micros());
    seeded = true;
    if (lastGame<0) for (int i=0; i<GAME_COUNT; ++i) rotation[i] = random(3);
  }
  const int tier = level == 3 ? skill : level;
  // Each game has one level and one color. Six bits cover the three modes
  // for mixed and fixed color selections. Clear only the exhausted pool.
  const uint8_t bit = 1u << (mode*2 + (side != 0));
  bool fresh = false;
  for (int i=0; i<GAME_COUNT; ++i)
    if (matches(i,tier) && !(played[i]&bit)) { fresh=true; break; }
  int pick = -1, best = -1, count = 0;
  for (int i=0; i<GAME_COUNT; ++i) {
    if (!matches(i,tier)) continue;
    if (!fresh) played[i] &= ~bit;
    if (played[i]&bit) continue;
    int rank = lastGame < 0 ? 2 : (i==lastGame ? 0 :
        (games[i].family == games[lastGame].family ? 1 : 2));
    if (rank < best) continue;
    if (rank > best) { best = rank; count = 0; }
    if (random(++count) == 0) pick = i;
  }
  if (pick < 0) { page = UNAVAILABLE; return; }
  played[pick] |= bit;
  gameIndex = lastGame = pick;
  questionIndex = rotation[pick] % 3;
  if (mode!=TACTICS) rotation[pick]=(questionIndex+1)%3;
  saveHistory();
  cursor = option = 0;
  reviewed = answered = showHint = false;
  page = PLAYING;
}
void handleKey(int key) {
  const Game& g = games[gameIndex];
  if (page == MENU) {
    if (key == MODE_KEY) mode = (mode + 1) % 3;
    if (key == BACK_KEY) level = (level + 1) % 4;
    if (key == REVEAL_KEY) side = (side + 1) % 3;
    if (key == GO_KEY) startRound();
    return;
  }
  if (page == STATS || page == UNAVAILABLE) {
    page = MENU;
    return;
  }
  if (key == MODE_KEY) {
    page = MENU;
    return;
  }
  switch (page) {
    case PLAYING:
      if (key == BACK_KEY && cursor > 0) {
        --cursor;
        if (!answered) reviewed = true;
      } else if (key == GO_KEY) {
        if (cursor + 1 == g.cut && !answered) {
          page = mode == RECALL ? QUESTION : THINK;
        } else if (++cursor >= g.length)
          page = FINISH;
      }
      break;
    case QUESTION:
      if (key == GO_KEY) option = (option + 1) % 4;
      if (key == BACK_KEY) option = (option + 3) % 4;
      if (key == REVEAL_KEY) {
        wasRight = option == g.q[questionIndex].correct;
        grade(wasRight);
        answered = true;
        page = FEEDBACK;
      }
      break;
    case FEEDBACK:
      if (key == GO_KEY) page = FINISH;
      break;
    case THINK:
      if (key == REVEAL_KEY) {
        showHint = !showHint;
        if (showHint) ++hints;
      }
      if (key == BACK_KEY) {
        reviewed=true;showHint=false;page=PLAYING;cursor=g.cut-1;
      } else if (key == GO_KEY) {
        cursor=g.cut;page=SOLUTION;
      }
      break;
    case SOLUTION:
      if (key == BACK_KEY) {
        if (cursor>g.cut) --cursor;
        else { page=THINK;cursor=g.cut-1;showHint=false; }
      } else if (key == GO_KEY) {
        if (cursor+1<g.length) ++cursor;
        else page=mode==COMBINED ? QUESTION : FINISH;
      }
      break;
    case FINISH:
      if (key == REVEAL_KEY) page = STATS;
      if (key == GO_KEY) startRound();
      if (key == BACK_KEY) page = MENU;
      break;
  }
}
void centered(int y, const char* s) {
  oled.drawStr((128 - int(oled.getStrWidth(s))) / 2, y, s);
}
void renderPage() {
  const Game& g = games[gameIndex];
  const Question& q = g.q[questionIndex];
  char top[40] = {}, middle[40] = {}, note[40] = {}, bottom[40] = {};
  switch (page) {
    case MENU:
      snprintf(top, sizeof top, "N start / %s", sides[side]);
      strcpy(middle, modes[mode]);
      if (level == 3)
        snprintf(note, sizeof note, "Auto / %s", levels[skill]);
      else
        strcpy(note, levels[level]);
      strcpy(bottom, "M mode B lvl R side");
      break;
    case PLAYING:
      snprintf(top, sizeof top, "%s %d / %s", levels[g.level], cursor / 2 + 1,
               cursor % 2 ? "BLACK" : "WHITE");
      strcpy(middle, moveAt(g, cursor));
      if (reviewed) strcpy(note, "Review");
      else snprintf(note, sizeof note, "%d / %d", cursor+1, g.cut);
      strcpy(bottom, "B back  N next  M end");
      break;
    case QUESTION:
      strcpy(top, q.prompt);
      strcpy(middle, q.options[option]);
      snprintf(note, sizeof note, mode==COMBINED ? "Before tactic %d/4" : "Option %d/4", option + 1);
      strcpy(bottom, "B/N choose  R submit");
      break;
    case FEEDBACK:
      strcpy(top, wasRight ? "CORRECT" : "ANSWER");
      strcpy(middle, q.options[q.correct]);
      if (reviewed)
        strcpy(note, "Review / unscored");
      else
        snprintf(note, sizeof note, "%d/%d correct", correctCount, attempts);
      strcpy(bottom, "N finish");
      break;
    case THINK:
      strcpy(top, g.cut % 2 ? "BLACK TO MOVE" : "WHITE TO MOVE");
      strcpy(middle, showHint ? g.theme : (g.gain ? "Win material" : "Find mate"));
      strcpy(note, "Calculate mentally");
      strcpy(bottom, "R hint   N show move");
      break;
    case SOLUTION:
      snprintf(top,sizeof top,"Line %d/%d / %s",cursor-g.cut+1,g.length-g.cut,cursor%2 ? "BLACK" : "WHITE");
      strcpy(middle,moveAt(g,cursor));
      if(cursor+1<g.length) strcpy(note,"Solution");
      else if(!g.gain) strcpy(note,"Checkmate");
      else snprintf(note,sizeof note,"Material gain +%d",g.gain);
      strcpy(bottom,cursor+1<g.length ? "B back  N next" : (mode==COMBINED ? "B back  N recall" : "B back  N finish"));
      break;
    case FINISH:
      strcpy(top, g.title);
      strcpy(middle, "Done");
      if (level == 3)
        snprintf(note, sizeof note, "Auto / %s", levels[skill]);
      else
        strcpy(note, levels[level]);
      strcpy(bottom, "B menu R stats N new");
      break;
    case STATS:
      strcpy(top, "RECALL / SESSION");
      snprintf(middle, sizeof middle, "%d/%d", correctCount, attempts);
      snprintf(note, sizeof note, "Review %d  Hints %d", reviews, hints);
      strcpy(bottom, storageOK ? "Saved / key for menu" : "RAM only / key: menu");
      break;
    default:
      strcpy(top, "NO MATCHING LINE");
      strcpy(middle, "Try Auto");
      strcpy(bottom, "Or use Recall mode");
  }
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x12_tr);
  oled.drawBox(0, 0, 128, 13);
  oled.setDrawColor(0);
  centered(10, top);
  oled.setDrawColor(1);
  centered(50, note);
  centered(63, bottom);
  oled.setFont(u8g2_font_helvB14_tr);
  if (oled.getStrWidth(middle) > 124) oled.setFont(u8g2_font_6x12_tr);
  centered(34, middle);
  oled.sendBuffer();
}
void setup() {
  restoreHistory();
  for (int i = 0; i < 4; i++) pinMode(i, INPUT_PULLUP);
  oled.begin();
  renderPage();
}
void loop() {
  // Treat all four buttons as one input. A chord must never act on two pages.
  static bool locked = false, releasing = false;
  static unsigned long since = 0;
  int key = -1;
  bool multiple = false;
  for (int i = 0; i < 4; ++i) {
    if (digitalRead(i) == LOW) {
      if (key >= 0) multiple = true;
      key = i;
    }
  }
  if (key >= 0) {
    releasing = false;
    if (!locked) {
      locked = true;
      if (!multiple) {
        handleKey(key);
        renderPage();
      }
    }
  } else if (locked) {
    if (!releasing) {
      releasing = true;
      since = millis();
    }
    if (millis() - since >= 10) locked = false;
  }
  delay(1);
}
