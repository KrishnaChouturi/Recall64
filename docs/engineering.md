# How Recall64 works

The Pico has one job during a round. It walks through moves that have already been checked on a computer. This allows a player to use the trainer with just USB power. Changing the exercise library means regenerating the header and flashing a new build.

![Data flow from a PGN through Python to the offline Pico](images/architecture.png)

## How long should a player have to remember?

The first version taught me something about my own chess. Even as a tournament player, I could barely get through Easy. I had been thinking about how hard the tactic was. By the time it appeared, I was already struggling to remember where the pieces were.

I changed the levels to control the number of moves shown before the question. A *ply* is one turn by either player. If the sequence stops after White's ninth move, the player has seen 17 plies and Black is up next.

| Level | Last move number | Plies to remember | White to play | Black to play |
|---|---:|---:|---:|---:|
| Easy | 5–8 | 10–16 | 150 | 150 |
| Medium | 9–14 | 17–28 | 200 | 200 |
| Hard | 15–21 | 29–42 | 150 | 150 |

The levels measure sequence length. A short game can still have a difficult tactic. Auto adjusts the length based on recall accuracy. I haven't measured whether that improves training outcomes.

## From a game to three questions

1. The [source index](../data/sources.csv) records a broadcast link, the move played, an alternative, engine scores and a sample continuation. The [game file](../data/games.pgn) preserves the original main lines.
2. The curated [training file](../data/training.pgn) stops the original sequence at a marked position. The first solution move was played in the game. The remaining solution may follow a different defense from the one played.
3. [Python](../generate.py) replays the moves and records the exact position. [The question generator](../memory.py) asks about a numbered move, a square that changed, and the move just before a unique reference move. A repeated reference would make the question ambiguous.
4. [Validation](../verify.py) checks the moves against the original game, replays the stored engine line and reconstructs each correct answer. It also checks the side balance and rejects duplicate positions and duplicate opening sequences of ten plies.

The curated set contains **83 mates and 917 material wins**. The recorded Stockfish 17.1 depth-14 results put the chosen move at least 160 centipawns ahead of the runner-up, using large sentinel values for mates. A material line must end with a gain of at least two pawn units and retain that gain after the recorded reply. The sample variation illustrates a tactic. It does not prove the outcome against every defense. The audit checks recorded analysis without rerunning Stockfish.

## Choosing a move representation

I tried three ways to encode the same 27,918 plies, including the solution moves. Every decoder had to recreate the original move strings exactly.

| Representation | Move bytes | Pico program bytes | Static RAM bytes |
|---|---:|---:|---:|
| Plain text with null terminators | 112,709 | 302,264 | 13,176 |
| **Dictionary used in firmware** | **63,157** | **252,688** | **13,176** |
| Packed 16-bit moves | 55,836 | Python experiment only | — |

The dictionary stores 1,065 unique strings such as `Nf3` once. A 16-bit ID selects an offset into those strings. This gives the Pico direct access to any move, including when a player steps backward. The smallest format would require rebuilding notation, including checks, captures and ambiguous piece moves, from chess state.

The dictionary saves **49,552 bytes of move data (44.0%)**. The two compiled programs differ by **49,576 bytes (16.4%)** because the lookup code also changes. Static RAM stayed constant. The [Python timings](../results/storage.csv) describe the host computer only. The [Pico build logs](../results/pico-builds.txt) record the compiler's program and static RAM estimates.

![Move encodings and the single-byte history format](images/memory.png)

## What survives a restart?

I wanted to avoid seeing the same opening every time I unplugged the trainer. Each game belongs to one difficulty level and one side to move. For each of three modes it needs only two flags, one for mixed colors and one for its own color. The remaining two bits identify the next recall question. That fits the history of 1,000 games in 1,000 bytes, plus a 16-byte header.

The [C++ firmware](../firmware/Recall64/Recall64.ino) chooses among unseen games, preferring a different opening family when available. It saves once when drawing a game. Repeated button presses during playback cause no additional saves. A pack ID and checksum reject stale or damaged records. Flash has finite write endurance, and a power interruption during a write can lose the history. Physical endurance and interruption testing remain open.

## Reproduce the checks

Use Python 3.12, Node.js and a C++17 compiler available as `g++`. From the repository root, run the following in a virtual environment.

```sh
python -m pip install -r requirements.txt
python check.py
```

The [test runner](../check.py) rebuilds in a temporary directory, checks four generated files byte for byte and runs the [C++ flows](../tests/firmware-test.cpp), [button tests](../tests/buttons.cpp), [web interface tests](../tests/preview-test.js) and [manufacturing checks](../tests/board.py). See [captured output](../results/checks.txt). The display, buttons and EEPROM are simulated in the host tests. The web tests exercise the JavaScript logic in Node.

With Arduino CLI, Arduino-Pico 6.5.0 and U8g2 2.36.19 installed, run `python tools/compare-builds.py` to compile both storage formats in temporary copies. The [hardware guide](../hardware/README.md) covers KiCad checks separately.

To rebuild the bundled library in place, run `python generate.py` followed by `python verify.py`. To explore new games, use a separate checkout and run `python generate.py games.pgn --stockfish /path/to/stockfish --depth 14 --gap 160`. This overwrites generated outputs. Review candidates and their metadata before adding them to the curated pack. The release verifier expects the matching source index and balanced 100- or 1,000-game pack.
