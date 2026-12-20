# Play a round

[Play online](https://krishnachouturi.github.io/recall64/) or [download the offline trainer](https://github.com/KrishnaChouturi/Recall64/raw/refs/heads/main/wokwi/Recall64.html) and open the saved HTML file in a browser. The data and controls are inside that file. On a phone, tap the controls. On a keyboard use N, B, R and M.

Try **Combined → Easy → Both**. Press **Next** for each move. Imagine where each piece lands. When the moves stop, think of the tactic and press **Next** to compare it with one solution. Then answer a question about the position *before* the tactic.

![Animated simulation using the firmware's display text for exercise R0001](images/round.gif)

This animation uses a fixed example. The trainer chooses games randomly. The [display text](../results/screen-trace.tsv) comes from the [C++ test harness](../tests/screen-trace.cpp), with approximate fonts and playback timing.

| Screen | Next · N | Back · B | Reveal · R | Mode · M |
|---|---|---|---|---|
| Menu | Start | Level | Side | Mode |
| Moves | Advance | Review | — | Menu |
| Tactic | Show first move | Review | Hint | Menu |
| Solution | Continue | Previous step | — | Menu |
| Recall | Next choice | Previous choice | Submit | Menu |
| Feedback | Finish | — | — | Menu |
| Done | New game | Menu | Stats | Menu |

**Scoring.** You judge the tactic yourself. Only recall questions count toward the score. Going back to review a move makes that attempt unscored. Auto starts on Easy and moves one level after two consecutive correct or two consecutive incorrect scored answers. Auto stays at the same level in Tactics mode.

**History.** Every mode, effective level and side filter has its own pool. Changing filters can bring back a familiar game. The trainer records the draw before showing move one, even if you later skip it. Reopening returns to the menu and resets session scores and the Auto level. Browser storage depends on the browser profile, file location and storage permissions.

## Run the Pico version

- **Simulator.** [Open the original Wokwi prototype](https://wokwi.com/projects/483855438262016001). To try the full pack, create a Pico Arduino project using [sketch.ino](../wokwi/sketch.ino), [diagram.json](../wokwi/diagram.json) and [libraries.txt](../wokwi/libraries.txt). The linked prototype may use an earlier pack.
- **Hardware.** Follow the [wiring guide](../hardware/README.md). Open [Recall64.ino](../firmware/Recall64/Recall64.ino) with its adjacent generated header. The tested build uses Arduino-Pico 6.5.0, board Raspberry Pi Pico and U8g2 2.36.19. Compile and upload via USB. Back up any existing flash data first. Recall64 uses the emulated EEPROM sector for draw history. Builds without EEPROM support keep history in RAM.

For a command-line build with that core and library installed, run the following from the root.

```sh
arduino-cli compile --fqbn rp2040:rp2040:rpipico --output-dir build firmware/Recall64
```

The resulting UF2 can be copied to the RPI-RP2 drive after holding BOOTSEL while connecting the Pico to USB.
