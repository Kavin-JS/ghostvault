import io
import os
import tarfile

import pytest

from ghostvault import core

PW = "correct-horse-1"


def test_roundtrip(vault, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    core.extract_to(core.open_vault(str(vault), PW), str(out))
    assert (out / "a.txt").read_text() == "secret"
    assert (out / "sub" / "b.bin").read_bytes() == b"\x00\x01\x02"


def test_file_has_no_recognisable_header(vault):
    data = vault.read_bytes()
    assert not data.startswith((b"\x1f\x8b", b"ustar", b"GHOST"))
    assert data[0] == 0


def test_wrong_password_counts_down(vault):
    for expected_left in (3, 2, 1):
        with pytest.raises(core.WrongPassword) as e:
            core.open_vault(str(vault), "nope")
        assert e.value.left == expected_left
    assert vault.read_bytes()[0] == 3


def test_fourth_wrong_attempt_destroys_vault(vault):
    for _ in range(3):
        with pytest.raises(core.WrongPassword):
            core.open_vault(str(vault), "nope")
    with pytest.raises(core.VaultWiped):
        core.open_vault(str(vault), "nope")
    assert not vault.exists()


def test_correct_password_resets_counter(vault):
    for _ in range(3):
        with pytest.raises(core.WrongPassword):
            core.open_vault(str(vault), "nope")
    core.open_vault(str(vault), PW)
    assert vault.read_bytes()[0] == 0
    with pytest.raises(core.WrongPassword) as e:  # full budget again
        core.open_vault(str(vault), "nope")
    assert e.value.left == 3


def test_interrupted_final_attempt_still_wipes(vault):
    """Process killed after the counter hit 4 but before the wipe ran."""
    blob = bytearray(vault.read_bytes())
    blob[0] = core.MAX_ATTEMPTS
    vault.write_bytes(bytes(blob))
    with pytest.raises(core.VaultWiped):
        core.open_vault(str(vault), PW)  # even the RIGHT password is refused
    assert not vault.exists()


def test_not_a_vault_is_left_untouched(tmp_path):
    f = tmp_path / "random.bin"
    f.write_bytes(b"\xff" * 200)  # counter byte out of range
    with pytest.raises(core.NotAVault):
        core.open_vault(str(f), PW)
    assert f.read_bytes() == b"\xff" * 200
    short = tmp_path / "short"
    short.write_bytes(b"\x00" * 10)
    with pytest.raises(core.NotAVault):
        core.open_vault(str(short), PW)
    assert short.exists()


def test_tampered_ciphertext_is_rejected(vault):
    blob = bytearray(vault.read_bytes())
    blob[-1] ^= 1
    vault.write_bytes(bytes(blob))
    with pytest.raises(core.WrongPassword):
        core.open_vault(str(vault), PW)


def test_fresh_salt_and_nonce_each_encrypt(tmp_path):
    d = tmp_path / "d"
    d.mkdir()
    (d / "x").write_text("x")
    a, b = core.encrypt_dir(str(d), PW), core.encrypt_dir(str(d), PW)
    assert a[1:29] != b[1:29] and a != b


def test_symlinks_are_dereferenced_not_stored(tmp_path):
    d = tmp_path / "d"
    d.mkdir()
    target = tmp_path / "outside.txt"
    target.write_text("data")
    os.symlink(str(target), str(d / "link"))  # absolute symlink
    out = tmp_path / "out"
    out.mkdir()
    core.extract_to(core.open_vault(*_make(tmp_path, d)), str(out))
    assert not (out / "link").is_symlink()
    assert (out / "link").read_text() == "data"


def test_fifo_in_vault_does_not_make_it_unopenable(tmp_path):
    src, out = tmp_path / "src", tmp_path / "out"
    src.mkdir(), out.mkdir()
    (src / "a.txt").write_text("hi")
    os.mkfifo(src / "pipe")
    vault = str(tmp_path / "v")
    core.write_atomic(vault, core.encrypt_dir(str(src), "correct horse battery"))
    core.extract_to(core.open_vault(vault, "correct horse battery"), str(out))
    assert (out / "a.txt").read_text() == "hi"


def _make(tmp_path, src):
    p = tmp_path / "v.bin"
    core.write_atomic(str(p), core.encrypt_dir(str(src), PW))
    return str(p), PW


def test_extract_blocks_path_traversal(tmp_path):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        info = tarfile.TarInfo("../evil.txt")
        info.size = 1
        t.addfile(info, io.BytesIO(b"x"))
    dest = tmp_path / "dest"
    dest.mkdir()
    with pytest.raises(tarfile.TarError):
        core.extract_to(buf.getvalue(), str(dest))
    assert not (tmp_path / "evil.txt").exists()


def test_write_atomic_leaves_no_temp_files(tmp_path):
    core.write_atomic(str(tmp_path / "v"), b"x" * 64)
    assert [p.name for p in tmp_path.iterdir()] == ["v"]


def test_shred_dir_removes_tree(tmp_path):
    d = tmp_path / "w"
    (d / "n").mkdir(parents=True)
    (d / "n" / "f").write_text("secret")
    core.shred_dir(str(d))
    assert not d.exists()


def test_shred_dir_removes_read_only_folders(tmp_path):
    work = tmp_path / "work"
    (work / "ro").mkdir(parents=True)
    (work / "ro" / "secret").write_text("x")
    (work / "ro").chmod(0o500)
    core.shred_dir(str(work))
    assert not work.exists()


def test_vault_path_env_override(monkeypatch, tmp_path):
    monkeypatch.setenv("GHOSTVAULT_FILE", str(tmp_path / "x.bin"))
    assert core.vault_path() == str(tmp_path / "x.bin")
    assert not core.vault_exists()
