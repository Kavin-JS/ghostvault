import pytest

from ghostvault import core


@pytest.fixture(autouse=True)
def fast_kdf(monkeypatch):
    """Cheap scrypt so the suite runs in seconds."""
    monkeypatch.setattr(core, "SCRYPT_N", 2**10)


@pytest.fixture
def vault(tmp_path):
    src = tmp_path / "src"
    (src / "sub").mkdir(parents=True)
    (src / "a.txt").write_text("secret")
    (src / "sub" / "b.bin").write_bytes(b"\x00\x01\x02")
    path = tmp_path / "data.bin"
    core.write_atomic(str(path), core.encrypt_dir(str(src), "correct-horse-1"))
    return path
