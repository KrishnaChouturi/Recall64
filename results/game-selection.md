# How I picked the games

I started with 100 exercises. To get to 1,000, I needed 150 short sequences with Black to move. That turned out to be a much tighter constraint than finding 1,000 tactics.

## One search through seven months of broadcasts

I scanned [Lichess Broadcast](https://database.lichess.org/#broadcast) PGN files in Python. These counts come from one search. The final set also draws on other months and a separate search for mates. The [source index](../data/sources.csv) gives the exact archive, game, move and recorded engine analysis for each exercise.

The **Records** column counts completed standard games with evaluation annotations, an opening, an ECO code and a game link. I skipped games with a custom starting position or a bot title. The other columns count possible stopping points, so a single game can contribute several. W and B indicate who would solve the tactic. The month links download compressed PGN archives.

| Archive | Records | Easy W | Easy B | Medium W | Medium B | Hard W | Hard B |
|:--|--:|--:|--:|--:|--:|--:|--:|
| [2025-01](https://database.lichess.org/broadcast/lichess_db_broadcast_2025-01.pgn.zst) | 15,212 | 142 | 70 | 512 | 382 | 910 | 748 |
| [2025-05](https://database.lichess.org/broadcast/lichess_db_broadcast_2025-05.pgn.zst) | 17,569 | 119 | 53 | 452 | 301 | 927 | 721 |
| [2025-07](https://database.lichess.org/broadcast/lichess_db_broadcast_2025-07.pgn.zst) | 30,203 | 185 | 85 | 843 | 543 | 1,492 | 1,347 |
| [2025-08](https://database.lichess.org/broadcast/lichess_db_broadcast_2025-08.pgn.zst) | 39,142 | 292 | 108 | 1,162 | 735 | 2,159 | 1,753 |
| [2025-10](https://database.lichess.org/broadcast/lichess_db_broadcast_2025-10.pgn.zst) | 21,649 | 173 | 86 | 625 | 465 | 1,207 | 1,016 |
| [2025-11](https://database.lichess.org/broadcast/lichess_db_broadcast_2025-11.pgn.zst) | 20,954 | 147 | 75 | 582 | 424 | 1,132 | 974 |
| [2025-12](https://database.lichess.org/broadcast/lichess_db_broadcast_2025-12.pgn.zst) | 28,517 | 166 | 85 | 764 | 506 | 1,543 | 1,233 |
| **Total** | **173,246** | **1,224** | **562** | **4,940** | **3,356** | **9,370** | **7,792** |

I used the evaluation tags as a quick way to flag mistakes. From the solver’s perspective, the score had to start at +1.20 or less, jump by at least 1.80 to +2.35 or more, then stay at +2.10 or more after the reply. This pass relied on the order of the numeric annotations. Missing tags can throw off that estimate, so I replayed candidates and checked the actual positions separately.

## Why I searched again

Of the 562 early Black candidates, **114** passed the first engine screening. I needed 150 even before removing duplicates. I ran a second search just for Easy positions in the other five months of 2025. That gave me another 313 Black candidates, of which 57 passed that screening. I combined these with the other searches before selecting the final games.

For these two passes, I compared Stockfish’s top two moves at depths 8 and 14. The move played in the game had to rank first both times. At depth 14 I required a gap of at least 160 centipawns, with mate scores handled separately. Then I checked what happened after the obvious capture. A free-looking rook is a bad exercise if the next move wins it straight back. The [tactics code](../tactical.py) checks the reply and immediate recaptures.

I kept the 100 pilot exercises and filled the remaining spots by side and level. I rejected repeated game links, identical first ten half-moves and positions reached through different move orders. I gave less common openings and sequence lengths priority.

## What still repeats

Compare the [Nimzo-Indian in R0017](../data/training.pgn#L289-L305) with the [Slav in R0019](../data/training.pgn#L325-L341). In both lines Black checks on a5, White blocks with the queen and Black takes the bishop on g5. A player can learn to guess that check even when the openings are different.

This is the count I’d watch when testing a larger library. Run this from the repository root with Python.

```python
import csv
from collections import Counter

with open("data/sources.csv", encoding="utf-8-sig", newline="") as f:
    games = list(csv.DictReader(f))

easy_black = [g for g in games if g["level"] == "Easy" and g["side"] == "Black"]
checks = [g for g in easy_black if g["solution"] == "Qa5+"]
print(len(checks), len(easy_black), len({g["family"] for g in checks}))
print(Counter(g["solution"] for g in easy_black).most_common(3))
```

The current pack returns **34 out of 150**, spread across **12 opening families**. A shared first move is a useful clue about repetition. To identify the same tactic reliably, I’d also compare the target piece and the follow-up.

[Back to Recall64](../README.md) · [How to rebuild and verify the pack](../docs/engineering.md#reproduce-the-checks)
