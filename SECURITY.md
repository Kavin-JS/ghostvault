# Security

## Design

- Cipher: AES-256-GCM, random 96-bit nonce per save, no associated data.
- KDF: scrypt, `n=2^17, r=8, p=1`, random 128-bit salt per save.
- The attempts counter (byte 0) is intentionally **unauthenticated** so it can be updated in place. An attacker with write access to the file can reset it. This is inherent to any local attempt limit and is why a strong passphrase matters.
- Working files are extracted to a private tmpfs directory (`$XDG_RUNTIME_DIR` or `/dev/shm`), then zero-filled and removed on lock.
- Passwords exist as Python strings in process memory while the vault is unlocked; Python cannot reliably scrub them.

## Known limitations

- Offline brute force is only limited by scrypt cost and your passphrase.
- Secure deletion is not guaranteed on SSDs, flash, or copy-on-write filesystems/snapshots.
- Choosing a wrong file in an old "pick a vault" flow could modify its first byte (the current app only uses its own fixed path).
- Not independently audited.

## Reporting a vulnerability

Please open a **private** security advisory on GitHub (Security tab → "Report a vulnerability") rather than a public issue.
