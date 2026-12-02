"""Génère l'image de fond de l'accueil (cocoon/resources/images/home_landscape.jpg) : intérieur d'une forêt fantastique avec rivière et petite cascade. Lancer depuis la racine du dépôt : python3 tools/gen_home_image.py (PIL, seed fixe -> reproductible)."""

import math
import random

from PIL import Image, ImageDraw, ImageFilter

W, H = 1280, 960
random.seed(42)

img = Image.new("RGB", (W, H))
d = ImageDraw.Draw(img)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# --- ciel en dégradé (matin doré -> vert pâle) ---
for y in range(H):
    t = y / H
    if t < 0.55:
        c = lerp((255, 244, 200), (190, 230, 205), t / 0.55)
    else:
        c = lerp((190, 230, 205), (140, 190, 150), (t - 0.55) / 0.45)
    d.line([(0, y), (W, y)], fill=c)

# --- halo de soleil ---
sun = Image.new("RGB", (W, H), (0, 0, 0))
sd = ImageDraw.Draw(sun)
sd.ellipse([W * 0.30, H * 0.05, W * 0.62, H * 0.37], fill=(255, 250, 220))
sun = sun.filter(ImageFilter.GaussianBlur(90))
img = Image.blend(img, Image.blend(img, sun, 0.9), 0.55)
d = ImageDraw.Draw(img)

# --- couches de forêt lointaine (silhouettes d'arbres en dents de scie) ---
def tree_layer(base_y, height, color, density, trunk=0.0):
    x = -20
    while x < W + 40:
        th = random.uniform(height * 0.55, height)
        tw = random.uniform(24, 60)
        d.polygon([(x, base_y), (x + tw / 2, base_y - th), (x + tw, base_y)], fill=color)
        if trunk:
            d.rectangle([x + tw / 2 - 3, base_y - th * 0.25, x + tw / 2 + 3, base_y], fill=color)
        x += tw * random.uniform(0.4, 0.9) * density

tree_layer(H * 0.52, H * 0.30, (150, 185, 150), 0.8)
tree_layer(H * 0.60, H * 0.38, (105, 150, 110), 1.0)
tree_layer(H * 0.68, H * 0.45, (70, 115, 80), 1.2)

# --- sol ---
for y in range(int(H * 0.62), H):
    t = (y - H * 0.62) / (H * 0.38)
    c = lerp((120, 165, 105), (70, 110, 70), t)
    d.line([(0, y), (W, y)], fill=c)
# taches de végétation
for _ in range(900):
    x, y = random.uniform(0, W), random.uniform(H * 0.62, H)
    r = random.uniform(1, 4)
    c = (random.randint(60, 110), random.randint(110, 160), random.randint(50, 90))
    d.ellipse([x - r, y - r, x + r, y + r], fill=c)

# --- rivière qui serpente du fond vers le premier plan ---
def river_x(y):
    """Centre de la rivière en x selon y (serpentin)."""
    t = (y - H * 0.60) / (H * 0.40)
    return W * 0.52 + math.sin(t * 5.0) * W * 0.10 * t + math.sin(t * 11.0) * W * 0.03

river_pts = []
for y in range(int(H * 0.60), H + 20, 6):
    t = max(0.0, (y - H * 0.60) / (H * 0.40))
    half = 6 + t * t * 190
    river_pts.append((river_x(y), y, half))
# berges (sable/pierres)
for cx, y, half in river_pts:
    d.ellipse([cx - half - 14, y - 8, cx + half + 14, y + 8], fill=(168, 148, 110))
# eau
for cx, y, half in river_pts:
    t = max(0.0, (y - H * 0.60) / (H * 0.40))
    c = lerp((110, 170, 190), (60, 120, 160), t)
    d.ellipse([cx - half, y - 8, cx + half, y + 8], fill=c)
# reflets / remous
for _ in range(260):
    cx, y, half = random.choice(river_pts)
    if half < 4:
        continue
    x = cx + random.uniform(-half * 0.8, half * 0.8)
    d.line([(x, y - 2), (x + random.uniform(4, 18), y)], fill=(220, 240, 245))

# --- petite cascade (chute d'eau) un peu en amont ---
cy = int(H * 0.66)
cx = river_x(cy)
cw = 60
d.rectangle([cx - cw / 2 - 10, cy - 46, cx + cw / 2 + 10, cy + 6], fill=(120, 110, 95))  # rocher
d.rectangle([cx - cw / 2, cy - 46, cx + cw / 2, cy - 38], fill=(150, 140, 120))  # rebord
for i in range(7):  # filets d'eau blancs
    x = cx - cw / 2 + 4 + i * (cw - 8) / 6
    d.line([(x, cy - 38), (x + random.uniform(-3, 3), cy + 4)], fill=(245, 250, 252), width=3)
d.ellipse([cx - cw / 2 - 6, cy - 2, cx + cw / 2 + 6, cy + 14], fill=(240, 248, 250))  # écume
# brume
d.ellipse([cx - cw, cy - 30, cx + cw, cy + 24], outline=(255, 255, 255), width=2)

# --- grands arbres au premier plan (gauche et droite) ---
def big_tree(x_base, height, color):
    tw = height * 0.07
    top = H - height
    d.polygon([(x_base - tw, H), (x_base - tw * 0.3, top), (x_base + tw * 0.3, top), (x_base + tw, H)], fill=color)
    # branches
    for i in range(5):
        by = top + height * (0.15 + 0.15 * i)
        direction = 1 if i % 2 == 0 else -1
        bx = x_base + direction * random.uniform(40, 130)
        d.line([(x_base, by), (bx, by - random.uniform(30, 70))], fill=color, width=max(4, int(tw * 0.35)))
    # feuillage (amas sombres en haut)
    for _ in range(26):
        fx = x_base + random.uniform(-160, 160)
        fy = top + random.uniform(-30, 120)
        r = random.uniform(25, 70)
        c = (random.randint(25, 55), random.randint(70, 110), random.randint(30, 55))
        d.ellipse([fx - r, fy - r * 0.7, fx + r, fy + r * 0.7], fill=c)

big_tree(W * 0.06, H * 0.95, (45, 35, 28))
big_tree(W * 0.94, H * 0.88, (50, 40, 30))
big_tree(W * 0.80, H * 0.60, (60, 48, 36))

# canopée en haut
for _ in range(40):
    fx = random.uniform(-50, W + 50)
    fy = random.uniform(-60, H * 0.10)
    r = random.uniform(40, 110)
    c = (random.randint(30, 60), random.randint(85, 125), random.randint(35, 60))
    d.ellipse([fx - r, fy - r * 0.6, fx + r, fy + r * 0.6], fill=c)

# --- lucioles / paillettes de lumière ---
for _ in range(60):
    x, y = random.uniform(0, W), random.uniform(H * 0.3, H * 0.9)
    r = random.uniform(1.5, 3.5)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 200))

img = img.filter(ImageFilter.GaussianBlur(0.6))
img.save("cocoon/resources/images/home_landscape.jpg", quality=92)
print("image générée:", img.size)
