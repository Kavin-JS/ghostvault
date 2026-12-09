# Contributing

Issues and PRs are welcome.

```bash
pip install cryptography pytest ruff PySide6-Essentials
make lint && make test
```

- Keep GUI-free logic in `core.py` and cover it with tests (`tests/test_core.py`).
- Changing the file format or scrypt parameters breaks existing vaults: bump the major version and document it in `CHANGELOG.md`.
- Security-relevant changes should come with a test that fails before the fix.
