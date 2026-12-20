# Recall64

**A Custom Chess Trainer**

I designed a pocket chess trainer around a Raspberry Pi Pico H. Through KiCad, I created a custom PCB around it allowing for easy use. An OLED screen shows each move played. Players mentally track the board across three difficulty levels and pause at key moments to solve hidden tactics without ever seeing the chessboard. Built with C++, Python, KiCad, and a 3D-printed enclosure, the device is designed to strengthen blindfold visualization and working memory.

[Play in your browser](https://krishnachouturi.github.io/recall64/) · [Download for offline play](https://github.com/KrishnaChouturi/Recall64/raw/refs/heads/main/wokwi/Recall64.html) · [One-page overview](docs/Recall64.pdf) · [Play a round](docs/play.md) · [Hardware](hardware/README.md) · [Engineering notes](docs/engineering.md) · [Test results](results/checks.txt)

| Working breadboard | One round in Combined mode |
|:---:|:---:|
| ![Photo of the powered Pico H prototype with four buttons and its OLED showing the Recall menu](docs/images/breadboard.webp) | ![Animated firmware display simulation following a game from e4 to checkmate and the recall question](docs/images/round.gif) |

The photo shows my physical prototype. The animation replays the [display text](results/screen-trace.tsv) from the C++ firmware with simulated button presses. The browser version works offline after download.

## Try the first game

Read the moves once. Black has just taken White’s queen. Can White still force checkmate in two? What was on **c4** when Black took the queen?

> **1.** e4 e5 **2.** Nf3 Nc6 **3.** Bc4 d6 **4.** Nc3 Bg4 **5.** Nxe5 Bxd1

<details>
<summary><strong>Reveal the tactic and the memory answer</strong></summary>

**6. Bxf7+ Ke7 7. Nd5#**. The white bishop was on **c4**. It moved to f7 to give the first check. That is why the question refers to the position *before* the tactic.

[Original broadcast game](https://lichess.org/broadcast/pre-estatal-juegos-conade-veracruz-2025--sub-16-fem/round-4/nBGXTVRu/t5paJxnR) · [Exercise R0001](data/training.pgn#L1-L17)

</details>

## What changed during testing

Even as a tournament player, I struggled with my own Easy setting. I was forgetting the position before I got to the tactic. I changed difficulty to control how many moves the player has to remember. Easy now stops on moves 5–8, Medium on 9–14 and Hard on 15–21.

The trainer draws from **1,000 distinct positions across 79 opening families**, evenly split between White and Black. Each game has three recall questions. The player checks their own tactic against a sample line, and the device scores recall separately.

## Inside the build

| Design question | What I tried | Evidence |
|---|---|---|
| How can the screen show a move instantly? | Stored each distinct notation string once. The complete Pico program shrank from 302,264 to 252,688 bytes. | [Two compiled builds](results/pico-builds.txt) |
| How do I avoid repeats after unplugging it? | Packed six draw flags and the next question into one byte per game. | [Save format](docs/engineering.md#what-survives-a-restart) |
| How do I know the answers are right? | Replayed the source games in Python and checked all 3,000 answers. | [Verifier](verify.py) · [Source index](data/sources.csv) |
| What if a player holds two buttons? | Ignored simultaneous presses and waited for a clean release. | [Input tests](tests/buttons.cpp) |

[Python generator](generate.py) · [Pico firmware](firmware/Recall64/Recall64.ino) · [System diagram](docs/images/architecture.png) · [Storage experiment](docs/images/memory.png)

## From breadboard to PCB

I routed a **76 × 76 mm, two-layer carrier** in KiCad. The design keeps the USB port accessible and puts the four controls below the display. KiCad reported zero electrical and layout violations. Physical assembly and testing of Rev A are still ahead.

| Rev A · front render | Rev A · back render |
|:---:|:---:|
| ![KiCad front render with display socket, Pico and four buttons](docs/images/rev-a-front.webp) | ![Reverse side of the carrier in KiCad](docs/images/rev-a-back.webp) |

[Schematic](hardware/Recall64-Schematic.pdf) · [KiCad board](hardware/Recall64.kicad_pcb) · [Parts](hardware/Parts.csv) · [Electrical checks](results/erc.txt) · [Layout checks](results/drc.txt)

## Reproduce the results

With Python 3.12, Node.js and g++ installed, run the following from the repository root.

```sh
python -m pip install -r requirements.txt
python check.py
```

The checks rebuild the pack in a temporary folder and exercise the firmware on a computer. See the [engineering notes](docs/engineering.md) for the build comparison, test boundaries and design tradeoffs.

## Credits

Project by **Krishna Chouturi**. I used AI assistance for code. The design files, tests, and documentation are mine. The prototype photos are mine. The PCB views are KiCad renders.

Game data comes from [Lichess Broadcasts](https://database.lichess.org/#broadcast) under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The adapted game data and questions retain that license. Changes include excerpts, removal of names and annotations, normalized headers, engine analysis and generated questions. The [source index](data/sources.csv) links each exercise to its game and archive.
