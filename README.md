<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/hero.svg">
    <img src=".github/readme/light/hero.svg" alt="GhostVault: A file vault that destroys itself after 4 wrong passwords." width="100%">
  </picture>
</p>

I built GhostVault, a small desktop app that keeps your files in a password-protected vault and **destroys the vault after 4 wrong passwords**. Open the app, enter your password, and your files are inside. I made it with Qt6/QML in a Material You dark style, so it looks at home on Hyprland setups like Caelestia.

| First run | Unlocked | Wrong password |
|---|---|---|
| ![setup](docs/screenshots/setup.png) | ![unlocked](docs/screenshots/unlocked.png) | ![wrong](docs/screenshots/wrong-password.png) |

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/stats.svg">
    <img src=".github/readme/light/stats.svg" alt="4 tries, then it is gone; 128 MiB scrypt memory cost; 0 network calls; 15 tests" width="100%">
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/card-1.svg">
    <img src=".github/readme/light/card-1.svg" alt="The app is the vault: Open it, type the password, and your files are there." width="49%">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/card-2.svg">
    <img src=".github/readme/light/card-2.svg" alt="Nothing recognisable: One encrypted file with no header. It looks like random data." width="49%">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/card-3.svg">
    <img src=".github/readme/light/card-3.svg" alt="Counted before checked: Killing the app mid-guess does not give the attempt back." width="49%">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/card-4.svg">
    <img src=".github/readme/light/card-4.svg" alt="Decrypted in RAM only: Working files are zero-filled and removed when you lock." width="49%">
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/flow.svg">
    <img src=".github/readme/light/flow.svg" alt="What unlocking does: Password, then Attempt + 1, then scrypt, then AES-256-GCM, then Files in RAM" width="100%">
  </picture>
</p>

<a id="features"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-01.svg">
    <img src=".github/readme/light/h-01.svg" alt="Features" width="100%">
  </picture>
</p>

- **The app is the vault.** Launch, type the password, done. No project files, no "open vault" dialogs.
- **Nothing recognisable on disk.** One encrypted file with no header or magic bytes (it looks like random data). File names and contents are only visible after unlocking.
- **Self-destruct.** The 4th wrong password overwrites the vault with random data and deletes it. The attempt is counted *before* the check, so killing the app mid-guess doesn't help.
- **Strong crypto, standard parts.** AES-256-GCM, key from scrypt (128 MiB, `n=2^17`), via the `cryptography` library.
- **Decrypted files live in RAM only** (`$XDG_RUNTIME_DIR` / `/dev/shm`) while unlocked, and are zero-filled and removed when you lock.
- No config, no history, no telemetry, no network access.

<a id="install"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-02.svg">
    <img src=".github/readme/light/h-02.svg" alt="Install" width="100%">
  </picture>
</p>

Arch-based distros (tested target: CachyOS + Hyprland):

```bash
git clone https://github.com/Kavin-JS/ghostvault
cd ghostvault
./scripts/install.sh
```

This installs `pyside6`, `qt6-svg`, `qt6-wayland` and `python-cryptography` with pacman if missing, then adds GhostVault to your app launcher. Remove it with `./scripts/uninstall.sh` (your vault is never touched).

Or build a package: copy `PKGBUILD` somewhere, tag a release, and run `makepkg -si`.

Other distros: install the dependencies listed above (or `pip install cryptography PySide6-Essentials`) and run `make run`.

### Hyprland window rule (optional)

```ini
# Hyprland 0.53+
windowrule = float on, size 460 800, center on, match:class ^local\.ghostvault$
# older
windowrulev2 = float, class:^(local.ghostvault)$
```

<a id="usage"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-03.svg">
    <img src=".github/readme/light/h-03.svg" alt="Usage" width="100%">
  </picture>
</p>

1. **First launch:** choose a password (10+ characters, entered twice).
2. **Add files:** *Add files* / *Add a folder* **move** them into the vault, or press *Open folder* and drop things into the working folder.
3. **Lock vault** re-encrypts and wipes the working folder. Closing the window locks automatically (and stays open if saving fails, so nothing is lost).
4. Forgot the password? There is no recovery. That's the point.

The vault lives at `~/.local/share/ghostvault/data.bin`. Set `GHOSTVAULT_FILE=/some/other/path` to put it elsewhere.

<a id="how-it-works"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-04.svg">
    <img src=".github/readme/light/h-04.svg" alt="How it works" width="100%">
  </picture>
</p>

```
[1 byte attempts used][16 byte salt][12 byte nonce][AES-256-GCM ciphertext + tag]
                                                    └─ tar.gz of the vault contents
```

Unlocking reads the file, writes `attempts+1` to byte 0 and fsyncs, then tries to decrypt. Success resets byte 0 to zero; failure number 4 overwrites the file twice with random data and unlinks it. Symlinks are dereferenced when saving, and extraction uses Python's `data` tar filter.

<a id="threat-model-read-this"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-05.svg">
    <img src=".github/readme/light/h-05.svg" alt="Threat model: read this" width="100%">
  </picture>
</p>

GhostVault protects against someone **using the app** on your machine (a shoulder surfer, a curious roommate, a borrowed laptop). It is **not** magic:

- **The 4-try limit cannot stop offline attacks.** Anyone who copies `data.bin` can reset the counter byte and guess against the copy. What protects you there is a long passphrase and scrypt's cost. Use 5+ random words.
- **Wiping is best-effort.** On SSD/NVMe and copy-on-write filesystems (btrfs, with snapper snapshots!) old blocks can survive overwriting. If you use snapshots, the encrypted vault may be in them.
- **"Existence not stored anywhere" is limited.** The file is indistinguishable from random data, but it still exists, and shell history or recent-file lists elsewhere may mention the app.
- While unlocked, decrypted files are visible to your user and root. Malware or a memory dump while unlocked defeats it.
- This has **not been independently audited.** For serious needs, use LUKS/VeraCrypt (and full-disk encryption underneath).

Details and reporting: see [SECURITY.md](SECURITY.md).

<a id="development"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-06.svg">
    <img src=".github/readme/light/h-06.svg" alt="Development" width="100%">
  </picture>
</p>

```bash
pip install cryptography pytest ruff PySide6-Essentials
make test     # unit tests + a headless QML smoke test
make lint
make run
```

The crypto and vault logic is in `src/ghostvault/core.py` (no GUI imports, fully unit-tested); the Qt bridge is `app.py`; the UI is `Main.qml`.

<a id="license"></a>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/readme/dark/h-07.svg">
    <img src=".github/readme/light/h-07.svg" alt="License" width="100%">
  </picture>
</p>

MIT, see [LICENSE](LICENSE).

---

<p align="center">
  <a href="https://github.com/Kavin-JS">Kavin J S</a> knows the password. Probably. Three tries left.<br>
  <a href="https://kavinjs.me">Portfolio</a> · <a href="https://www.linkedin.com/in/kavinjs/">LinkedIn</a> · <a href="https://leetcode.com/u/kavinjs/">LeetCode</a> · <a href="mailto:kavinjs.dev@gmail.com">Email</a>
</p>
