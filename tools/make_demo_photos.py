"""Procedurally paint the fictional demo 'photos' (no real people or places)."""
import os, sys, numpy as np, cv2
out = sys.argv[1] if len(sys.argv) > 1 else 'examples/demo/photos'
os.makedirs(out, exist_ok=True)
W, H = 640, 480
R = np.random.default_rng(7)

def grad(top, bot):
    y = np.linspace(0, 1, H)[:, None, None]
    return (np.array(top) * (1 - y) + np.array(bot) * y).repeat(W, 1).astype(np.uint8)

def skyline(im, base, col, n=14, win=(255, 220, 120), hmax=260):
    x = 0
    while x < W:
        w = int(R.integers(30, 70)); h = int(R.integers(80, hmax))
        cv2.rectangle(im, (x, base - h), (x + w, base), col, -1)
        for yy in range(base - h + 10, base - 10, 16):
            for xx in range(x + 6, x + w - 8, 12):
                if R.random() < 0.55: cv2.rectangle(im, (xx, yy), (xx + 5, yy + 7), win, -1)
        x += w + int(R.integers(2, 10))

def person(im, x, y, shirt, s=1.0):
    cv2.circle(im, (x, int(y - 70 * s)), int(14 * s), (150, 190, 235), -1)
    cv2.rectangle(im, (int(x - 16 * s), int(y - 56 * s)), (int(x + 16 * s), int(y - 10 * s)), shirt, -1)
    cv2.rectangle(im, (int(x - 13 * s), int(y - 10 * s)), (int(x + 13 * s), y), (70, 50, 40), -1)

def save(name, im): cv2.imwrite(os.path.join(out, name), im); print(name)

# BGR colours
im = grad((230, 170, 110), (250, 220, 190)); cv2.rectangle(im, (0, 330), (W, H), (90, 150, 90), -1)
cv2.rectangle(im, (180, 150), (460, 330), (120, 130, 190), -1); cv2.fillPoly(im, [np.array([(160, 150), (320, 70), (480, 150)])], (60, 60, 130))
for x in range(210, 440, 60): cv2.rectangle(im, (x, 190), (x + 34, 240), (240, 230, 200), -1)
cv2.rectangle(im, (295, 260), (345, 330), (50, 70, 110), -1)
for x in (80, 120, 520, 570): person(im, x, 400, (int(R.integers(80, 240)), int(R.integers(80, 240)), int(R.integers(80, 240))), 0.9)
save('campus.jpg', im)

im = grad((120, 70, 40), (200, 140, 90)); skyline(im, 400, (80, 50, 40)); cv2.rectangle(im, (0, 400), (W, H), (60, 60, 60), -1)
save('city_day.jpg', im)

im = grad((200, 200, 205), (170, 170, 175))
for x in range(20, W, 150):
    cv2.rectangle(im, (x, 260), (x + 120, 300), (60, 90, 120), -1); cv2.rectangle(im, (x + 30, 200), (x + 90, 255), (30, 30, 30), -1)
    cv2.rectangle(im, (x + 34, 204), (x + 86, 250), (200, 140, 60), -1); person(im, x + 60, 360, (160, 110, 60), 0.9)
cv2.rectangle(im, (0, 0), (W, 60), (230, 230, 230), -1)
for x in range(0, W, 80): cv2.rectangle(im, (x + 10, 15), (x + 60, 30), (255, 255, 255), -1)
save('office.jpg', im)

im = grad((60, 90, 140), (90, 130, 180)); cv2.rectangle(im, (0, 340), (W, H), (40, 60, 90), -1)
cv2.rectangle(im, (60, 160), (300, 340), (90, 90, 100), -1); cv2.rectangle(im, (80, 180), (280, 340), (30, 30, 40), -1)
cv2.rectangle(im, (360, 250), (580, 300), (60, 100, 150), -1)
cv2.rectangle(im, (400, 200), (460, 250), (40, 40, 40), -1); cv2.rectangle(im, (404, 204), (456, 246), (120, 220, 120), -1)
for k in range(6): cv2.rectangle(im, (100 + k * 28, 280), (120 + k * 28, 340), (60, 120, 200), -1)
person(im, 500, 380, (60, 160, 60))
save('garage.jpg', im)

