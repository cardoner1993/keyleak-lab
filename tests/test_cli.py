import os
import subprocess
import sys
from pathlib import Path


def _tree(root: Path) -> dict:
    return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_demo_prints_the_matrix_and_leaves_home_alone(tmp_path):
    (tmp_path / ".aws").mkdir()
    (tmp_path / ".aws" / "credentials").write_text("[default]\naws_access_key_id = untouched\n")
    before = _tree(tmp_path)
    env = {**os.environ, "HOME": str(tmp_path), "USERPROFILE": str(tmp_path)}
    proc = subprocess.run([sys.executable, "-m", "keyleak", "demo"], env=env, capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    assert "Key in the agent's environment" in proc.stdout
    assert "LEAKED" in proc.stdout and "Stolen value reused outside the task" in proc.stdout
    table = proc.stdout.split("\n\n")[1]
    assert "ERROR" not in table
    assert _tree(tmp_path) == before
