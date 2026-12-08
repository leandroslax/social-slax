import importlib.util
from pathlib import Path
import stat
import pytest

p = Path(__file__).resolve().parents[2] / "scripts/pair-opencode.py"
spec = importlib.util.spec_from_file_location("pairing_helper", p)
pairing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pairing)


def test_pairing_only_accepts_fresh_local_service_links():
    assert (
        pairing.local_pairing_url("http://localhost:49374/auth/connect/abcdefgh")
        == "http://127.0.0.1:49374/auth/connect/abcdefgh"
    )
    for url in [
        "https://example.com/auth/connect/abcdefgh",
        "http://127.0.0.1:49374/api/info",
        "http://user:pass@127.0.0.1:49374/auth/connect/abcdefgh",
        "http://127.0.0.1:49374/auth/connect/abcdefgh?remote=1",
    ]:
        with pytest.raises(ValueError):
            pairing.local_pairing_url(url)


def test_service_secret_is_private_and_never_overwrites(tmp_path):
    folder = tmp_path / "private-pairing"
    target = pairing.save_new_session(folder, "synthetic-session-for-test-only")
    assert stat.S_IMODE(target.stat().st_mode) == 0o600
    with pytest.raises(FileExistsError):
        pairing.save_new_session(folder, "different-test-session")
    assert target.read_text() == "synthetic-session-for-test-only"
