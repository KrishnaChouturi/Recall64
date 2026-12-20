"""Turn standard-start PGNs into the database, audit file, storage test and Wokwi sketch."""

from pathlib import Path
import html, zlib
import argparse, csv, json, random, struct, unicodedata
from contextlib import ExitStack
from timeit import repeat
import chess
import chess.pgn
from memory import prompts
import chess.engine

ROOT = Path(__file__).resolve().parent
FW = ROOT / "firmware" / "Recall64"


def short(value, limit):
    text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return " ".join("".join(ch if ch.isprintable() else " " for ch in text).split())[
        :limit
    ]


def questions(board, history, rng, prefer_full=True):
    """Ask about a changed square, a unique piece and a count. No board is shown."""
    out = []

    def add(prompt, answer, others):
        choices = [answer] + rng.sample(sorted(set(others) - {answer}), 3)
        rng.shuffle(choices)
        out.append(dict(prompt=prompt, choices=choices, correct=choices.index(answer)))

    def name(piece):
        return ("White " if piece.color else "Black ") + chess.piece_name(
            piece.piece_type
        )

    initial = chess.Board()
    changed = [
        sq
        for sq in chess.SQUARES
        if board.piece_at(sq) != initial.piece_at(sq)
        and sq != history[-1].to_square
        and sq != history[-1].from_square
    ]
    targets = [sq for sq in changed if bool(board.piece_at(sq)) == prefer_full]
    target = rng.choice(targets or changed or list(chess.SQUARES))
    answer = board.piece_at(target)
    names = [name(chess.Piece(pt, c)) for pt in chess.PIECE_TYPES for c in chess.COLORS]
    add(
        "What is on " + chess.square_name(target) + "?",
        name(answer) if answer else "Empty",
        ["Empty"] + names,
    )
    unique = [
        (p, sq)
        for sq, p in board.piece_map().items()
        if len(board.pieces(p.piece_type, p.color)) == 1
    ]
    moved = [(p, sq) for p, sq in unique if sq in changed]
    p, sq = rng.choice(moved or unique)
    add("Find " + name(p), chess.square_name(sq), chess.SQUARE_NAMES)
    c = chess.WHITE if prefer_full else chess.BLACK
    count = chess.popcount(board.occupied_co[c])
    # Count every remaining unit including king and pawns.
    low = min(13, max(1, count - rng.randrange(4)))
    add(
        ("White" if c else "Black") + " total units?",
        str(count),
        [str(n) for n in range(low, low + 4)],
    )
    return out


def candidate(engine,moves,depth,gap):
    """A played first choice must lead to a short mate or concrete material gain."""
    from tactical import valid_first, line, material
    b=chess.Board()
    for i,m in enumerate(moves[:43]):
        if i>=10 and valid_first(b,m):
            r=engine.analyse(b,chess.engine.Limit(depth=depth),multipv=2)
            if len(r)==2 and r[0].get("pv",[None])[0]==m:
                scores=[x["score"].pov(b.turn).score(mate_score=100000) for x in r]
                pv=r[0]["pv"]
                k,hint=line(b,pv)
                if k and scores[0]>=180 and scores[0]-scores[1]>=gap and scores[1]<=110:
                    t=b.copy()
                    for a in pv[:k]: t.push(a)
                    gain=0 if t.is_checkmate() else material(t,b.turn)-material(b,b.turn)
                    if not gain or k>=3:
                        return i,scores,pv[:k],hint,gain
        b.push(m)
    return None


