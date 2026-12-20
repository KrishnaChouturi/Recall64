"""Reject solutions with no visible payoff. Values are pawn units, not engine scores."""
import chess
def balance(b, us):
    return sum((0,1,3,3,5,9,0)[p.piece_type]*(1 if p.color==us else -1)
               for p in b.piece_map().values())
def check_line(g):
    b=chess.Board(g['fen'])
    us=b.turn
    before=balance(b,us)
    sequence=g['moves'][g['pause']:]
    if not sequence or len(sequence)%2!=1 or len(sequence)>9:
        raise ValueError('Expected the attacking side to finish a short line.')
    for san in sequence:
        b.push_san(san)
    gain=balance(b,us)-before
    if g['gain']==0:
        if not b.is_checkmate(): raise ValueError('Missing mate')
    elif g['gain']!=gain or gain<2 or balance(b,us)<2 or b.is_game_over():
        raise ValueError('Material gain did not match the solution.')
