"""Génère l'image de fond de l'accueil (cocoon/resources/images/home_bg.png) : forêt de nuit enchantée (ciel étoilé, lune, sentier, lanternes, champignons lumineux, lucioles), 1920x1080. Lancer depuis la racine du dépôt avec l'env du projet (PySide6) : python3 tools/gen_home_image.py [sortie.png] (seed fixe -> reproductible)."""

import random
import sys

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QLinearGradient, QPainter, QPixmap, QRadialGradient

W, H = 1920, 1080
OUT = sys.argv[1]

random.seed(20241202)

app = QGuiApplication(sys.argv)
pix = QPixmap(W, H)
pix.fill(QColor("#070b1d"))
p = QPainter(pix)
p.setRenderHint(QPainter.RenderHint.Antialiasing)


def glow(x, y, r, color, alpha=255):
    g = QRadialGradient(QPointF(x, y), r)
    c = QColor(color)
    c.setAlpha(alpha)
    g.setColorAt(0.0, c)
    c.setAlpha(0)
    g.setColorAt(1.0, c)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g)
    p.drawEllipse(QPointF(x, y), r, r)


sky = QLinearGradient(0, 0, 0, H)
sky.setColorAt(0.0, QColor("#060a1c"))
sky.setColorAt(0.45, QColor("#131a3d"))
sky.setColorAt(0.62, QColor("#2b2154"))
sky.setColorAt(0.75, QColor("#173647"))
sky.setColorAt(1.0, QColor("#0a1626"))
p.fillRect(QRectF(0, 0, W, H), sky)

for _ in range(220):
    x = random.uniform(0, W)
    y = random.uniform(0, H * 0.6)
    r = random.uniform(0.6, 1.9)
    a = random.randint(60, 230)
    c = QColor("#ffffff")
    c.setAlpha(a)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(c)
    p.drawEllipse(QPointF(x, y), r, r)

glow(W * 0.78, H * 0.16, 190, "#cfe0ff", 90)
p.setPen(Qt.PenStyle.NoPen)
p.setBrush(QColor("#e8eeff"))
p.drawEllipse(QPointF(W * 0.78, H * 0.16), 52, 52)
p.setBrush(QColor("#c9d6f2"))
p.drawEllipse(QPointF(W * 0.78 - 14, H * 0.16 - 8), 12, 12)
p.drawEllipse(QPointF(W * 0.78 + 12, H * 0.16 + 14), 8, 8)

horizon = H * 0.66
far = QColor("#0a1424")
p.setPen(Qt.PenStyle.NoPen)
p.setBrush(far)
pts = [QPointF(0, horizon)]
x = 0
while x < W:
    pts.append(QPointF(x, horizon - random.uniform(20, 90)))
    x += random.uniform(30, 70)
    pts.append(QPointF(x, horizon))
pts.append(QPointF(W, H))
pts.append(QPointF(0, H))
from PySide6.QtGui import QPolygonF

p.drawPolygon(QPolygonF(pts))

ground = QLinearGradient(0, horizon, 0, H)
ground.setColorAt(0.0, QColor("#0d2233"))
ground.setColorAt(1.0, QColor("#050a12"))
p.fillRect(QRectF(0, horizon, W, H - horizon), ground)

path_pts = [
    QPointF(W * 0.40, H),
    QPointF(W * 0.60, H),
    QPointF(W * 0.515, horizon + 6),
    QPointF(W * 0.485, horizon + 6),
]
p.setBrush(QColor("#22333f"))
p.drawPolygon(QPolygonF(path_pts))
path2 = [QPointF(W * 0.45, H), QPointF(W * 0.55, H), QPointF(W * 0.508, horizon + 6), QPointF(W * 0.492, horizon + 6)]
p.setBrush(QColor("#2e4353"))
p.drawPolygon(QPolygonF(path2))