def read_games(path, engine=None, depth=14, gap=200, limit=1000, seed=64):
    rng = random.Random(seed)
    games, seen = [], set()
    with open(path, encoding="utf-8-sig") as stream:
        while len(games) < limit:
            g = chess.pgn.read_game(stream)
            if g is None:
                break
            h = g.headers
            moves = list(g.mainline_moves())
            if (
                g.errors
                or g.board().fen() != chess.STARTING_FEN
                or type(g.board()) is not chess.Board
                or g.board().chess960
            ):
                raise ValueError(f"Invalid or non-standard game: {h['Event']}")
            if not 3 <= len(moves) <= 1024:
                continue
            if tuple(moves) in seen:
                continue
            seen.add(tuple(moves))
            theme = short(h.get("Theme", ""), 18)
            scores = []
            gain=int(h.get("Gain",0))
            if "PausePly" in h:
                cut = int(h["PausePly"])
                kind = "marked" if theme else "recall"
            else:
                if theme:
                    raise ValueError("A Theme requires PausePly")
                found = candidate(engine, moves, depth, gap) if engine else None
                if found:
                    cut,scores,pv,theme,gain=found
                    moves=moves[:cut]+pv
                    kind="candidate"
                else:
                    continue
            if not 10 <= cut <= 42 or cut>=len(moves):
                raise ValueError("PausePly must be 10 to 42 with a following solution")
            b = chess.Board()
            san = []
            for i, m in enumerate(moves):
                if i == cut:
                    fen = b.fen()
                    qs = questions(b, moves[:i], rng, len(games) % 2 == 0)
                san.append(b.san(m))
                b.push(m)
            if "TrainingID" in h and "PausePly" in h and cut>=10:
                qs = prompts(san, h, seed)
            title = h.get("Title") or h["Event"]
            if title == "?":
                title = h["White"] + " - " + h["Black"]
            games.append(
                dict(
                    title=short(title, 20) or "Game",
                    moves=san,
                    pause=cut,
                    level=int(cut >= 17) + int(cut >= 29),
                    gain=gain,
                    family=h.get("Opening","Other").split(":")[0],
                    eco=h.get("ECO",""),
                    kind=kind,
                    theme=theme,
                    engine_scores=scores,
                    fen=fen,
                    questions=qs,
                )
            )
    if not games:
        raise ValueError("No qualifying tactics. Use data/training.pgn or supply --stockfish for raw PGN.")
    return games


def dictionary(tokens):
    words = list(dict.fromkeys(tokens))
    ids = {word: i for i, word in enumerate(words)}
    pool, offsets = bytearray(), []
    for word in words:
        offsets.append(len(pool))
        pool.extend(word.encode("ascii") + b"\0")
    width = 1 if len(words) <= 256 else 2
    ow = 2 if len(pool) <= 65535 else 4
    return [ids[t] for t in tokens], width, pool, offsets, ow


def pack(games):
    buf = bytearray()
    for g in games:
        board = chess.Board()
        for san in g["moves"]:
            m = board.parse_san(san)
            code = m.from_square | m.to_square << 6 | (m.promotion or 0) << 12
            buf.extend(struct.pack("<H", code))
            board.push(m)
    return buf


def unpack(buf, lengths):
    it = struct.iter_unpack("<H", buf)
    result = []
    for size in lengths:
        b = chess.Board()
        for _ in range(size):
            v = next(it)[0]
            move = chess.Move(v & 63, (v >> 6) & 63, ((v >> 12) & 7) or None)
            result.append(b.san(move))
            b.push(move)
    return result


def benchmark(games):
    tokens = [m for g in games for m in g["moves"]]
    lengths = [len(g["moves"]) for g in games]
    ids, w, pool, offsets, ow = dictionary(tokens)
    raw = b"\0".join(t.encode() for t in tokens) + b"\0"
    table = struct.pack("<" + ("H" if ow == 2 else "I") * len(offsets), *offsets)
    data = struct.pack("<" + ("B" if w == 1 else "H") * len(ids), *ids)
    buf = pack(games)

    def decode_dict():
        result = []
        for i in range(0, len(data), w):
            j = int.from_bytes(data[i : i + w], "little") * ow
            start = int.from_bytes(table[j : j + ow], "little")
            result.append(pool[start : pool.index(0, start)].decode())
        return result

    rows = []
    for name, size, decoder in [
        ("Null-terminated SAN", len(raw), lambda: raw[:-1].decode().split(chr(0))),
        ("SAN dictionary", len(table) + len(pool) + len(data), decode_dict),
        ("16-bit moves", len(buf), lambda: unpack(buf, lengths)),
    ]:
        if decoder() != tokens:
            raise ValueError("Encoding changed the game")
        us = min(repeat(decoder, number=1, repeat=3)) * 1e6 / len(tokens)
        rows.append(
            (name, len(tokens), size, round(size / len(tokens), 3), round(us, 4))
        )
    return rows


