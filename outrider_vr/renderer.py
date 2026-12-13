from PyQt6.QtGui import QImage, QPainter
from .adapter import draw, canvas


def render(data, name, style, width):
    height = width * 9 // 16
    image = QImage(*canvas(data, name, style, width), QImage.Format.Format_RGBA8888)
    image.fill(0)
    painter = QPainter(image)
    try:
        bounds = draw(painter, data, name, style, width, height)
    finally:
        painter.end()
    if name != "hud":
        x, y, w, h = bounds[0][1]
        image = image.copy(max(0, int(x)), max(0, int(y)), min(image.width(), int(w + 1)),
                           min(image.height(), int(h + 1)))
    return image


def rgba(image, brightness):
    image = image.convertToFormat(QImage.Format.Format_RGBA8888)
    raw = image.constBits().asstring(image.sizeInBytes())
    if brightness != 1:
        table = bytes(min(255, round(i * brightness)) for i in range(256))
        pixels = bytearray(raw.translate(table))
        pixels[3::4] = raw[3::4]
        raw = bytes(pixels)
    return raw, image.width(), image.height()