def tree(x, base_y, h, shade, lean=0.0):
    p.save()
    p.translate(x, base_y)
    p.rotate(lean)
    trunk = QColor(shade)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(trunk)
    w = h * 0.055
    p.drawRect(QRectF(-w / 2, -h * 0.45, w, h * 0.45))
    foliage = QColor(shade)
    p.setBrush(foliage)
    for i in range(5):
        fy = -h * (0.38 + i * 0.14)
        fw = h * (0.30 - i * 0.045)
        fh = h * 0.20
        p.drawEllipse(QPointF(0, fy), fw, fh)
    rim = QColor("#3d5a74")
    rim.setAlpha(160)
    p.setBrush(rim)
    p.drawEllipse(QPointF(h * 0.05, -h * 0.88), h * 0.16, h * 0.10)
    p.restore()


tree(W * 0.06, H * 0.98, H * 0.62, "#0a1a26", lean=4)
tree(W * 0.16, H * 0.99, H * 0.50, "#0c2030", lean=-3)
tree(W * 0.26, H * 0.97, H * 0.36, "#0e2434", lean=2)
tree(W * 0.94, H * 0.98, H * 0.66, "#091722", lean=-5)
tree(W * 0.84, H * 0.99, H * 0.52, "#0b1e2c", lean=3)
tree(W * 0.73, H * 0.96, H * 0.34, "#0d2232", lean=-2)
tree(W * 0.35, horizon + 30, H * 0.16, "#0d2130", lean=1)
tree(W * 0.63, horizon + 26, H * 0.15, "#0c1f2d", lean=-1)

for _ in range(26):
    x = random.uniform(W * 0.36, W * 0.64)
    y = random.uniform(horizon + 20, H * 0.99)
    glow(x, y, random.uniform(8, 16), "#ffb45e" if random.random() < 0.7 else "#6fe3c1", 200)
    p.setBrush(QColor("#ffd9a0") if random.random() < 0.7 else QColor("#b8f4e4"))
    p.drawEllipse(QPointF(x, y), 2.2, 2.2)

for _ in range(10):
    x = random.uniform(W * 0.38, W * 0.62)
    y = random.uniform(H * 0.72, H * 0.98)
    p.setBrush(QColor("#d8cbb0"))
    p.drawRect(QRectF(x - 2, y, 4, 10))
    glow(x, y - 2, 14, "#ff9d4d", 220)
    p.setBrush(QColor("#ff9d4d"))
    p.drawEllipse(QPointF(x, y - 2), 6, 3.5)

lx = W * 0.155
for i, ly in enumerate((H * 0.30, H * 0.42, H * 0.54)):
    p.setPen(QColor("#0a1420"))
    p.setBrush(QColor("#0a1420"))
    p.drawLine(QPointF(lx - 40 + i * 8, H * 0.16), QPointF(lx + i * 6, ly))
    glow(lx + i * 6, ly, 26, "#ffc46b", 230)
    p.setBrush(QColor("#ffe2ae"))
    p.drawEllipse(QPointF(lx + i * 6, ly), 5, 6.5)

for _ in range(46):
    x = random.uniform(0, W)
    y = random.uniform(H * 0.35, H * 0.95)
    warm = random.random() < 0.75
    glow(x, y, random.uniform(5, 10), "#ffd27a" if warm else "#8fe8d2", 190)
    p.setBrush(QColor("#fff3d0") if warm else QColor("#d2fff2"))
    p.drawEllipse(QPointF(x, y), 1.6, 1.6)

vig = QRadialGradient(QPointF(W / 2, H * 0.55), W * 0.75)
vig.setColorAt(0.0, QColor(0, 0, 0, 0))
vig.setColorAt(0.62, QColor(2, 4, 14, 60))
vig.setColorAt(1.0, QColor(2, 4, 14, 190))
p.setPen(Qt.PenStyle.NoPen)
p.setBrush(vig)
p.drawRect(QRectF(0, 0, W, H))

center = QRadialGradient(QPointF(W / 2, H * 0.5), W * 0.30)
center.setColorAt(0.0, QColor(4, 7, 20, 70))
center.setColorAt(1.0, QColor(4, 7, 20, 0))
p.setBrush(center)
p.drawRect(QRectF(0, 0, W, H))

p.end()
pix.save(OUT, "PNG")
print("saved", OUT, pix.width(), "x", pix.height())
