"""Qt/QML front-end for GhostVault."""
from __future__ import annotations

import os
import shutil
import sys
import threading

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from . import core

HERE = os.path.dirname(os.path.abspath(__file__))


def local(u) -> str:
    if isinstance(u, QUrl):
        return u.toLocalFile()
    s = str(u)
    return QUrl(s).toLocalFile() if s.startswith("file:") else s


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return ""


class Backend(QObject):
    unlockedChanged = Signal()
    busyChanged = Signal()
    hasVaultChanged = Signal()
    itemsChanged = Signal()
    failed = Signal(str, int)  # message, attempts left (-1 = not applicable)
    wiped = Signal()
    info = Signal(str)
    _done = Signal(object)

    def __init__(self):
        super().__init__()
        self._unlocked = False
        self._busy = False
        self._workdir = ""
        self._path = None
        self._pw = None
        self._done.connect(self._on_done)  # queued back onto the GUI thread

    # ---- properties exposed to QML
    @Property(bool, notify=unlockedChanged)
    def unlocked(self):
        return self._unlocked

    @Property(bool, notify=busyChanged)
    def busy(self):
        return self._busy

    @Property(str, notify=unlockedChanged)
    def workdir(self):
        return self._workdir

    @Property(bool, notify=hasVaultChanged)
    def hasVault(self):
        return core.vault_exists()

    @Property("QVariantList", notify=itemsChanged)
    def items(self):
        out = []
        if self._workdir and os.path.isdir(self._workdir):
            entries = sorted(
                os.scandir(self._workdir),
                key=lambda e: (not e.is_dir(), e.name.lower()),
            )
            for e in entries:
                try:
                    size = "" if e.is_dir() else human(e.stat().st_size)
                except OSError:
                    size = ""
                out.append({"name": e.name, "size": size, "isDir": e.is_dir()})
        return out

    @Slot()
    def refreshItems(self):
        self.itemsChanged.emit()

    def _set_busy(self, v: bool):
        self._busy = v
        self.busyChanged.emit()

    # ---- worker plumbing (scrypt is slow on purpose; keep the UI responsive)
    def _run(self, fn):
        self._set_busy(True)

        def work():
            try:
                res = ("ok", fn())
            except core.WrongPassword as e:
                res = ("wrong", e.left)
            except core.VaultWiped:
                res = ("wiped", None)
            except Exception as e:  # noqa: BLE001 - surface any failure to the UI
                res = ("err", str(e))
            self._done.emit(res)

        threading.Thread(target=work, daemon=True).start()

    @Slot(object)
    def _on_done(self, res):
        self._set_busy(False)
        kind, val = res
        if kind == "ok":
            self._path, self._pw, self._workdir = val
            self._unlocked = True
            self.unlockedChanged.emit()
            self.hasVaultChanged.emit()
            self.itemsChanged.emit()
        elif kind == "wrong":
            self.failed.emit("Wrong password.", val)
        elif kind == "wiped":
            self.hasVaultChanged.emit()
            self.wiped.emit()
        else:
            self.failed.emit(val, -1)

    # ---- actions
    @Slot(str)
    def setupVault(self, pw):
        p = core.vault_path()

        def fn():
            if core.vault_exists():
                raise RuntimeError("A vault already exists.")
            os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True)
            wd = core.make_workdir()
            try:
                core.write_atomic(p, core.encrypt_dir(wd, pw))
            except Exception:
                core.shred_dir(wd)
                raise
            return (p, pw, wd)

        self._run(fn)

    @Slot(str)
    def unlock(self, pw):
        p = core.vault_path()

        def fn():
            pt = core.open_vault(p, pw)
            wd = core.make_workdir()
            try:
                core.extract_to(pt, wd)
            except Exception:
                core.shred_dir(wd)
                raise
            return (p, pw, wd)

        self._run(fn)

    @Slot(list)
    def addPaths(self, urls):
        if not self._unlocked:
            return
        n = 0
        for u in urls:
            src = local(u)
            name = os.path.basename(src.rstrip("/")) or "item"
            dest, i = os.path.join(self._workdir, name), 1
            while os.path.exists(dest):
                dest = os.path.join(self._workdir, f"{name}_{i}")
                i += 1
            try:
                shutil.move(src, dest)
                n += 1
            except (OSError, shutil.Error) as e:
                self.failed.emit(f"Move failed: {e}", -1)
                return
        self.itemsChanged.emit()
        self.info.emit(f"Moved {n} item(s) in. Lock to save.")

    @Slot()
    def openFolder(self):
        if self._unlocked:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._workdir))

    @Slot(result=bool)
    def lock(self):
        if not self._unlocked:
            return True
        try:
            core.write_atomic(self._path, core.encrypt_dir(self._workdir, self._pw))
        except Exception as e:  # noqa: BLE001
            self.failed.emit(f"Save failed, vault left unlocked: {e}", -1)
            return False
        core.shred_dir(self._workdir)
        self._workdir, self._path, self._pw = "", None, None
        self._unlocked = False
        self.unlockedChanged.emit()
        self.itemsChanged.emit()
        self.info.emit("")
        return True


def main() -> None:
    app = QGuiApplication(sys.argv)
    app.setApplicationName("GhostVault")
    app.setDesktopFileName("local.ghostvault")  # Wayland app_id
    backend = Backend()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(os.path.join(HERE, "Main.qml")))
    if not engine.rootObjects():
        sys.exit(1)
    rc = app.exec()
    backend.lock()  # last-resort save if we quit while unlocked
    sys.exit(rc)
