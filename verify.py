"""Check all exported moves and questions against the matching broadcast main lines."""
from validate import check_line,balance
import json, csv, chess, chess.pgn, collections
from pathlib import Path
root=Path(__file__).resolve().parent
def source_games():
    with open(root/'data/games.pgn',encoding='utf8') as f:
        while (game:=chess.pgn.read_game(f)):
            assert not game.errors
            yield game
games=json.loads((root/'results/audit.json').read_text())
with open(root/'data/sources.csv',encoding='utf-8-sig') as f:
    meta=list(csv.DictReader(f))
assert len(games) in (100,1000)
assert len(games)==len(meta)==len({r['source'] for r in meta})
positions=set()
assert len({tuple(g['moves'][:10]) for g in games})==len(games)
for g,h,raw in zip(games,meta,source_games(),strict=True):
    assert raw.headers['TrainingID']==h['id']==g['title'].split()[0]
    assert h['source']==raw.headers['Site']
    n=g['pause'];ms=g['moves'];b=chess.Board()
    assert n==int(h['plies']) and len(ms)==n+int(h["solution_plies"])
    assert h['level']==['Easy','Medium','Hard'][g['level']]
    assert (10,17,29)[g['level']]<=n<=(16,28,42)[g['level']]
    real=list(raw.mainline_moves())
    for k,m in enumerate(ms):
        move=b.parse_san(m)
        assert real[k]==move
        if k==n:break
        b.push(move)
    assert b.fen()==g['fen'] and b.epd() not in positions
    positions.add(b.epd())
    assert h['side']==('White' if b.turn else 'Black')
    assert g['theme'] and h['solution']==ms[n]
    assert int(h['best_cp'])-int(h['second_cp'])>=160 and int(h['best_cp'])>=180
    assert b.parse_san(h['second_move'])!=move
    line=b.copy()
    for t in h['stockfish_pv'].split():
        t=t.split('.')[-1]
        if t:line.push_san(t)
    assert line.move_stack[n]==move
    check_line(g)
    assert int(h['gain'])==g['gain']
    t=b.copy()
    for k,san in enumerate(ms[n:]):
        assert t.push_san(san)==line.move_stack[n+k]
    if g['gain']:
        assert len(ms)>=n+3 and len(line.move_stack)>len(ms)
        for u in line.move_stack[len(ms):]:
            t.push(u)
            if t.turn==b.turn:
                assert balance(t,b.turn)>=2 and balance(t,b.turn)-balance(b,b.turn)>=2
    else:
        assert t.is_checkmate()
    assert len(g['questions'])==3
    for q in g['questions']:
        p=q['prompt'];choices=q['choices']
        assert len(p)<=21 and len(set(choices))==4 and max(map(len,choices))<=20
        if ' move ' in p:
            assert p.startswith(h['side'])
            expected=ms[2*(int(p.split()[-1][:-1])-1)+int(p.startswith('Black'))]
        elif p.startswith('Just before'):
            t=p[12:-1]
            assert ms[:n].count(t)==1 and ms.index(t)>=1
            assert (ms.index(t)-1)%2==n%2
            expected=ms[ms.index(t)-1]
        else:
            piece=b.piece_at(chess.parse_square(p[-3:-1]))
            expected='Empty' if not piece else ('White ' if piece.color else 'Black ')+chess.piece_name(piece.piece_type)
        assert choices[q['correct']]==expected
for level in range(3):
    group=[g for g in games if g['level']==level]
    sides=collections.Counter(g['pause']%2 for g in group)
    assert sides[0]==sides[1]==[15,20,15][level]*len(games)//100
    print(['Easy','Medium','Hard'][level],sides[0],'White,',sides[1],'Black',min(x['pause'] for x in group),max(x['pause'] for x in group))
print(len(games),'distinct games,',len(positions),'positions,',len(set(g['family'] for g in games)),'opening families,',3*len(games),'correct answers')

print('Mate lines',sum(not g['gain'] for g in games),'material',sum(bool(g['gain']) for g in games))
