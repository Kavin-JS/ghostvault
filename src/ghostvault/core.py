"""Vault format and logic (no GUI).

File layout (the whole vault is ONE file with no magic bytes):

    [1 byte  attempts used]
    [16 bytes scrypt salt]
    [12 bytes AES-GCM nonce]
    [ciphertext + 16-byte GCM tag]   <- encrypted tar.gz of the vault contents

The attempts byte is deliberately outside the authenticated data so it can be
updated in place. See SECURITY.md for what that does and does not protect against.
"""
from __future__ import annotations

import io
import os
import shutil
import tarfile
import tempfile

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAX_ATTEMPTS = 4
SALT_LEN, NONCE_LEN, TAG_LEN = 16, 12, 16
HDR = 1 + SALT_LEN + NONCE_LEN
SCRYPT_N = 2**17  # 128 MiB with r=8. Changing this breaks existing vaults.
MIN_PW_LEN = 10


class WrongPassword(Exception):
    def __init__(self, left: int):
        super().__init__(f"Wrong password. {left} attempt(s) left.")
        self.left = left


class VaultWiped(Exception):
    """Too many wrong attempts: the vault file has been destroyed."""


class NotAVault(Exception):
    """The file is too short or its counter byte is out of range."""


def _key(password: str, salt: bytes) -> bytes:
    return Scrypt(salt=salt, length=32, n=SCRYPT_N, r=8, p=1).derive(password.encode())


def _write_at(path: str, offset: int, data: bytes) -> None:
    with open(path, "r+b", buffering=0) as f:
        f.seek(offset)
        f.write(data)
        os.fsync(f.fileno())


def encrypt_dir(src_dir: str, password: str) -> bytes:
    """Tar+gzip src_dir (symlinks are dereferenced, never stored) and encrypt it."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz", dereference=True) as t:
        for name in sorted(os.listdir(src_dir)):
            # FIFOs/devices would be stored, then refused on extract: vault unopenable.
            t.add(os.path.join(src_dir, name), arcname=name,
                  filter=lambda i: i if i.isreg() or i.isdir() else None)
    salt, nonce = os.urandom(SALT_LEN), os.urandom(NONCE_LEN)
    ct = AESGCM(_key(password, salt)).encrypt(nonce, buf.getvalue(), None)
    return b"\x00" + salt + nonce + ct


def write_atomic(path: str, blob: bytes) -> None:
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(blob)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def wipe_file(path: str) -> None:
    """Best-effort destruction: overwrite with random data twice, then unlink.

    On SSDs/NVMe and copy-on-write filesystems old blocks may survive; the
    encryption is the real protection.
    """
    try:
        size = os.path.getsize(path)
        with open(path, "r+b", buffering=0) as f:
            for _ in range(2):
                f.seek(0)
                left = size
                while left > 0:
                    n = min(left, 1 << 20)
                    f.write(os.urandom(n))
                    left -= n
                os.fsync(f.fileno())
    except OSError:
        pass
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def open_vault(path: str, password: str) -> bytes:
    """Return the decrypted tar.gz bytes.

    The attempt is counted on disk BEFORE the password is checked, so killing
    the process mid-attempt does not give a free guess.
    """
    with open(path, "rb") as f:
        data = f.read()
    if len(data) < HDR + TAG_LEN or data[0] > MAX_ATTEMPTS:
        raise NotAVault("That doesn't look like a vault file.")
    if data[0] >= MAX_ATTEMPTS:  # an earlier final attempt was interrupted
        wipe_file(path)
        raise VaultWiped()
    used = data[0] + 1
    _write_at(path, 0, bytes([used]))
    salt = data[1:1 + SALT_LEN]
    nonce = data[1 + SALT_LEN:HDR]
    try:
        pt = AESGCM(_key(password, salt)).decrypt(nonce, data[HDR:], None)
    except InvalidTag:
        if used >= MAX_ATTEMPTS:
            wipe_file(path)
            raise VaultWiped() from None
        raise WrongPassword(MAX_ATTEMPTS - used) from None
    _write_at(path, 0, b"\x00")  # success resets the counter
    return pt


def extract_to(pt: bytes, dest: str) -> None:
    with tarfile.open(fileobj=io.BytesIO(pt), mode="r:gz") as t:
        t.extractall(dest, filter="data")


def shred_dir(path: str) -> None:
    """Zero-fill files, then remove the tree (the working dir lives in RAM)."""
    for root, _, files in os.walk(path):
        try:
            os.chmod(root, 0o700)  # a read-only folder would keep its plaintext
        except OSError:
            pass
        for fn in files:
            p = os.path.join(root, fn)
            try:
                if os.path.isfile(p) and not os.path.islink(p):
                    with open(p, "r+b", buffering=0) as f:
                        f.write(b"\0" * os.path.getsize(p))
                        os.fsync(f.fileno())
            except OSError:
                pass
    shutil.rmtree(path, ignore_errors=True)


def make_workdir() -> str:
    """Private temp dir on tmpfs so decrypted data never touches the disk."""
    base = os.environ.get("XDG_RUNTIME_DIR") or "/dev/shm"
    return tempfile.mkdtemp(dir=base, prefix=".gv-")


def vault_path() -> str:
    """The app IS the vault: one fixed location (override with GHOSTVAULT_FILE)."""
    env = os.environ.get("GHOSTVAULT_FILE")
    if env:
        return os.path.abspath(os.path.expanduser(env))
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "ghostvault", "data.bin")


def vault_exists() -> bool:
    p = vault_path()
    return os.path.isfile(p) and os.path.getsize(p) >= HDR + TAG_LEN
