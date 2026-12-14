"""scripts/patch_ces_alfred.py never writes the legacy store bridge by default.

Plan 21's final review, #9: the legacy writers refuse ``store_path=None``, and the script that
drives ``capture_ces_alfred_window`` must not resolve an omitted ``--store`` to the bridge when it
writes (the review of that item's /deferred fix, 2026-09-25).
"""

from __future__ import annotations

import importlib.util

import pytest
from nfp_lookups.paths import BASE_DIR


def _load_script():
    """Import scripts/patch_ces_alfred.py by path (scripts/ is not on testpaths)."""
    path = BASE_DIR / "scripts" / "patch_ces_alfred.py"
    spec = importlib.util.spec_from_file_location("patch_ces_alfred", path)
    assert spec and spec.loader, f"cannot load {path}"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_apply_without_a_store_is_refused_before_any_capture(monkeypatch, capsys):
    script = _load_script()
    calls = []
    monkeypatch.setattr(script, "capture_ces_alfred_window", lambda **kw: calls.append(kw))
    monkeypatch.setattr("sys.argv", ["patch_ces_alfred.py", "--apply"])
    with pytest.raises(SystemExit) as exited:
        script.main()
    assert exited.value.code == 2 and calls == []
    assert "--apply writes the store: name it with --store" in capsys.readouterr().err
