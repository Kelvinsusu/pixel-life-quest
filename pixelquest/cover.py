"""Horizontal (16:9) and vertical (9:16) covers in the same pixel style."""
import numpy as np, cv2
from .gfx import text_sprite, text_width, blit, rect, upscale, COIN, BLOCK, GEM, HEART, BOSS
from .engine import color


def _big(img, s, cx, y, size, sc, col, shadow=(0, 0, 0), outline=None):
    sp = text_sprite(s, size, col, shadow, outline); blit(img, sp, cx - sp.shape[1] * sc / 2, y, sc)

def _txt(img, s, x, y, size, col, center=False):
    sp = text_sprite(s, size, col)
    blit(img, sp, x - sp.shape[1] / 2 if center else x, y)

def _tile(p, h, dark=0.62):
    w = int(p.shape[1] * h / p.shape[0])
    t = cv2.resize(p, (w, h), interpolation=cv2.INTER_NEAREST).astype(np.float32) * dark
    a = np.zeros((h + 4, w + 4, 4), np.uint8); a[..., 3] = 255; a[..., :3] = 20; a[2:-2, 2:-2, :3] = t.astype(np.uint8)
    return a

def _sky(img, top, bot):
    H = img.shape[0]
    for y in range(H): img[y] = (np.array(top) * (1 - y / H) + np.array(bot) * (y / H)).astype(np.uint8)

def _stars(img, n, seed):
    r = np.random.default_rng(seed); H, W = img.shape[:2]
    for _ in range(n): rect(img, r.integers(0, W), r.integers(0, int(H * 0.45)), 1, 1, (220, 220, 255), r.uniform(0.3, 1))

def _ground(img, gy, gc=(196, 140, 90), gd=(130, 86, 50)):
    H, W = img.shape[:2]
    for gx in range(0, W, 12):
        rect(img, gx, gy, 12, H - gy, gc); rect(img, gx, gy, 12, 1, tuple(min(255, c + 50) for c in gc)); rect(img, gx + 11, gy, 1, H - gy, gd)
        for yy in range(gy + 10, H, 10): rect(img, gx, yy, 12, 1, gd)

def _arc(img, x0, y0, n, dx, amp):
    for i in range(n): blit(img, COIN[i % 4], x0 + i * dx, y0 - amp * np.sin(i / max(1, n - 1) * 3.14), 2)

def _fit(s, size, maxw):
    while size > 12 and text_width(s, size) > maxw: size -= 4
    return size


def make_covers(tl, bank, photos, out_h, out_v):
    m = tl.meta; c = m.get('cover', {})
    small = c.get('small', m.get('title_small', '')); title = c.get('title', m.get('title', 'LIFE QUEST'))
    hook = c.get('hook', m.get('subtitle', '')); tag = c.get('tag', ''); credit = m.get('credit', '')
    shirt = color(c.get('shirt', m.get('title_shirt', 'yellow')))
    pics = [bank.get(p) for p in photos] or [np.zeros((118, 160, 3), np.uint8) + 40]
    hero = tl.hero.sprite('jump', shirt)

    # ---- 16:9 (320x180 -> 1920x1080)
    h = np.zeros((180, 320, 3), np.uint8); _sky(h, (14, 16, 44), (120, 60, 90)); _stars(h, 70, 1)
    x, i = -6, 0
    while x < 330:
        t = _tile(pics[i % len(pics)], 64); blit(h, t, x, 150 - 66); x += t.shape[1] - 2; i += 1
    _ground(h, 150)
    rect(h, 0, 0, 320, 15, (0, 0, 0), 0.6)
    _txt(h, f"{m.get('hero_name', 'HERO')[:8]} 042940", 4, 1, 12, (255, 255, 255)); blit(h, COIN[0], 96, 3); _txt(h, '×168', 104, 1, 12, (255, 230, 120))
    blit(h, HEART, 288, 4); _txt(h, f"×{m.get('lives', 3)}", 296, 1, 12, (255, 255, 255))
    if small: _big(h, small, 160, 20, 16, 1, (255, 210, 90))
    sz = _fit(title, 24, 150); _big(h, title, 160, 40, sz, 2, (255, 255, 255), shadow=(200, 50, 60), outline=(20, 10, 30))
    if hook:
        w = text_width(hook, 12) + 16; rect(h, 160 - w / 2, 94, w, 17, (0, 0, 0), 0.75); _txt(h, hook, 160, 96, 12, (140, 240, 255), center=True)
    blit(h, hero, 10, 86, 4); _arc(h, 96, 130, 6, 16, 10)
    blit(h, BOSS, 262, 126, 2); _txt(h, 'BOSS', 278, 113, 12, (255, 120, 120), center=True); blit(h, GEM, 228, 128, 2)
    blit(h, BLOCK, 4, 30, 2); blit(h, BLOCK, 290, 34, 2)
    if tag: _txt(h, tag, 8, 160, 12, (255, 230, 150))
    if credit: _txt(h, credit, 312 - text_width(credit, 12) - 4, 160, 12, (140, 240, 255))
    cv2.imwrite(out_h, upscale(h)[..., ::-1])

    # ---- 9:16 (180x320 -> 1080x1920)
    v = np.zeros((320, 180, 3), np.uint8); _sky(v, (14, 16, 44), (130, 64, 96)); _stars(v, 60, 2)
    y, i = 224, 0
    for r in range(3):
        x = -4
        while x < 184:
            t = _tile(pics[i % len(pics)], 44, 0.55); blit(v, t, x, y); x += t.shape[1] - 2; i += 1
        y += 46
    _ground(v, 290)
    rect(v, 0, 0, 180, 15, (0, 0, 0), 0.6)
    if credit: _txt(v, credit, 4, 1, 12, (140, 240, 255))
    blit(v, HEART, 150, 4); _txt(v, f"×{m.get('lives', 3)}", 158, 1, 12, (255, 255, 255))
    if small: _big(v, small, 90, 26, 16, 1, (255, 210, 90))
    lines = c.get('title_lines') or [title]
    yy = 44
    for ln in lines[:2]:
        sz = _fit(ln, 32 if len(lines) == 1 else 24, 84); _big(v, ln, 90, yy, sz, 2, (255, 255, 255), shadow=(200, 50, 60), outline=(20, 10, 30)); yy += sz * 2 + 8
    if tag: _txt(v, tag, 90, min(168, yy + 2), 12, (255, 230, 150), center=True)
    hl = c.get('hook_lines') or ([hook] if hook else [])
    if hl:
        rect(v, 6, 184, 168, 6 + 14 * len(hl[:2]), (0, 0, 0), 0.75)
        for k, ln in enumerate(hl[:2]): _txt(v, ln, 90, 188 + k * 14, 12, (140, 240, 255), center=True)
    blit(v, hero, 66, 226, 4); _arc(v, 8, 262, 4, 13, 12); blit(v, GEM, 130, 252, 2); blit(v, BLOCK, 140, 226, 2)
    cv2.imwrite(out_v, upscale(v)[..., ::-1])
