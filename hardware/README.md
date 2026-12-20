# Recall64 hardware

The [breadboard](../docs/images/breadboard.webp) runs on USB power. Rev A transfers the same signals to a small, two-layer carrier. The only processor on the device is the RP2040 on the Pico H.

| Parts before assembly | Working breadboard |
|:---:|:---:|
| ![OLED, four switches, Pico and breadboard before wiring](../docs/images/parts.webp) | ![Powered hardware displaying Recall and Easy](../docs/images/breadboard.webp) |

## Breadboard

[Illustrated wiring guide, four pages](Recall64-Wiring.pdf) · [Circuit schematic](Recall64-Schematic.pdf) · [Parts and fit notes](Parts.csv)

Disconnect USB while wiring. The table gives GPIO numbers and the separate physical header positions, with the USB port at the top.

| Signal | Pico H | Physical pin | Rev A |
|---|---|---:|---|
| Next | GP0 | 1 | SW1 |
| Back | GP1 | 2 | SW2 |
| Reveal | GP2 | 4 | SW3 |
| Mode | GP3 | 5 | SW4 |
| Button return | GND | 3 | Ground plane |
| OLED ground | GND | 8 | J1.1 |
| OLED power | 3V3 OUT | 36 | J1.2 |
| OLED clock | GP5 | 7 | J1.3 |
| OLED data | GP4 | 6 | J1.4 |

The 0.96-inch SSD1306 module uses a four-pin header and I²C address `0x3C`. Each normally open switch connects an input to ground. The Pico enables internal pull-ups. The firmware takes the first press, ignores a simultaneous chord, then waits for all four inputs to stay released for 10 ms.

![Wiring overview](../docs/images/wiring.png)

## Rev A carrier

[KiCad 10 project](Recall64.kicad_pro) · [Schematic source](Recall64.kicad_sch) · [Board layout](Recall64.kicad_pcb) · [Full-size fit check](Recall64-Fit-Check.pdf) · [Gerber and drill archive](Recall64-RevA-Gerbers.zip)

| Front, KiCad render | Back, KiCad render |
|:---:|:---:|
| ![Front render showing Pico, four switches and empty display socket](../docs/images/rev-a-front.webp) | ![Back of the carrier with traces and holes](../docs/images/rev-a-back.webp) |

The 76 × 76 mm board uses two rows of 20 sockets for the Pico H and one four-position socket for the display. The USB connector faces the top edge. The four mounting holes are 2.7 mm in diameter. The planned finish is black solder mask, white silkscreen and lead-free HASL. Earlier CAD previews show gold-colored pads. The display socket is visible because the OLED module is omitted in the model.

### What still needs a bench test

- Check the actual switches against the 6.5 × 4.5 mm footprint and verify each pair of contacts. The two pads in each horizontal row are tied together. Pressing should join the two rows.
- Check display clearance and the order GND, VCC, SCL, SDA. Verify the supply and ground are isolated before fitting the modules.
- Assemble one board, then test all four controls, OLED readability, USB access and saved history across power cycles.

The [electrical report](../results/erc.txt) and [board report](../results/drc.txt) describe the CAD checks. To repeat them, install KiCad 10 with the standard symbol and footprint libraries and run these commands from the project root.

```sh
kicad-cli sch erc --exit-code-violations -o erc.txt hardware/Recall64.kicad_sch
kicad-cli pcb drc --schematic-parity --refill-zones --exit-code-violations -o drc.txt hardware/Recall64.kicad_pcb
python tests/board.py
```

The Python check compares the exported drill coordinates, copper and mask flashes, and outline with the saved Rev A [pad list](pads.json). It also checks the GPIO assignments against Wokwi. Regenerate the fabrication files and pad list after a layout change.