def header(games, raw=False):
    def quote(s):
        return json.dumps(s).replace("?", r"\?")

    def array(entries):
        return "{" + ",".join(map(str, entries)) + "}"

    def numbers(typ, name, data):
        return (
            "static const "
            + typ
            + " "
            + name
            + "[] = {\n"
            + ",\n".join(
                "  " + ",".join(map(str, data[i : i + 32]))
                for i in range(0, len(data), 32)
            )
            + "\n};"
        )

    lines = [
        "// Generated by generate.py. Change the PGN and regenerate.",
        "struct Question { const char *prompt; const char *options[4]; uint8_t correct; };",
        "struct Game { const char *title, *theme; uint32_t start; uint16_t length, cut, family; uint8_t level, gain; Question q[3]; };",
    ]
    tokens = [m for g in games for m in g["moves"]]
    ids, w, pool, offsets, ow = dictionary(tokens)
    if raw:
        lines.extend(
            [
                numbers(
                    "char", "textPool", b"".join(t.encode() + b"\0" for t in tokens)
                ),
                "static const char *moveAt(const Game &g, int i) { const char *p=textPool+g.start; while(i-->0) p+=strlen(p)+1; return p; }",
            ]
        )
    else:
        lines.extend(
            [
                numbers("char", "textPool", pool),
                numbers(f"uint{8*ow}_t", "wordOffsets", offsets),
                numbers(f"uint{8*w}_t", "wordIds", ids),
                "static const char *moveAt(const Game &g, int i) { return textPool+wordOffsets[wordIds[g.start+i]]; }",
            ]
        )
    lines.append("static const Game games[] = {")
    families = {}
    start = 0
    for g in games:
        qs = [
            array([quote(q["prompt"]), array(map(quote, q["choices"])), q["correct"]])
            for q in g["questions"]
        ]
        lines.append(
            "  "
            + array(
                [
                    quote(g["title"]),
                    quote(g["theme"]),
                    start,
                    len(g["moves"]),
                    g["pause"],
                    families.setdefault(g["family"],len(families)),
                    g["level"],
                    g["gain"],
                    array(qs),
                ]
            )
            + ","
        )
        start += sum(len(s) + 1 for s in g["moves"]) if raw else len(g["moves"])
    lines.append("};\nstatic const int GAME_COUNT = sizeof(games)/sizeof(games[0]);")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pgn", type=Path, nargs="?", default=ROOT / "data/training.pgn")
    ap.add_argument(
        "--stockfish", type=Path, help="Optional UCI executable for unmarked games"
    )
    ap.add_argument("--depth", type=int, default=14)
    ap.add_argument("--gap", type=int, default=200)
    ap.add_argument("--limit", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=64)
    ap.add_argument("--format", choices=["auto", "raw", "dict"], default="auto")
    args = ap.parse_args()
    if args.limit < 1 or args.depth < 1 or args.gap < 0:
        ap.error("Use a positive limit/depth and a nonnegative gap")
    with ExitStack() as stack:
        engine = (
            stack.enter_context(
                chess.engine.SimpleEngine.popen_uci(str(args.stockfish.resolve()))
            )
            if args.stockfish
            else None
        )
        games = read_games(
            args.pgn, engine, args.depth, args.gap, args.limit, args.seed
        )
    if any(not g["theme"] for g in games):
        raise ValueError("Use the vetted training.pgn with marked tactical checkpoints.")
    from validate import check_line
    for g in games:
        check_line(g)
    rows = benchmark(games)
    if any(g["kind"] == "candidate" for g in games):
        print(
            "Engine candidates require review. See results/audit.json, then tag the source PGN."
        )
    raw = args.format == "raw" or (args.format == "auto" and rows[0][2] <= rows[1][2])
    print("Firmware move storage:", "raw" if raw else "dictionary")
    pack_id=zlib.crc32(json.dumps(games,sort_keys=True).encode())
    db = header(games, raw) + f"static const uint32_t PACK_ID = {pack_id}u;\n"
    sketch = (FW / "Recall64.ino").read_text(encoding="utf-8")
    full = sketch.replace('#include "games.h"', db)
    results = ROOT / "results"
    results.mkdir(exist_ok=True)
    (results / "audit.json").write_text(json.dumps(games, indent=2))
    with open(results / "storage.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "format",
                "plies",
                "move_bytes",
                "bytes_per_ply",
                "python_us_per_ply_best_of_3",
            ]
        )
        writer.writerows(rows)
    (FW / "games.h").write_text(db)
    (ROOT / "wokwi/sketch.ino").write_text(full)
    template = (ROOT / "tools/preview.template").read_text(encoding="utf-8")
    page = template.replace("@@PACK@@",str(pack_id)).replace(
        "@@GAMES@@", json.dumps(games).replace("<", r"\u003c")
    ).replace("@@SOURCE@@", html.escape(full))
    (ROOT / "wokwi/Recall64.html").write_text(page, encoding="utf-8")
    print(len(games), "games,", len(games) * 3, "questions")
    for name, _, size, _, us in rows:
        print(f"{name}: {size} bytes, {us} us/ply (host Python)")
    print(
        "Review results/audit.json, then paste wokwi/sketch.ino or upload firmware/Recall64."
    )


if __name__ == "__main__":
    main()
