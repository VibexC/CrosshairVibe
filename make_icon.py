from pathlib import Path
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PIL import Image

root = Path(__file__).resolve().parent
svg_path = root / "crosshairvibe.svg"
png_path = root / "crosshairvibe-build.png"
ico_path = root / "crosshairvibe.ico"

renderer = QSvgRenderer(str(svg_path))
if not renderer.isValid():
    raise SystemExit(f"Could not load SVG icon: {svg_path}")
image = QImage(QSize(256, 256), QImage.Format.Format_ARGB32)
image.fill(Qt.GlobalColor.transparent)
painter = QPainter(image)
renderer.render(painter)
painter.end()
if not image.save(str(png_path), "PNG"):
    raise SystemExit("Could not render SVG icon to PNG")
with Image.open(png_path) as source:
    source.save(ico_path, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
png_path.unlink(missing_ok=True)
print(f"Created {ico_path.name} from {svg_path.name}")
