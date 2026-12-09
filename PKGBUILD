# Maintainer: YOUR NAME <you@example.com>
pkgname=ghostvault
pkgver=1.0.0
pkgrel=1
pkgdesc="Password-protected file vault with self-destruct (Qt6/QML)"
arch=('any')
url="https://github.com/YOUR_USERNAME/ghostvault"
license=('MIT')
depends=('python' 'pyside6' 'qt6-declarative' 'qt6-svg' 'qt6-wayland' 'python-cryptography')
makedepends=('python-build' 'python-installer' 'python-setuptools' 'python-wheel')
source=("$pkgname-$pkgver.tar.gz::$url/archive/refs/tags/v$pkgver.tar.gz")
sha256sums=('SKIP')  # replace with `makepkg -g` output after tagging a release

build() {
  cd "$pkgname-$pkgver"
  python -m build --wheel --no-isolation
}

check() {
  cd "$pkgname-$pkgver"
  PYTHONPATH=src python -m pytest -q tests/test_core.py
}

package() {
  cd "$pkgname-$pkgver"
  python -m installer --destdir="$pkgdir" dist/*.whl
  install -Dm644 data/local.ghostvault.desktop "$pkgdir/usr/share/applications/local.ghostvault.desktop"
  install -Dm644 src/ghostvault/ghostvault.svg "$pkgdir/usr/share/icons/hicolor/scalable/apps/ghostvault.svg"
  install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
}
