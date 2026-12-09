"""Loads the real QML headlessly. Skipped when PySide6 isn't installed."""
import os

import pytest

pytest.importorskip("PySide6.QtQml")


def test_qml_loads_and_vault_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    monkeypatch.setenv("GHOSTVAULT_FILE", str(tmp_path / "v" / "data.bin"))
    os.chmod(tmp_path, 0o700)

    from PySide6.QtCore import QEventLoop, QTimer, QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine

    from ghostvault import app, core

    monkeypatch.setattr(core, "SCRYPT_N", 2**10)
    qt = QGuiApplication.instance() or QGuiApplication([])
    backend = app.Backend()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(os.path.join(app.HERE, "Main.qml")))
    assert engine.rootObjects(), "Main.qml failed to load"

    def pump(ms):
        loop = QEventLoop()
        QTimer.singleShot(ms, loop.quit)
        loop.exec()

    assert not backend.hasVault
    backend.setupVault("correct-horse-1")
    pump(800)
    assert backend.unlocked and backend.hasVault
    open(os.path.join(backend.workdir, "note.txt"), "w").write("hi")
    assert [i["name"] for i in backend.items] == ["note.txt"]
    assert backend.lock() and not backend.unlocked

    events = []
    backend.failed.connect(lambda m, left: events.append(left))
    backend.wiped.connect(lambda: events.append("wiped"))
    for _ in range(4):
        backend.unlock("wrong-password")
        pump(500)
    assert events == [3, 2, 1, "wiped"]
    assert not backend.hasVault
    del engine, qt
