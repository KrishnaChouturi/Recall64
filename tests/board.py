"""Compare the Rev A fabrication exports with the placement manifest and simulator."""
from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import json
import re

root = Path(__file__).resolve().parents[1]
pins = json.loads((root / 'hardware/pads.json').read_text())
with ZipFile(root / 'hardware/Recall64-RevA-Gerbers.zip') as archive:
    assert len(archive.namelist()) == 9 and archive.testzip() is None
    files = {Path(name).suffix: archive.read(name).decode() for name in archive.namelist()
             if not name.endswith('.drl')}
    drills = []
    for kind in ['PTH', 'NPTH']:
        tools = {}
        for line in archive.read(f'Recall64-{kind}.drl').decode().splitlines():
            if re.match(r'T\d+C', line):
                tool, diameter = line.split('C')
                tools[tool] = float(diameter)
            elif line.startswith('T'):
                selected = tools[line]
            elif line.startswith('X'):
                x, y = map(float, line[1:].split('Y'))
                drills.append((round(x-100, 4), round(-y-50, 4), selected, kind))
expected = [(x, y, d, 'NPTH' if ref.startswith('H') else 'PTH')
            for ref in pins for _, x, y, d, _ in pins[ref]]
assert sorted(drills) == sorted(expected)
counts = Counter(k for x, y, d, k in drills)
assert counts == {'PTH': 60, 'NPTH': 4}
for ext in ['.gtl', '.gbl', '.gts', '.gbs']:
    flashed = {(int(x), int(y)) for x, y in re.findall(r'X(\d+)Y(-\d+)D03', files[ext])}
    targets = {(round((100+x)*1e6), -round((50+y)*1e6)) for x,y,d,k in drills
               if k == 'PTH' or ext in ('.gts', '.gbs')}
    assert flashed == targets, ext
outline = files['.gm1']
points = [(int(x), int(y)) for x,y in re.findall(r'X(\d+)Y(-\d+)', outline)]
assert len(points) == 16 and set(Counter(points).values()) == {2}
assert [max(axis)-min(axis) for axis in zip(*points)] == [76000000,76000000]
assert outline.count('G02') == 4
group = {points[0]}
for _ in range(8):
    for a,b in zip(points[::2], points[1::2]):
        if a in group or b in group:
            group.update([a,b])
assert group == set(points)
print('76 x 76 mm closed outline, 60 plated holes and 4 mounting holes verified.')

links = {frozenset(c[:2]) for c in json.loads((root/'wokwi/diagram.json').read_text())['connections']}
pico = {int(n): net for n,x,y,d,net in pins['A1']}
for i, label in enumerate(['NEXT', 'BACK', 'REVEAL', 'MODE']):
    assert frozenset((f'pico:GP{i}', label.lower()+':1.r')) in links
    sw = pins[f'SW{i+1}']
    xs, ys = [sorted({pad[j] for pad in sw}) for j in (1,2)]
    assert len(xs) == len(ys) == 2 and xs[1]-xs[0] == 6.5 and ys[1]-ys[0] == 4.5
    assert pico[[1,2,4,5][i]] == '/BTN_'+label
    assert all(net == ('GND' if y == ys[0] else '/BTN_'+label) for _,x,y,d,net in sw)
assert [net for *_,net in pins['J1']] == [pico[3],pico[36],pico[7],pico[6]] == [
    'GND','/OLED_3V3','/I2C0_SCL','/I2C0_SDA']
for a,b in [('GP4','SDA'),('GP5','SCL'),('3V3','VCC'),('GND.8','GND')]:
    assert frozenset(('pico:'+a,'oled:'+b)) in links
print('Rev A manifest and Wokwi GPIO assignments agree for the OLED and four switches.')
