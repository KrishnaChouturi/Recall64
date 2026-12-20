import chess
values=(0,1,3,3,5,9,0)
def material(b,c):
 return sum(values[p.piece_type]*(1 if p.color==c else -1) for p in b.piece_map().values())
def line(b, pv):
 # A favorable exchange must hold through the engine's reply and not end mid-recapture.
 t=b.copy();us=t.turn; base=material(t,us)
 hits=[];motive='';checks=[];takes=[]
 for i,m in enumerate(pv[:10]):
  if i%2==0:
   if t.gives_check(m):checks.append(i)
   if t.is_capture(m):takes.append(i)
  t.push(m)
  if i%2==0:
   if t.is_checkmate():return i+1,'Mate in '+str(i//2+1)
   if i>=7:continue
   if material(t,us)-base>=2 and material(t,us)>=2 and not t.is_stalemate():
    if len(pv)<=i+1:continue
    reply=t.copy();reply.push(pv[i+1])
    if material(reply,us)-base<2 or material(reply,us)<2:continue
    # Reject if an immediate recapture can erase this gain.
    if any(material(t,us)-values[t.piece_type_at(mv.to_square) or 1]-base<2 for mv in t.generate_legal_captures() if mv.to_square==m.to_square):continue
    if b.is_en_passant(pv[0]):label='En passant'
    elif 0 in checks:label='Look for check'
    elif 0 in takes:label='Look for capture'
    else:label='Double attack'
    hits.append((i+1,label))
 return hits[0] if hits else (0,'')
def valid_first(b,m):
 if b.is_check() or b.is_game_over() or (b.move_stack and b.peek().to_square==m.to_square):return False
 if b.gives_check(m) or b.is_capture(m):return True
 t=b.copy();t.push(m)
 targets=[s for s in t.attacks(m.to_square) if t.color_at(s)==t.turn and t.piece_type_at(s)>1]
 return len(targets)>=2
def parsepv(b,s):
 p=b.copy(); moves=[]
 for x in s.split():
  x=x.split('.')[-1]
  if x:moves.append(p.push_san(x))
 return moves
