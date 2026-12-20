# Recall64

**Custom Chess Trainer**

I designed a pocket chess trainer around a Raspberry Pi Pico H. Through KiCad, I created a custom PCB around it allowing for easy use. An OLED screen shows each move played. Players mentally track the board across three difficulty levels and pause at key moments to solve hidden tactics without ever seeing the chessboard. Built with C++, Python, KiCad, and a 3D-printed enclosure, the device is designed to strengthen blindfold visualization and working memory.

[**Play in your browser**](https://krishnachouturi.github.io/recall64/) · [Run the Wokwi prototype](https://wokwi.com/projects/483855438262016001) · [Build your own](hardware/README.md) · [One-page overview](docs/Recall64.pdf)

| Wokwi simulation | The working breadboard | One round in Combined mode |
|:---:|:---:|:---:|
| [<img src="docs/images/wokwi.webp" width="265" alt="Wokwi simulation with four color-coded buttons, a Pico and the OLED set to Combined, Easy, Both">](https://wokwi.com/projects/483855438262016001) | <img src="docs/images/breadboard.webp" width="288" alt="My USB-powered Pico H, four switches and OLED running Recall64 on a breadboard"> | <img src="docs/images/round.gif" width="326" alt="Simulated OLED playback of the moves, mate and recall question"> |

## Try it on move five

Read through this game once. Find White’s mate in two, then try to remember what was on **c4** when Black took the queen.

> **1.** e4 e5 **2.** Nf3 Nc6 **3.** Bc4 d6 **4.** Nc3 Bg4 **5.** Nxe5 Bxd1

<details>
<summary><strong>See the answer and watch the round on the OLED</strong></summary>

**6. Bxf7+ Ke7 7. Nd5#**

The white bishop was on **c4**. If you pictured the whole solution, you probably have that bishop on f7 now. That’s why Combined mode asks for the tactic first and then takes you back to the position just before it.

![Simulated OLED playback of the moves, mate and recall question](docs/images/round.gif)

I made this replay from the [display text](results/screen-trace.tsv) produced by the C++ firmware with simulated button presses.

[Original broadcast game](https://lichess.org/broadcast/pre-estatal-juegos-conade-veracruz-2025--sub-16-fem/round-4/nBGXTVRu/t5paJxnR) · [Exercise R0001](data/training.pgn#L1-L17)

</details>

Try **Combined → Easy → Both** in the [browser trainer](https://krishnachouturi.github.io/recall64/). You check your tactic against a sample line. Recall64 scores the memory question unless you go back to peek.

[Controls and game modes](docs/play.md) · [Download for offline play](https://github.com/KrishnaChouturi/Recall64/raw/refs/heads/main/wokwi/Recall64.html)

## How I went from 100 games to 1,000

I started out looking for grandmaster games. The best tactics often came too late for a short session. Famous opening traps had the opposite problem. I could guess the answer as soon as I recognized the opening.

I widened the search beyond grandmasters and searched [Lichess broadcasts](https://database.lichess.org/#broadcast) for early mistakes. My Python script flagged sharp swings in the evaluation. I used Stockfish to compare the move played with the next best option, then checked what happened after the opponent replied. If a player won a piece and immediately lost it back, I threw that line out.

**I ran short of Easy games for Black.** One scan of 173,246 annotated game records turned up 1,224 early chances for White and just 562 for Black. Only 114 of those Black candidates passed the engine checks. I needed 150, so I ran another search just for moves 5–8 across five more months of broadcasts.

I filtered out games that started with the same five move pairs or reached the same position in a different order. That left room for **79 opening families**. The final set has **83 mates and 917 material wins**.

[Search counts and selection rules](results/game-selection.md) · [All 1,000 sources and engine lines](data/sources.csv) · [Training games](data/training.pgn)

## I could barely get through Easy

Four moves felt too short in my first version. After I lengthened the games, I struggled with my own Easy setting. I’d been judging the difficulty of the tactic and overlooking how much chess I had to remember just to reach it.

I now set the level by where the moves stop. In Auto mode, two correct recall answers in a row move you up a level and two misses move you down.

| Level | Pause on move | White to solve | Black to solve |
|:---|:---:|---:|---:|
| Easy | 5–8 | 150 | 150 |
| Medium | 9–14 | 200 | 200 |
| Hard | 15–21 | 150 | 150 |

I wrote a [question generator](memory.py) that replays each game and asks about a move number, a square or a sequence. Even a question like *What came just before Nc6?* can have two answers if the knight moves away and comes back. The generator only uses that question when the reference move appears once. I [checked all 3,000 answers](verify.py) against the games.

## Four buttons, one screen and a USB cable

I tested the controls in Wokwi, wired them to a Pico H and a 128 × 64 OLED, then used the same pin assignments for my **76 × 76 mm two-layer PCB** in KiCad. Two buttons shaped how I wrote the [C++ firmware](firmware/Recall64/Recall64.ino).

- **Back** needs to show an earlier move right away. The library contains 27,918 moves including solutions, but only 1,065 different strings. I stored each string once and looked it up by number. That cut move storage by **44%** and the [compiled program](results/pico-builds.txt) from 302,264 to 252,688 bytes.
- **Next** had to pick a fresh game even if I unplugged the Pico halfway through the last one. I mark the game as seen before move one. Six bits track which modes and side filters have used that game. The other two bits pick the next recall question. [History for all 1,000 games](docs/engineering.md#what-survives-a-restart) takes **1,016 bytes**.

[Python generator](generate.py) · [System diagram](docs/images/architecture.png) · [Storage experiment](docs/images/memory.png) · [Button tests](tests/buttons.cpp)

| Rev A · front render | Rev A · back render |
|:---:|:---:|
| ![KiCad front render with display socket, Pico and four buttons](docs/images/rev-a-front.webp) | ![Reverse side of the carrier in KiCad](docs/images/rev-a-back.webp) |

[Schematic](hardware/Recall64-Schematic.pdf) · [KiCad board](hardware/Recall64.kicad_pcb) · [Parts](hardware/Parts.csv) · [Electrical checks](results/erc.txt) · [Layout checks](results/drc.txt)

## Finished product preview

The black Rev A board replaces the breadboard and all those jumper wires. I designed it so I can solder the four buttons and three sockets to the PCB, then plug in the Pico H and OLED. If I ever break the screen, I can swap it without picking up the soldering iron again.

I want to practice between tournament rounds without hunting for an outlet. For the next version, I plan to add a rechargeable battery and use a Pico W to download new game packs over Wi-Fi.

<p align="center">
  <img src="docs/images/rev-a-preview.webp" width="200" alt="Preview of the black Recall64 Rev A board with the Pico H, OLED showing Recall on Easy, and four labeled buttons">
</p>

## What I’d build next

**Assemble Rev A.** The breadboard works and KiCad’s checks passed. I still need to solder the board, test the buttons and USB access in the 3D-printed enclosure, and check that game history survives repeated power cycles.

**Work toward 10,000 games.** In [34 of the 150 Easy games for Black](results/game-selection.md#what-still-repeats), the answer starts with `Qa5+`. I’d balance recurring tactics as well as openings so that check is harder to guess. I’d also let players swap packs over USB without rebuilding the firmware. Keeping one pack active at a time would get around the current 4,080-game history limit.

## Reproduce the results

[View the test results](results/checks.txt) · [Read the engineering notes](docs/engineering.md)

With Python 3.12, Node.js and g++ installed, run the following from the repository root.

```sh
python -m pip install -r requirements.txt
python check.py
```

The checks rebuild the pack in a temporary folder and exercise the firmware on a computer.

## Credits

Project by **Krishna Chouturi**. I used AI assistance for code. The design files, tests, and documentation are mine. The prototype photos are mine. The PCB views are KiCad renders.

Game data comes from [Lichess Broadcasts](https://database.lichess.org/#broadcast) under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The adapted game data and questions retain that license. Changes include excerpts, removal of names and annotations, normalized headers, engine analysis and generated questions. The [source index](data/sources.csv) links each exercise to its game and archive.