im = grad((60, 120, 180), (120, 180, 230)); cv2.rectangle(im, (0, 300), (W, H), (60, 90, 130), -1)
cv2.rectangle(im, (200, 170), (440, 300), (40, 60, 90), -1); cv2.ellipse(im, (320, 180), (120, 40), 0, 180, 360, (40, 60, 160), -1)
for k in range(5): cv2.circle(im, (240 + k * 40, 240), 16, (200, 230, 250), -1)
cv2.putText(im, 'CAFE', (270, 160), cv2.FONT_HERSHEY_DUPLEX, 1.4, (255, 255, 255), 3)
person(im, 120, 420, (60, 60, 200)); person(im, 540, 420, (200, 120, 60))
save('cafe.jpg', im)

im = grad((40, 20, 20), (90, 40, 60)); skyline(im, 420, (30, 20, 25), win=(120, 220, 255), hmax=320); cv2.rectangle(im, (0, 420), (W, H), (30, 30, 30), -1)
for k in range(60): cv2.circle(im, (int(R.integers(0, W)), int(R.integers(0, 120))), 1, (255, 255, 255), -1)
save('city_night.jpg', im)

im = grad((90, 30, 60), (30, 10, 20))
cv2.rectangle(im, (0, 300), (W, H), (40, 30, 50), -1); cv2.rectangle(im, (140, 80), (500, 260), (40, 40, 40), -1); cv2.rectangle(im, (150, 90), (490, 250), (200, 120, 60), -1)
cv2.putText(im, 'DEMO DAY', (190, 190), cv2.FONT_HERSHEY_DUPLEX, 1.6, (255, 255, 255), 3)
person(im, 320, 330, (40, 40, 40), 1.2)
for x in range(20, W, 46): cv2.circle(im, (x, 440), 20, (30, 30, 40), -1)
save('stage.jpg', im)

im = grad((235, 200, 150), (200, 230, 250)); cv2.rectangle(im, (0, 260), (W, 340), (200, 150, 60), -1); cv2.rectangle(im, (0, 340), (W, H), (150, 210, 235), -1)
cv2.circle(im, (520, 110), 46, (120, 230, 255), -1)
save('beach.jpg', im)

im = grad((230, 190, 160), (250, 240, 230))
for k, x in enumerate(range(-60, W, 140)):
    cv2.fillPoly(im, [np.array([(x, 400), (x + 110 + k % 2 * 40, 140 + (k % 3) * 40), (x + 260, 400)])], (110 + k * 6, 120, 100))
    cv2.fillPoly(im, [np.array([(x + 80 + k % 2 * 40, 190 + (k % 3) * 40), (x + 110 + k % 2 * 40, 140 + (k % 3) * 40), (x + 140 + k % 2 * 40, 190 + (k % 3) * 40)])], (250, 250, 250))
cv2.rectangle(im, (0, 400), (W, H), (80, 140, 80), -1); person(im, 320, 450, (40, 120, 220))
save('mountain.jpg', im)

im = grad((80, 40, 120), (160, 90, 200)); cv2.rectangle(im, (0, 330), (W, H), (60, 40, 70), -1)
for k in range(30):
    c = tuple(int(v) for v in R.integers(100, 255, 3)); cv2.circle(im, (int(R.integers(0, W)), int(R.integers(0, 200))), int(R.integers(3, 8)), c, -1)
for x in range(60, W, 90): person(im, x, 420, tuple(int(v) for v in R.integers(60, 240, 3)))
cv2.rectangle(im, (220, 60), (420, 120), (60, 200, 255), -1); cv2.putText(im, 'v1.0', (265, 105), cv2.FONT_HERSHEY_DUPLEX, 1.3, (40, 40, 40), 3)
save('launch.jpg', im)
