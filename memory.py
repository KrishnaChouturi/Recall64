"""Order, occupancy and sequence recall from a hidden board. One prompt per visit."""
import random
import chess

def prompts(moves, headers, seed):
    n = int(headers['PausePly'])
    line = moves[:n]
    rng = random.Random(str(seed) + headers['TrainingID'])
    side = n % 2
    out = []
    def ask(prompt, answer, options):
        choices = sorted(set(options))
        assert len(choices) == 4 and answer in choices and len(prompt)<=21
        rng.shuffle(choices)
        out.append(dict(prompt=prompt, choices=choices, correct=choices.index(answer)))
    # Ask for a move by the side that will face the tactic.
    candidates = [j for j in range(2, n-2) if j%2 == side]
    j = rng.choice(candidates)
    other = sorted(set(line[side::2]) - {line[j]})
    picks = [line[j]] + rng.sample(other, 3)
    ask(('White' if j%2==0 else 'Black')+' move '+str(j//2+1)+'?',line[j],picks)
    board = chess.Board()
    for san in line: board.push_san(san)
    initial = chess.Board()
    last = board.peek()
    changed = [s for s in chess.SQUARES if s not in (last.from_square,last.to_square)
               and board.piece_at(s)!=initial.piece_at(s)]
    occupied = [s for s in changed if board.piece_at(s)]
    own = [s for s in occupied if board.color_at(s) == (side == 0)]
    sq = rng.choice((own or occupied) if occupied and rng.random()<.8 else changed)
    piece = board.piece_at(sq)
    def label(p):
        if p is None: return 'Empty'
        return ('White ' if p.color else 'Black ') + chess.piece_name(p.piece_type)
    actual = label(piece)
    others = sorted({label(board.piece_at(s)) for s in occupied} - {actual,'Empty'})
    rng.shuffle(others)
    extras = sorted({label(p) for p in initial.piece_map().values()} - set(others) - {actual})
    rng.shuffle(extras)
    ask('What is on '+chess.square_name(sq)+'?',actual,([actual]+(['Empty'] if piece else [])+others+extras)[:4])
    # The named reference move must be unambiguous even if the SAN occurs twice.
    anchors = [k for k in range(2,n-1) if (k-1)%2==side and k-1!=j and line.count(line[k])==1
               and len(set(line[(k-1)%2::2]))>=4]
    k = rng.choice(anchors)
    prev = line[k-1]
    options = sorted(set(line[(k-1)%2::2])-{prev})
    ask('Just before '+line[k]+'?',prev,[prev]+rng.sample(options,3))
    return out
