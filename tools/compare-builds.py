"""Compile the same PGN library two ways without changing the working copy."""
from pathlib import Path
from shutil import copytree, ignore_patterns
from subprocess import run
from tempfile import TemporaryDirectory
import hashlib
import sys

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as temp:
    for encoding in ["raw", "dict"]:
        work = Path(temp) / encoding
        copytree(root, work, ignore=ignore_patterns(".git", ".venv", "__pycache__", "build"))
        run([sys.executable, "generate.py", "--format", encoding],
            check=True, cwd=work, stdout=-1)
        assert (work/"results/audit.json").read_bytes() == (root/"results/audit.json").read_bytes()
        print(f"Move format: {encoding}", flush=True)
        run(["arduino-cli", "compile", "--fqbn", "rp2040:rp2040:rpipico",
             "--output-dir", "build", "firmware/Recall64"], cwd=work, check=True)
        uf2 = (work/"build/Recall64.ino.uf2").read_bytes()
        print("UF2 SHA-256:", hashlib.sha256(uf2).hexdigest(), flush=True)
