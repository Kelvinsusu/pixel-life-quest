"""Low-level pixel graphics: canvas helpers, pixel font text, sprites."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VW, VH = 320, 180          # virtual resolution (upscaled x6 -> 1920x1080)
GY = 150                   # ground line

_FONT_PATH = None
_FONT_INDEX = 0
_FONTS = {}
_TEXT_CACHE = {}

DEFAULT_FONTS = [
    ("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", 2),      # WenQuanYi Zen Hei Sharp (bitmap strikes)
    ("/usr/share/fonts/wqy-zenhei/wqy-zenhei.ttc", 2),
    ("/Library/Fonts/fusion-pixel-12px-proportional-zh_hans.ttf", 0),
]

def set_font(path=None, index=0):
    """Choose a CJK-capable font. A bitmap/pixel font looks best (WenQuanYi Zen Hei Sharp, Fusion Pixel)."""
    global _FONT_PATH, _FONT_INDEX
    if path:
        _FONT_PATH, _FONT_INDEX = path, index
    else:
        import os, glob
        here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
        extra = sorted(glob.glob(os.path.join(here, '*.tt[fc]')) + glob.glob(os.path.join(here, '*.otf'))
                       + glob.glob(os.path.expanduser('~/Library/Fonts/fusion-pixel*')) + glob.glob('/Library/Fonts/fusion-pixel*'))
        for p, i in [(e, 0) for e in extra] + DEFAULT_FONTS:
            if os.path.exists(p):
                _FONT_PATH, _FONT_INDEX = p, i
                break
    if _FONT_PATH is None:
        raise SystemExit("No CJK pixel font found. Install WenQuanYi Zen Hei (apt install fonts-wqy-zenhei) "
                         "or download Fusion Pixel Font and pass --font /path/to/font.ttf")
    _FONTS.clear(); _TEXT_CACHE.clear()

def _font(size):
    if _FONT_PATH is None: set_font()
    if size not in _FONTS:
        _FONTS[size] = ImageFont.truetype(_FONT_PATH, size, index=_FONT_INDEX)
    return _FONTS[size]

def text_mask(s, size):
    key = (s, size)
    if key not in _TEXT_CACHE:
        f = _font(size); w = int(f.getlength(s)) + 2; h = size + 4
        im = Image.new('L', (max(1, w), h), 0); d = ImageDraw.Draw(im); d.fontmode = '1'
        d.text((0, 0), s, font=f, fill=255)
        _TEXT_CACHE[key] = np.array(im) > 0
    return _TEXT_CACHE[key]

def text_width(s, size): return text_mask(s, size).shape[1]

def put_text(img, s, x, y, size=12, color=(255, 255, 255), center=False, shadow=(0, 0, 0), alpha=1.0):
    m = text_mask(s, size); H, W = img.shape[:2]
    if center: x = x - m.shape[1] / 2
    x, y = int(x), int(y)
    passes = ([(1, 1, shadow)] if shadow is not None else []) + [(0, 0, color)]
    ys0, xs0 = np.nonzero(m)
    for dx, dy, col in passes:
        ys = ys0 + y + dy; xs = xs0 + x + dx
        ok = (ys >= 0) & (ys < H) & (xs >= 0) & (xs < W)
        if alpha >= 1: img[ys[ok], xs[ok]] = col
        else: img[ys[ok], xs[ok]] = (img[ys[ok], xs[ok]] * (1 - alpha) + np.array(col) * alpha).astype(np.uint8)
    return m.shape[1]

def text_sprite(s, size, color, shadow=(0, 0, 0), outline=None):
    m = text_mask(s, size); h, w = m.shape
    a = np.zeros((h + 3, w + 3, 4), np.uint8)
    if outline is not None:
        for dx in (0, 1, 2):
            for dy in (0, 1, 2): a[dy:dy + h, dx:dx + w][m] = (*outline, 255)
    if shadow is not None: a[2:2 + h, 2:2 + w][m] = (*shadow, 255)
    a[1:1 + h, 1:1 + w][m] = (*color, 255)
    return a

def blit(img, s, x, y, scale=1, alpha=1.0):
    if scale != 1: s = np.repeat(np.repeat(s, scale, 0), scale, 1)
    H, W = img.shape[:2]; h, w = s.shape[:2]; x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return
    sub = s[y0 - y:y1 - y, x0 - x:x1 - x]; m = (sub[..., 3:] > 0) * alpha
    img[y0:y1, x0:x1] = (img[y0:y1, x0:x1] * (1 - m) + sub[..., :3] * m).astype(np.uint8)

def rect(img, x, y, w, h, col, alpha=1.0):
    H, W = img.shape[:2]
    x0, y0, x1, y1 = max(0, int(x)), max(0, int(y)), min(W, int(x + w)), min(H, int(y + h))
    if x1 <= x0 or y1 <= y0: return
    img[y0:y1, x0:x1] = (img[y0:y1, x0:x1] * (1 - alpha) + np.array(col) * alpha).astype(np.uint8)

def frame_box(img, x, y, w, h, fill=(8, 8, 20), border=(255, 255, 255), alpha=0.88):
    rect(img, x, y, w, h, fill, alpha)
    rect(img, x, y, w, 1, border); rect(img, x, y + h - 1, w, 1, border); rect(img, x, y, 1, h, border); rect(img, x + w - 1, y, 1, h, border)

def hsh(n):
    s = np.sin(n * 127.1 + 311.7) * 43758.5453
    return s - np.floor(s)

def ease(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)

# ---------------------------------------------------------------- sprites
def spr(rows, pal):
    h = len(rows); w = len(rows[0]); a = np.zeros((h, w, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != '.': a[y, x, :3] = pal[c]; a[y, x, 3] = 255
    return a

HEAD = ["...HHHHH....", "..HHHHHHH...", "..HHHHHHHH..", "..HHSSSSSH..", "..SGGSGGSS..", "..SGWSGWSS..", "..SSSSSSSS..", "...SSMMSS...", "....SSSS...."]
HEAD_MASK = HEAD[:6] + ["..SXXXXXXS..", "...XXXXXX...", "....SSSS...."]
HEAD_NOGLASSES = ["...HHHHH....", "..HHHHHHH...", "..HHHHHHHH..", "..HHSSSSSH..", "..SSSSSSSS..", "..SESSSESS..", "..SSSSSSSS..", "...SSMMSS...", "....SSSS...."]
BODY = ["..TTTTTTTT..", ".STTTTTTTTS.", ".STTTTTTTTS.", "..TTTTTTTT.."]
JBODY = ["S.TTTTTTTT.S", ".STTTTTTTTS.", "..TTTTTTTT..", "..TTTTTTTT.."]
LEGS = {"idle": ["..PPP..PPP..", "..PPP..PPP..", ".BBB....BBB."],
        "r1": ["..PPPPPP....", ".PP....PP...", "BB......BB.."],
        "r2": ["...PPPP.....", "...PPPP.....", "...BBBB....."],
        "jump": ["..PPP..PPP..", ".PP.....PP..", "BB.......BB."]}

class Hero:
    """The player character. Customise hair/skin/glasses/pants in story.yaml -> hero."""
    def __init__(self, hair=(28, 22, 26), skin=(238, 196, 156), pants=(44, 46, 70), shoes=(96, 58, 34), glasses=True):
        self.hair, self.skin, self.pants, self.shoes, self.glasses = tuple(hair), tuple(skin), tuple(pants), tuple(shoes), glasses
        self._cache = {}
    def sprite(self, frame, shirt, mask=False, flash=None):
        key = (frame, tuple(shirt), mask, flash)
        if key not in self._cache:
            pal = {'H': self.hair, 'S': self.skin, 'G': (20, 20, 24), 'W': (200, 225, 245), 'M': (190, 90, 80), 'E': (20, 20, 24),
                   'T': tuple(flash or shirt), 'P': self.pants, 'B': self.shoes, 'X': (240, 244, 248)}
            head = HEAD_MASK if mask else (HEAD if self.glasses else HEAD_NOGLASSES)
            body = JBODY if frame == 'jump' else BODY
            self._cache[key] = spr(head + body + LEGS[frame], pal)
        return self._cache[key]

def blob(col, flat=False, spiky=False):
    if flat: rows = ["............", ".OOOOOOOOOO.", "OOOOOOOOOOOO", "OEEOOOOOOEEO"]
    else:
        rows = ["...OOOOOO...", "..OOOOOOOO..", ".OOWEOOWEOO.", ".OOWEOOWEOO.", "OOOOOOOOOOOO", "OOOMMMMMMOOO", "OOOOOOOOOOOO", ".FF......FF."]
        if spiky: rows = ["O..O.OO.O..O", ".OOOOOOOOOO."] + rows[2:]
    return spr(rows, {'O': tuple(col), 'E': (10, 10, 10), 'W': (250, 250, 250), 'M': (60, 20, 20), 'F': (40, 30, 30)})

_CP = {'Y': (255, 210, 60), 'D': (200, 140, 20), 'L': (255, 250, 190)}
COIN = [spr(r, _CP) for r in (
    ["..YYYY..", ".YLYYDY.", ".YLYYDY.", ".YLYYDY.", ".YLYYDY.", ".YLYYDY.", ".YLYYDY.", "..YYYY.."],
    ["..YY..", ".YLDY.", ".YLDY.", ".YLDY.", ".YLDY.", ".YLDY.", ".YLDY.", "..YY.."],
    ["..YY..", "..YD..", "..YD..", "..YD..", "..YD..", "..YD..", "..YD..", "..YY.."],
    ["..YY..", ".YLDY.", ".YLDY.", ".YLDY.", ".YLDY.", ".YLDY.", ".YLDY.", "..YY.."])]
BLOCK = spr(["LLLLLLLLLLLL", "LYYYYYYYYYYD", "LYYYYDDYYYYD", "LYYYYDDYYYYD", "LYYDDDDDDYYD", "LYYDDDDDDYYD", "LYYYYDDYYYYD", "LYYYYDDYYYYD", "LYYYYYYYYYYD", "LYYYYYYYYYYD", "LYYYYYYYYYYD", "DDDDDDDDDDDD"],
            {'L': (255, 236, 150), 'Y': (236, 170, 40), 'D': (150, 90, 20)})
USED = spr(["DDDDDDDDDDDD"] + ["DMMMMMMMMMMD"] * 10 + ["DDDDDDDDDDDD"], {'D': (90, 60, 40), 'M': (150, 110, 80)})
SUIT = spr(["...KKKK.....", "...K..K.....", "RRRRRRRRRRRR", "RLLRRRRRRRRR", "RLRRRRRRRRRR", "RRRRRRRRRRRR", "RRRRRRRRRRRR", "RRRRRRRRRRRR", "RRRRRRRRRRRR", "RRRRRRRRRRRR", ".W........W."],
           {'K': (60, 60, 60), 'R': (240, 120, 150), 'L': (255, 200, 215), 'W': (40, 40, 40)})
BOX = spr(["BBBBBBBBBBBB", "BLLLLLLLLLLD", "BL..TTTT..LD", "BL..T..T..LD", "BLLLLLLLLLLD", "BLLLLLLLLLLD", "BLLLLLLLLLLD", "BLLLLLLLLLLD", "BLLLLLLLLLLD", "DDDDDDDDDDDD"],
          {'B': (200, 150, 90), 'L': (220, 175, 110), 'D': (140, 100, 60), 'T': (120, 80, 40)})
GEM = spr(["...CCCCCC...", "..CLLCCCCC..", ".CLLCCCCCCC.", "CCCCCCCCCCCC", ".CCCCCCCCDC.", "..CCCCCCDC..", "...CCCCDC...", "....CCDC....", ".....CC....."], {'C': (90, 220, 255), 'L': (230, 255, 255), 'D': (40, 120, 200)})
MASKI = spr(["............", ".WWWWWWWWWW.", "WWBBWWWWBBWW", "W.WWWWWWWW.W", ".WWWWWWWWWW.", "..WWWWWWWW.."], {'W': (240, 245, 250), 'B': (160, 200, 230)})
STAR = spr([".....Y.....", "....YYY....", "YYYYYYYYYYY", ".YYYYYYYYY.", "..YYYYYYY..", "..YYY.YYY..", ".YY.....YY."], {'Y': (120, 240, 255)})
TROPHY = spr(["YYYYYYYYYY", "YLYYYYYYYD", ".YLYYYYYD.", "..YYYYYD..", "...YYYD...", "....YD....", "....YD....", "..YYYYYY..", "..DDDDDD.."], {'Y': (255, 210, 60), 'L': (255, 250, 200), 'D': (190, 130, 20)})
HEART = spr([".RR.RR.", "RRRRRRR", "RRRRRRR", ".RRRRR.", "..RRR..", "...R..."], {'R': (230, 60, 70)})
BOSS = spr(["....OOOOOOOO....", "..OOOOOOOOOOOO..", ".OOOOOOOOOOOOOO.", "OOOWWEOOOOWWEOOO", "OOOWWEOOOOWWEOOO", "OOOOOOOOOOOOOOOO", "OOOMMMMMMMMMMOOO", "OOOMTMTMTMTMMOOO",
            "OOOOOOOOOOOOOOOO", ".OOOOOOOOOOOOOO.", "..FF........FF.."], {'O': (70, 80, 110), 'E': (255, 60, 60), 'W': (250, 250, 250), 'M': (30, 10, 20), 'T': (240, 240, 240), 'F': (40, 40, 60)})
ICONS = {'star': STAR, 'mask': MASKI, 'gem': GEM, 'trophy': TROPHY, 'block': BLOCK, 'heart': HEART, 'box': BOX}

def upscale(img, sc=6, scanlines=True):
    big = np.repeat(np.repeat(img, sc, 0), sc, 1)
    if scanlines: big[sc - 1::sc] = (big[sc - 1::sc] * 0.86).astype(np.uint8)
    return big
