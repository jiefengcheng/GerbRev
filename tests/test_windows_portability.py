"""Bounded portability checks. They do not execute a Windows trim."""
import json
import ntpath
import os
from pathlib import Path
from unittest.mock import patch

from src.gerber_u05.workspace import configure
from src.platform_binding import check_runtime, windows_execution
from src.stage_abi.store import ArtifactStore, owner_state, process_identity


def test_explicit_workspace_does_not_require_a_portable_marker(tmp_path, monkeypatch):
    monkeypatch.setenv("GERBER_U05_WORKSPACE", str(tmp_path))
    monkeypatch.setenv("PCB_CLEANUP_WORKSPACE", str(tmp_path))
    assert configure() == tmp_path.resolve()


def test_artifacts_use_windows_ordinary_filenames(tmp_path):
    store = ArtifactStore(tmp_path / "store")
    reference = store.put("geometry", b"local bounded operand")
    names = [path.name for path in (tmp_path / "store" / "artifacts").iterdir()]
    assert names and all(not ntpath.isreserved(name) and ":" not in name for name in names)
    assert store.get(reference) == b"local bounded operand"
    assert ":" in reference["artifact_id"]


def test_missing_ps_does_not_report_a_dead_owner_live():
    owner = {"host": os.uname().nodename if hasattr(os, "uname") else "host", "pid": 2147483647, "start": None}
    import socket
    owner["host"] = socket.gethostname()
    with patch("shutil.which", return_value=None):
        assert process_identity(owner["pid"]) is None
        assert owner_state(owner) != "LIVE"


def test_runtime_pins_match_this_interpreter():
    pinned = json.loads(Path("contracts/gerber_u05/runtime.json").read_text())
    proof = check_runtime(pinned["packages"], expected_geos=pinned["geos"])
    assert proof["passed"]
    assert proof["windows_execution"] == windows_execution() == "NOT_RUN"
