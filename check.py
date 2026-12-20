"""Run from a checkout with chess, Node.js and a C++17 compiler. No hardware needed."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
if not __debug__:
    sys.exit("Run without -O so assertions are enabled.")

def run(*cmd, cwd=root, **kwargs):
    return subprocess.run(cmd, cwd=cwd, check=True, **kwargs)

with TemporaryDirectory() as temp:
    work = Path(temp)
    # Rebuilding in isolation protects local data and keeps timing changes out of git.
    for item in ['generate.py', 'memory.py', 'tactical.py', 'validate.py', 'verify.py',
                 'tools/preview.template', 'firmware/Recall64/Recall64.ino',
                 'data/training.pgn', 'data/games.pgn', 'data/sources.csv']:
        (work/item).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root/item, work/item)
    (work/'wokwi').mkdir()
    run(sys.executable, 'generate.py', cwd=work)
    run(sys.executable, 'verify.py', cwd=work)
    for item in ['firmware/Recall64/games.h', 'results/audit.json',
                 'wokwi/Recall64.html', 'wokwi/sketch.ino']:
        assert (root/item).read_bytes() == (work/item).read_bytes(), item
    print('Four generated files reproduced byte for byte.', flush=True)
    run('node', 'tests/preview-test.js')
    for test in ['firmware-test', 'buttons', 'screen-trace']:
        exe = work/(test+'.exe')
        run('g++', '-std=c++17', '-O2', '-I.', '-Itests/mock', f'tests/{test}.cpp', '-o', exe)
        if test == 'screen-trace':
            trace = run(exe, capture_output=True, text=True).stdout
            assert trace == (root/'results/screen-trace.tsv').read_text()
            print('Sample round matches the saved screen trace.', flush=True)
        else:
            run(exe)
    run(sys.executable, 'tests/board.py')
