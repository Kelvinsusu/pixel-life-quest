"""Level + segment rendering. Everything is deterministic: frame(t) has no hidden state."""
import numpy as np
from .gfx import (VW, VH, GY, put_text, text_width, text_sprite, blit, rect, frame_box, hsh, ease, blob,
                  COIN, BLOCK, USED, SUIT, BOX, GEM, HEART, BOSS, ICONS)

# ---------------------------------------------------------------- presets
GROUNDS = {   # (tile, tile-dark, backdrop-gap), sky
    'sand':   (((196, 140, 90), (130, 86, 50), (40, 30, 26)), (70, 110, 170)),
    'office': (((110, 120, 140), (70, 76, 92), (24, 26, 34)), (60, 70, 96)),
    'green':  (((60, 140, 80), (30, 90, 50), (16, 30, 22)), (40, 70, 60)),
    'party':  (((230, 150, 60), (160, 90, 30), (30, 20, 30)), (250, 160, 120)),
    'blue':   (((70, 110, 190), (40, 64, 120), (18, 22, 40)), (40, 60, 110)),
    'grey':   (((90, 90, 96), (56, 56, 60), (14, 14, 16)), (40, 40, 46)),
    'factory': (((70, 70, 80), (40, 40, 46), (20, 18, 20)), (90, 60, 110)),
    'purple': (((120, 80, 160), (80, 50, 110), (20, 14, 30)), (40, 30, 70)),
    'road':   (((90, 90, 100), (60, 60, 66), (26, 30, 40)), (110, 170, 230)),
    'night':  (((90, 90, 100), (60, 60, 66), (26, 30, 40)), (20, 30, 70)),
    'studio': (((60, 50, 60), (40, 34, 40), (20, 18, 22)), (40, 34, 50)),
}
SHIRTS = {'white': (232, 232, 236), 'black': (44, 44, 52), 'green': (50, 150, 80), 'lime': (60, 170, 90), 'yellow': (236, 190, 40),
          'grey': (120, 120, 128), 'purple': (150, 90, 200), 'navy': (40, 64, 130), 'red': (200, 60, 60), 'blue': (60, 110, 200)}
def color(c, table=SHIRTS, default=(44, 44, 52)):
    if c is None: return default
    if isinstance(c, str): return table.get(c, default)
    return tuple(c)


class Timeline:
    """Collects segments, sound effects, score/coin/life changes, toasts and music cues."""
    def __init__(self, meta, hero):
        self.meta, self.hero = meta, hero
        self.seg, self.sfx, self.score, self.toasts, self.music = [], [], [], [], []
        self.dur = 0.0
    def add_sfx(self, t, name): self.sfx.append((round(t, 3), name))
    def add_score(self, t, ds=0, dc=0, dl=0): self.score.append((t, ds, dc, dl))
    def toast(self, t, text, d=2.2): self.toasts.append((t, t + d, text)); self.add_sfx(t, 'achieve')
    def totals(self, t):
        sc = co = 0; li = int(self.meta.get('lives', 3))
        for e in self.score:
            if e[0] <= t: sc += e[1]; co += e[2]; li += e[3]
        return sc, co, li


# ---------------------------------------------------------------- level
class Level:
    def __init__(self, tl, bank, T0, cfg, index=0):
        self.tl, self.bank, self.T0, self.cfg = tl, bank, T0, cfg
        self.mode = cfg.get('mode', 'run')
        self.dur = float(cfg.get('duration', {'fall': 12, 'fly': 11, 'next': 8, 'flag': 8}.get(self.mode, 8)))
        (self.ground, self.sky) = GROUNDS.get(cfg.get('ground', 'sand'), GROUNDS['sand'])
        if 'sky' in cfg: self.sky = tuple(cfg['sky'])
        self.shirt = color(cfg.get('shirt'))
        self.mono = float(cfg.get('mono', 1.0 if self.mode == 'fall' else 0.0))
        speed = float(cfg.get('speed', {'fly': 80, 'fall': 46, 'next': 44}.get(self.mode, 62)))
        self.vkeys = [(0, speed)]
        stop = cfg.get('stop')
        if self.mode == 'fall': self.vkeys = [(0, speed), (3.0, 30)]
        if self.mode == 'next': self.vkeys = [(0, speed), (2.8, speed), (3.2, 0)]
        if stop:
            a, b = float(stop['at']), float(stop['at']) + float(stop.get('for', 2.0))
            self.vkeys = [(0, speed), (a - 0.4, speed), (a, 0), (b, 0), (b + 0.4, speed * 0.8)]
        self.xt = []; x = 30.0
        for i in range(int(self.dur * 120) + 240):
            self.xt.append(x); x += self.v(i / 120) / 120
        self.jumps, self.blocks, self.enemies, self.coins, self.pits, self.items = [], [], [], [], [], []
        self.flash = None; self.mask_t = None; self.jet_t = None; self.sprout = None; self.flag = None; self.door = None
        self._schedule_events(cfg.get('events', []))
        for c in cfg.get('coin_rows', []): self._coin_row(*c)
        if cfg.get('bonus'):
            for k in range(3): self._coin_row(140 + k * 180, 124 if self.mode != 'fly' else 70, 6)
        if self.mode == 'fly': [self._coin_row(160 + k * 340, 70 + (k % 2) * 10, 8) for k in range(3)]
        self._finish_coins()
        self._special()
        L = self.x(self.dur); self.camtravel = max(1, L - 140)
        self.strip = self._build_strip(cfg.get('photos', []))

    # ---- motion
    def v(self, t):
        ks = self.vkeys
        for i in range(1, len(ks)):
            if t < ks[i][0]:
                (t0, v0), (t1, v1) = ks[i - 1], ks[i]; return v0 + (v1 - v0) * ease((t - t0) / max(1e-3, t1 - t0))
        return ks[-1][1]
    def x(self, t): return self.xt[max(0, min(len(self.xt) - 1, int(t * 120)))]
    def jumpoff(self, t):
        for j in self.jumps:
            if j['t'] <= t < j['t'] + j['d']:
                u = (t - j['t']) / j['d']; return 4 * j['h'] * u * (1 - u), True
        return 0, False
    def fy(self, t): return GY - self.jumpoff(t)[0]
    def cam(self, t): return max(0, self.x(t) - 120)

    # ---- events
    def _schedule_events(self, events):
        if not events: return
        end = self.dur - {'flag': 4.6, 'fall': 9.0, 'next': 5.0}.get(self.mode, 1.4)
        if self.mode == 'fly': end = 2.8
        n = len(events); times = [0.7 + i * (end - 0.7) / max(1, n) for i in range(n)]
        for t, ev in zip(times, events):
            if isinstance(ev, str): kind, arg = ev, None
            else: kind, arg = next(iter(ev.items()))
            if isinstance(arg, dict) and 't' in arg: t = float(arg['t'])
            self._event(kind, arg, t)
    def _event(self, kind, arg, t):
        T0, tl = self.T0, self.tl
        d, h = 0.7, 46
        if self.mode == 'fly' and kind != 'power': return
        if kind in ('coin', 'jump', 'pit', 'stomp', 'block', 'power'):
            self.jumps.append(dict(t=t, d=d, h=h)); tl.add_sfx(T0 + t, 'jump')
        if kind == 'coin':
            for q in range(1, 6):
                tt = t + d * q / 6; self.coins.append([self.x(tt) + 6, self.fy(tt) - 50, tt])
        elif kind == 'pit':
            self.pits.append((self.x(t + d * 0.2) + 4, self.x(t + d * 0.8) + 8))
        elif kind == 'stomp':
            a = arg if isinstance(arg, dict) else {'label': arg or ''}
            tland = t + d
            self.enemies.append(dict(xl=self.x(tland), t=tland, label=a.get('label', ''), col=tuple(a.get('color', (200, 90, 60))), spiky=a.get('spiky', False)))
            tl.add_sfx(T0 + tland, 'stomp'); tl.add_score(T0 + tland, 100)
        elif kind in ('block', 'power'):
            a = arg if isinstance(arg, dict) else {'text': arg or '+1'}
            ta = t + d / 2; icon = a.get('icon', None if kind == 'block' else 'star')
            self.blocks.append(dict(x=self.x(ta), y=self.fy(ta) - 32 - 2 - 24, t=ta, item=a.get('text', ''), icon=icon))
            tl.add_sfx(T0 + ta, 'bump'); tl.add_sfx(T0 + ta + 0.05, 'power' if icon else 'coin')
            tl.add_score(T0 + ta, 1000 if icon else 50, 0 if icon else 1)
            if a.get('toast'): tl.toast(T0 + ta + 0.25, a['toast'])
            if icon == 'mask': self.mask_t = ta + 0.5
            if a.get('rainbow'): self.flash = (ta + 0.3, ta + 1.7)
            if a.get('jetpack'): self.jet_t = ta + 0.8; tl.add_sfx(T0 + self.jet_t, 'jet')
    def _coin_row(self, x, y, n):
        for q in range(n): self.coins.append([x + q * 11, y, None])
    def _finish_coins(self):
        for c in self.coins:
            if c[2] is None:
                for i, xx in enumerate(self.xt):
                    if xx + 16 >= c[0]: c[2] = i / 120; break
            if c[2] is not None and c[2] < self.dur:
                self.tl.add_sfx(self.T0 + c[2], 'coin'); self.tl.add_score(self.T0 + c[2], 10, 1)

    def _special(self):
        cfg, T0, tl = self.cfg, self.T0, self.tl
        if self.mode == 'fall':
            self.pits = [(self.x(3.55) + 4, self.x(3.55) + 600)]
            tl.add_sfx(T0 + 3.6, 'fall'); tl.add_score(T0 + 4.6, 0, 0, -1); tl.add_sfx(T0 + 7.5, 'gameover')
            for k in range(3): tl.add_sfx(T0 + 9.0 + k * 0.7, 'beep')
            tl.add_sfx(T0 + 11.2, 'select')
        if 'revive' in cfg:
            r = cfg['revive'] if isinstance(cfg['revive'], dict) else {'at': cfg['revive']}
            self.revive_t = float(r.get('at', self.dur * 0.66))
            tl.add_sfx(T0 + self.revive_t, '1up'); tl.add_score(T0 + self.revive_t, 0, 0, 1)
            if r.get('toast'): tl.toast(T0 + self.revive_t + 0.2, r['toast'])
        if 'sprout' in cfg and cfg.get('stop'):
            self.sprout = (self.x(float(cfg['stop']['at'])) + 34, float(cfg['stop']['at']) + 0.4); tl.add_sfx(T0 + self.sprout[1], 'grow')
        if 'sign' in cfg and cfg.get('stop'):
            self.sign = (self.x(float(cfg['stop']['at'])) + 34, cfg['sign'])
        if self.mode == 'flag':
            self.tf = self.dur - 4.4
            self.flag = self.x(self.tf) + 34
            tl.add_sfx(T0 + self.tf + 0.3, 'flag'); tl.add_sfx(T0 + self.tf + 1.4, 'clear'); tl.add_score(T0 + self.tf + 1.1, 5000)
            for k in range(5): tl.add_sfx(T0 + self.tf + 1.6 + k * 0.5, 'firework')
            if cfg.get('toast_exit'): tl.toast(T0 + self.tf + 2.0, cfg['toast_exit'])
        if self.mode == 'fly' and cfg.get('boss'):
            b = cfg['boss']
            for k in range(8): tl.add_sfx(T0 + 3.7 + k * 0.35, 'zap')
            tl.add_sfx(T0 + 6.3, 'boom'); tl.add_sfx(T0 + 7.4, 'power'); tl.add_score(T0 + 6.3, 20000); tl.add_score(T0 + 7.4, 10000)
            if b.get('toast'): tl.toast(T0 + 6.5, b['toast'], 1.8)
        if self.mode == 'next':
            self.door = self.x(3.2) + 30
            for k in range(4): tl.add_sfx(T0 + 4.4 + k * 0.4, 'beep')
        if cfg.get('jetpack_end') and self.jet_t is None:
            self.jet_t = self.dur - 1.2; tl.add_sfx(T0 + self.jet_t, 'jet')

    def _build_strip(self, photos):
        ims = [self.bank.get(p) for p in photos] or [np.zeros((118, 200, 3), np.uint8) + 30]
        gap = 8; Wd = sum(i.shape[1] for i in ims) + gap * (len(ims) + 1); Hh = max(i.shape[0] for i in ims)
        st = np.zeros((Hh, Wd, 3), np.uint8); st[:] = self.ground[2]; x = gap
        for i in ims:
            st[Hh - i.shape[0]:, x:x + i.shape[1]] = np.clip(i.astype(np.float32) * 0.92, 0, 255).astype(np.uint8); x += i.shape[1] + gap
        return st

    # ---- character
    def char_state(self, t):
        if self.mode == 'fall':
            if t < 3.6: o, _ = self.jumpoff(t); return self.x(t), GY - o, ('r1' if int(t * 7) % 2 else 'r2')
            if t < 5.0: u = t - 3.6; return self.x(3.6) + u * 10, GY + 160 * u * u, 'jump'
            return None
        if self.mode == 'fly': return self.x(t), 92 + 14 * np.sin(t * 2.2), 'jump'
        if self.mode == 'flag' and t >= self.tf:
            fx = self.flag - 10
            if t < self.tf + 0.3: u = (t - self.tf) / 0.3; return self.x(self.tf) + (fx - self.x(self.tf)) * u, GY - 70 * np.sin(u * 1.57), 'jump'
            if t < self.tf + 1.1: u = (t - self.tf - 0.3) / 0.8; return fx, GY - 70 + 70 * u, 'jump'
            if t < self.tf + 2.0: u = (t - self.tf - 1.1) / 0.9; return fx + 70 * u, GY, ('r1' if int(t * 10) % 2 else 'r2')
            return None
        if self.cfg.get('landing') and t < 1.0: return self.x(t), 92 + 58 * ease(t), 'jump'
        if self.jet_t is not None and t >= self.jet_t:
            u = t - self.jet_t; return self.x(t), GY - min(70, 60 * u * u + 20 * u), 'jump'
        o, air = self.jumpoff(t)
        frame = 'jump' if air else ('idle' if self.v(t) < 3 else ('r1' if int(t * 10) % 2 else 'r2'))
        return self.x(t), GY - o, frame

    def mono_at(self, t):
        m = self.mono
        if hasattr(self, 'revive_t'): m = m * (1 - ease((t - self.revive_t) / 1.4))
        return m

    # ---- draw
    def render(self, t, img):
        cfg = self.cfg; cam = self.cam(t)
        sky = np.array(self.sky, np.float32)
        for yy in range(GY): img[yy] = np.clip(sky * (0.7 + 0.5 * yy / GY), 0, 255).astype(np.uint8)
        img[GY:] = 8
        st = self.strip; sw = st.shape[1]
        par = min(0.95, max(0.15, (sw - VW) / self.camtravel)) if sw > VW else 0.0
        off = -cam * par + (0 if sw > VW else (VW - sw) / 2)
        xa = int(round(off)); a0, a1 = max(0, xa), min(VW, xa + sw)
        if a1 > a0: img[GY - st.shape[0]:GY, a0:a1] = st[:, a0 - xa:a1 - xa]
        gc, gd, _ = self.ground
        if self.mode != 'fly':
            for gx in range(-int(cam) % 12 - 12, VW, 12):
                wx = gx + cam
                if any(p0 <= wx + 6 <= p1 for p0, p1 in self.pits): continue
                rect(img, gx, GY, 12, VH - GY, gc); rect(img, gx, GY, 12, 1, tuple(min(255, c + 50) for c in gc))
                rect(img, gx + 11, GY, 1, VH - GY, gd); rect(img, gx, GY + 10, 12, 1, gd); rect(img, gx + 6, GY + 10, 1, 10, gd)
                if cfg.get('conveyor'):
                    ph = int(t * 24) % 6
                    for k in range(0, 12, 6): rect(img, gx + (k + ph) % 12, GY + 4, 2, 2, (250, 220, 80))
            for p0, p1 in self.pits: rect(img, p0 - cam, GY, p1 - p0, VH - GY, (5, 5, 10))
        for k, sx in enumerate(cfg.get('props', [])):
            spr_ = {'suitcase': SUIT, 'box': BOX}.get(cfg.get('prop', 'suitcase'), SUIT)
            blit(img, spr_, sx + (t * 24 if cfg.get('conveyor') else 0) - cam, GY - 22, 2)
        if getattr(self, 'sign', None):
            sx, txt = self.sign; xx = sx - cam; w = max(64, text_width(txt, 12) + 8)
            rect(img, xx + w / 2 - 1, GY - 30, 2, 30, (110, 70, 40)); rect(img, xx, GY - 46, w, 18, (240, 230, 200))
            put_text(img, txt, xx + w / 2, GY - 44, 12, (60, 30, 20), center=True, shadow=None)
        if self.sprout and t >= self.sprout[1]:
            sx, tg = self.sprout; u = min(1, (t - tg) / 1.6); hgt = int(4 + 22 * ease(u)); xx = sx - cam
            rect(img, xx + 5, GY - hgt, 2, hgt, (70, 180, 70))
            if u > 0.4: rect(img, xx + 1, GY - hgt + 2, 4, 3, (110, 220, 100)); rect(img, xx + 7, GY - hgt + 5, 4, 3, (110, 220, 100))
            if u > 0.9:
                for q in range(3): rect(img, xx + 3 + q * 2, GY - hgt - 3 - (q % 2) * 2, 2, 2, (255, 240, 120) if int(t * 8) % 2 else (120, 240, 255))
        if self.flag:
            fx = self.flag - cam; rect(img, fx, GY - 96, 2, 96, (220, 220, 220)); rect(img, fx - 1, GY - 99, 4, 4, (255, 210, 60))
            u = max(0, min(1, (t - self.tf - 0.3) / 0.8)); rect(img, fx - 14, GY - 92 + u * 80, 14, 10, (230, 60, 70))
            ex = self.flag + 50 - cam; rect(img, ex, GY - 34, 30, 34, (60, 40, 30)); rect(img, ex + 8, GY - 22, 14, 22, (10, 8, 8))
            put_text(img, cfg.get('exit_sign', 'EXIT'), ex + 15, GY - 47, 12, (255, 220, 90), center=True)
        if self.door:
            dx = self.door - cam; rect(img, dx, GY - 40, 30, 40, (30, 30, 40)); rect(img, dx + 2, GY - 38, 26, 38, (240, 200, 90) if int(t * 3) % 2 else (255, 230, 140))
            put_text(img, 'NEXT', dx + 15, GY - 54, 12, (255, 255, 255), center=True)
        for b in self.blocks:
            bx, by = b['x'] - cam, b['y']
            if t < b['t']: blit(img, BLOCK, bx, by, 2); continue
            blit(img, USED, bx, by - max(0, 1 - (t - b['t']) / 0.15) * 6, 2); u = t - b['t']
            if u >= 1.6: continue
            if not b['icon']:
                if u < 0.35: blit(img, COIN[int(u * 12) % 4], bx + 6, by - 16 - u * 50, 2)
                if u < 0.9: put_text(img, b['item'], bx + 12, by - 16 - min(u, 0.4) * 20, 12, (255, 240, 120), center=True, alpha=max(0, min(1, (0.9 - u) * 4)))
            else:
                blit(img, ICONS.get(b['icon'], ICONS['star']), bx + 1, by - 22 - min(u, 0.5) * 16, 2, alpha=max(0, min(1, (1.6 - u) * 1.5)))
                put_text(img, b['item'], bx + 12, by - 40 - min(u, 0.6) * 12, 12, (140, 240, 255), center=True, alpha=max(0, min(1, (1.6 - u) * 2)))
        for c in self.coins:
            if c[2] is not None and t >= c[2]:
                u = t - c[2]
                if u < 0.3:
                    for q in range(4): rect(img, c[0] - cam + 6 + np.cos(q * 1.57 + u * 9) * u * 40, c[1] + 6 + np.sin(q * 1.57 + u * 9) * u * 40, 3, 3, (255, 250, 200))
                continue
            blit(img, COIN[int(t * 10 + c[0]) % 4], c[0] - cam, c[1], 2)
        for e in self.enemies:
            if t < e['t']:
                ex = e['xl'] + (e['t'] - t) * 10 - cam; bob = int(t * 6) % 2
                blit(img, blob(e['col'], spiky=e['spiky']), ex, GY - 16 - bob * 2, 2)
                if e['label']: put_text(img, e['label'], ex + 12, GY - 34, 12, (255, 255, 255), center=True)
            elif t < e['t'] + 0.6:
                blit(img, blob(e['col'], flat=True), e['xl'] - cam, GY - 8, 2)
                put_text(img, '+100', e['xl'] - cam + 12, GY - 50 - (t - e['t']) * 20, 12, (255, 255, 255), center=True)
        st_ = self.char_state(t)
        if st_ is not None:
            x, y, frame = st_
            flash = None
            if self.flash and self.flash[0] <= t < self.flash[1]:
                flash = [(255, 80, 80), (255, 220, 60), (80, 220, 255), (180, 100, 255)][int(t * 15) % 4]
            mask = self.mask_t is not None and t >= self.mask_t
            if (self.jet_t is not None and t >= self.jet_t) or self.mode == 'fly':
                rect(img, x - cam - 6, y - 26, 6, 14, (90, 90, 110))
                rect(img, x - cam - 6, y - 12, 6, 6 + int(t * 20) % 4 * 2, (255, 170, 40) if int(t * 20) % 2 else (255, 240, 120))
            blit(img, self.tl.hero.sprite(frame, self.shirt, mask, flash), x - cam, y - 32, 2)
        if hasattr(self, 'revive_t') and self.revive_t <= t < self.revive_t + 1.4:
            put_text(img, cfg.get('revive', {}).get('text', '1UP') if isinstance(cfg.get('revive'), dict) else '1UP',
                     self.x(self.revive_t) - cam + 12, GY - 50 - (t - self.revive_t) * 20, 16, (120, 255, 120), center=True)
        m = self.mono_at(t)
        if m > 0:
            g = img.astype(np.float32).mean(2, keepdims=True); img[:] = (img * (1 - m) + g * m * np.array([0.92, 0.96, 1.0])).astype(np.uint8)
        self._overlays(t, img, cam)

    def _overlays(self, t, img, cam):
        cfg = self.cfg
        if 'counter' in cfg and not (self.mode == 'flag' and t >= self.tf + 1.3):
            c = cfg['counter']; counter(img, t, float(c.get('from_t', 0.8)), float(c.get('to_t', self.dur - 2)), c['label'], int(c.get('from', 0)), int(c.get('to', 100)), c.get('plus', True))
        if self.mode == 'fall':
            if t >= 4.6: img[:] = (img * (1 - min(1, (t - 4.6) / 0.4))).astype(np.uint8)
            if 5.0 <= t < 7.5:
                put_text(img, cfg.get('title', 'LOW POINT'), VW / 2, 70, 32, (200, 200, 210), center=True, alpha=min(1, (t - 5.0) / 0.5))
                if cfg.get('fall_dialog'): dialog(img, t, cfg['fall_dialog'], 5.6, 7.5, top=118)
            if 7.5 <= t < 9.0: put_text(img, 'GAME OVER?', VW / 2, 74, 24, (230, 230, 230), center=True)
            if 9.0 <= t < 12.0:
                put_text(img, 'CONTINUE?', VW / 2, 56, 24, (255, 255, 255), center=True)
                if t < 11.1: put_text(img, str(max(7, 9 - int((t - 9.0) / 0.7))), VW / 2, 90, 32, (255, 220, 90), center=True)
                put_text(img, ('▶ ' if (t < 11.2 or int(t * 8) % 2) else '  ') + 'YES     NO', VW / 2, 130, 16, (255, 255, 255), center=True)
        if self.mode == 'flag' and t >= self.tf + 1.4:
            put_text(img, cfg.get('exit_text', 'STAGE CLEAR!'), VW / 2, 52, 32, (255, 220, 90), center=True, alpha=min(1, (t - self.tf - 1.4) / 0.3))
            for k in range(5):
                t0 = self.tf + 1.6 + k * 0.5
                if t0 <= t < t0 + 1.0:
                    u = t - t0; cx, cy = 60 + k * 50, 40 + (k % 2) * 20; col = [(255, 90, 90), (255, 220, 90), (90, 220, 255), (180, 120, 255), (120, 255, 140)][k]
                    for q in range(12):
                        a = q / 12 * 6.283; rect(img, cx + np.cos(a) * u * 40, cy + np.sin(a) * u * 40 + u * u * 10, 2, 2, col, max(0, 1 - u))
        if self.mode == 'fly' and cfg.get('boss'): self._boss(t, img, cam)
        if self.mode == 'next' and t >= self.dur - 4.0:
            k = t - (self.dur - 4.0)
            rect(img, 0, 0, VW, VH, (0, 0, 0), min(0.85, k / 0.4))
            put_text(img, cfg.get('next_title', 'NEXT LEVEL：???'), VW / 2, 60, 16, (255, 255, 255), center=True)
            u = min(1, (k - 0.4) / 1.6); rect(img, 70, 90, 180, 10, (60, 60, 70)); rect(img, 70, 90, 180 * 0.62 * ease(max(0, u)), 10, (120, 230, 140))
            put_text(img, ('LOADING ' + str(int(62 * ease(max(0, u)))) + '%') if k < 2.2 else 'LOADING ???', VW / 2, 106, 12, (200, 200, 200), center=True)
            if k >= 2.4: put_text(img, cfg.get('next_text', 'TO BE DECIDED……'), VW / 2, 130, 16, (255, 220, 90), center=True)

    def _boss(self, t, img, cam):
        b = self.cfg['boss']; bx, by = 222, 84
        if 3.0 <= t < 7.0:
            x = bx + (1 - ease(min(1, (t - 3.0) / 0.6))) * 120
            hp = 1 - max(0, min(1, (t - 3.7) / 2.6))
            if t < 6.3:
                s = BOSS.copy()
                if 3.7 <= t < 6.3 and (t - 3.7) % 0.35 < 0.08: s[..., :3] = 255
                blit(img, s, x, by + np.sin(t * 3) * 3, 4)
                put_text(img, 'BOSS：' + b.get('name', '???'), x + 32, by - 16, 12, (255, 120, 120), center=True)
                rect(img, x, by - 2, 64, 4, (60, 20, 20)); rect(img, x, by - 2, 64 * hp, 4, (255, 70, 70))
            if 3.7 <= t < 6.3 and (t - 3.7) % 0.35 < 0.16:
                cx, cy = self.x(t) - cam + 26, 92 + 14 * np.sin(t * 2.2) - 18
                for q in range(0, 90, 2):
                    rect(img, cx + (x + 30 - cx) * q / 90, cy + (by + 20 - cy) * q / 90, 3, 2, (120, 240, 255) if q % 4 else (255, 255, 255))
                put_text(img, b.get('attack', 'ATTACK!'), cx + 10, cy - 20, 12, (120, 240, 255))
            if t >= 6.3:
                u = t - 6.3
                for q in range(24):
                    a = q / 24 * 6.283; rect(img, bx + 32 + np.cos(a) * u * 90, by + 22 + np.sin(a) * u * 90, 3, 3, [(255, 220, 90), (255, 120, 60), (255, 255, 255)][q % 3], max(0, 1 - u * 1.3))
        if 6.5 <= t < 7.4:
            u = (t - 6.5) / 0.9; gx = bx + 26 + (self.x(t) - cam + 6 - bx - 26) * ease(u); gy = by + 20 + (90 - by - 20) * ease(u) - np.sin(u * 3.14) * 30
            blit(img, GEM, gx, gy, 2)
        if 7.4 <= t < 8.6 and b.get('reward'): put_text(img, b['reward'], VW / 2, 122 - (t - 7.4) * 10, 24, (140, 240, 255), center=True)


# ---------------------------------------------------------------- UI pieces
def hud(img, tl, T, world, label):
    rect(img, 0, 0, VW, 15, (0, 0, 0), 0.55)
    sc, co, li = tl.totals(T)
    put_text(img, f"{tl.meta.get('hero_name', 'HERO')[:8]} {sc:06d}", 4, 1, 12, (255, 255, 255))
    blit(img, COIN[0], 94, 3); put_text(img, f'×{co:03d}', 102, 1, 12, (255, 230, 120))
    put_text(img, world, 138, 1, 12, (255, 255, 255)); put_text(img, label, 200, 1, 12, (140, 230, 255))
    blit(img, HEART, 290, 4); put_text(img, f'×{li}', 298, 1, 12, (255, 255, 255))

def dialog(img, t, lines, t0, t1, top=18):
    if not (t0 <= t < t1): return
    if isinstance(lines, str): lines = [lines]
    n = int((t - t0) * 20); hgt = 8 + 14 * len(lines)
    frame_box(img, 6, top, VW - 12, hgt)
    for i, ln in enumerate(lines):
        k = max(0, min(len(ln), n)); n -= len(ln)
        if k: put_text(img, ln[:k], 14, top + 4 + i * 14, 12, (255, 255, 255), shadow=None)
    if n > 4 and int(t * 3) % 2: put_text(img, '▼', VW - 20, top + hgt - 13, 12, (255, 255, 255), shadow=None)

def counter(img, t, t0, t1, lab, n0, n1, plus=True, y=52):
    if t < t0: return
    u = min(1, (t - t0) / max(0.01, t1 - t0)); n = int(n0 + (n1 - n0) * u)
    s = f'{lab} ×{n}' + ('+' if plus and u >= 1 else '')
    w = text_width(s, 16); rect(img, VW - w - 16, y - 2, w + 10, 20, (0, 0, 0), 0.6); put_text(img, s, VW - w - 11, y, 16, (255, 230, 120))

def draw_toasts(img, tl, T):
    for t0, t1, txt in tl.toasts:
        if t0 <= T < t1:
            u = T - t0; w = text_width(txt, 12) + 18
            x = VW - w - 6 + max(0, 1 - u / 0.25) * (w + 10) + max(0, (u - (t1 - t0 - 0.25)) / 0.25) * (w + 10)
            frame_box(img, x, 76, w, 18, fill=(30, 20, 8), border=(255, 210, 90), alpha=0.9)
            put_text(img, txt, x + 9, 79, 12, (255, 225, 120), shadow=None)

def draw_bar(img, t, bar, dur):
    lab = bar.get('label', 'HP'); a, b = float(bar.get('from', 1.0)), float(bar.get('to', 0.3))
    end = float(bar.get('until', dur)); v = a + (b - a) * min(1, t / max(0.01, end))
    if 'refill_at' in bar and t >= float(bar['refill_at']): v = min(1, v + (t - float(bar['refill_at'])) / 0.8)
    col = tuple(bar.get('color', (90, 220, 120)))
    put_text(img, lab, 8, 52, 12, (255, 255, 255)); x0 = 12 + text_width(lab, 12)
    rect(img, x0, 55, 80, 8, (30, 30, 30)); rect(img, x0, 55, 80 * max(0, v), 8, col if v > 0.25 or int(t * 6) % 2 else (255, 255, 255)); rect(img, x0, 55, 80, 1, (255, 255, 255))


# ---------------------------------------------------------------- non-level segments
def seg_presents(img, tl, t, d):
    a = max(0, min(1, t / 0.5, (d['dur'] - t) / 0.4))
    put_text(img, tl.meta.get('studio', 'PIXEL LIFE QUEST'), VW / 2, 66, 32, (255, 255, 255), center=True, alpha=a)
    put_text(img, 'PRESENTS', VW / 2, 104, 12, (180, 180, 190), center=True, alpha=a)

def seg_title(img, tl, t, d, T):
    m = tl.meta
    for i in range(60): rect(img, (hsh(i) * VW + T * 4 * (1 + hsh(i + 3))) % VW, hsh(i + 9) * 120, 1, 1, (200, 200, 255), 0.4 + 0.6 * hsh(i + 1))
    rect(img, 0, GY, VW, 30, (196, 140, 90)); rect(img, 0, GY, VW, 1, (240, 190, 140))
    put_text(img, m.get('title_small', ''), VW / 2, 30, 16, (255, 210, 90), center=True)
    title = m.get('title', 'LIFE QUEST'); size = 32 if text_width(title, 32) < 300 else 24
    put_text(img, title, VW / 2, 50, size, (255, 255, 255), center=True, shadow=(200, 60, 60))
    put_text(img, m.get('subtitle', ''), VW / 2, 86, 12, (160, 230, 255), center=True)
    press = d['dur'] - 0.8
    if (int(t * 2.5) % 2 == 0 and t < press) or (t >= press and int(t * 12) % 2 == 0): put_text(img, 'PRESS START', VW / 2, 102, 12, (255, 255, 255), center=True)
    jump = max(0, 1 - abs(t - press - 0.4) / 0.3) * 24 if t > press else 0
    blit(img, tl.hero.sprite('idle' if t < press else 'jump', color(m.get('title_shirt', 'white'))), 148, GY - 32 - jump, 2)

def seg_name(img, tl, t, d):
    m = tl.meta; frame_box(img, 20, 20, VW - 40, VH - 40, fill=(10, 10, 30), alpha=1)
    name = m.get('hero_name', 'HERO')[:8]
    if t < 2.2:
        put_text(img, m.get('name_prompt', '请输入主角名字：'), VW / 2, 50, 16, (255, 255, 255), center=True)
        n = int(max(0, t - 0.5) / 0.22) + (1 if t >= 0.5 else 0); shown = name[:n]; x0 = VW / 2 - len(name) * 10
        for i in range(len(name)):
            rect(img, x0 + i * 20, 104, 14, 2, (255, 255, 255))
            if i < len(shown): put_text(img, shown[i], x0 + 7 + i * 20, 84, 16, (255, 220, 90), center=True)
        if t > 1.9: put_text(img, 'OK!', VW / 2, 120, 12, (120, 255, 140), center=True)
    else:
        blit(img, tl.hero.sprite('idle', color(m.get('title_shirt', 'white'))), 44, 56, 4)
        rows = [('主角', name)] + [tuple(r) for r in m.get('stats', [])]
        for i, (a, b) in enumerate(rows[:6]):
            if t > 2.2 + i * 0.25: put_text(img, a + '：', 130, 40 + i * 18, 12, (160, 230, 255)); put_text(img, str(b), 172, 40 + i * 18, 12, (255, 255, 255))

def seg_card(img, tl, t, d, T):
    put_text(img, d.get('world', ''), VW / 2, 48, 32, (255, 255, 255), center=True)
    put_text(img, d.get('label', ''), VW / 2, 92, 16, (255, 220, 90), center=True)
    if d.get('sub'): put_text(img, d['sub'], VW / 2, 114, 12, (160, 230, 255), center=True)
    blit(img, tl.hero.sprite('idle', color(tl.meta.get('title_shirt', 'white'))), 128, 126, 2)
    put_text(img, f'× {tl.totals(T)[2]}', 158, 140, 16, (255, 255, 255))

def seg_choice(img, tl, t, d):
    img[:] = (18, 20, 40); rect(img, 0, GY, VW, 30, (90, 90, 96)); rect(img, 0, GY, VW, 1, (140, 140, 150))
    opts = d.get('options', ['A', 'B'])[:2]; pick = int(d.get('pick', 1))
    for sx, txt in zip((40, 216), opts):
        rect(img, sx + 30, GY - 30, 2, 30, (110, 70, 40)); rect(img, sx, GY - 46, 64, 18, (240, 230, 200)); put_text(img, txt.rstrip('！!'), sx + 32, GY - 44, 12, (60, 30, 20), center=True, shadow=None)
    go = 2.8; dirn = 1 if pick == 1 else -1
    x = 148 + (0 if t < go else (t - go) * 110 * dirn)
    blit(img, tl.hero.sprite('idle' if t < go else ('r1' if int(t * 10) % 2 else 'r2'), color(d.get('shirt', 'black'))), x, GY - 32, 2)
    if t < go and int(t * 4) % 2: put_text(img, '？', 172, GY - 50, 16, (255, 255, 255))
    dialog(img, t, [d.get('question', '？')], 0.1, d['dur'], top=20)
    if 0.6 <= t < go:
        frame_box(img, 90, 50, 140, 40, alpha=0.9); sel = 1 - pick if t < 2.0 else pick
        for i, o in enumerate(opts):
            put_text(img, ('▶ ' if (i == sel and (int(t * 6) % 2 or t > 2.0)) else '   ') + o, 104, 55 + i * 16, 12, (255, 255, 255) if i == sel else (150, 150, 160), shadow=None)

def seg_load(img, tl, t, d, T):
    r = np.random.default_rng(int(T * 30)); img[:] = r.integers(0, 60, (VH, VW, 1)).astype(np.uint8)
    for _ in range(8):
        y = int(r.integers(0, VH)); img[y:y + 2] = r.integers(80, 255, 3)
    put_text(img, d.get('text', '读取存档中……'), VW / 2, 66, 16, (255, 255, 255), center=True)
    put_text(img, d.get('save', 'SAVE 01：WORLD 1-1'), VW / 2, 92, 12, (255, 220, 90), center=True)
    rect(img, 80, 112, 160, 6, (40, 40, 50)); rect(img, 80, 112, 160 * min(1, t / max(0.1, d['dur'] - 0.4)), 6, (120, 230, 140))

def seg_end(img, tl, t, d):
    def fa(t0): return max(0, min(1, (t - t0) / 0.4))
    put_text(img, d.get('headline', 'GAME NOT OVER'), VW / 2, 26, 24, (255, 255, 255), center=True, alpha=fa(0.2))
    for i, (txt, col, size) in enumerate(zip(d.get('lines', []), [(255, 220, 90), (255, 255, 255), (200, 200, 210), (200, 200, 210)], [12, 16, 12, 12])):
        put_text(img, txt, VW / 2, 50 + i * 18, size, col, center=True, alpha=fa(1.0 + i * 0.9))
    if t > 5.4: put_text(img, tl.meta.get('credit', ''), VW / 2, 126, 16, (140, 240, 255) if int(t * 2) % 2 or t > 7 else (255, 255, 255), center=True, alpha=fa(5.4))
    blit(img, tl.hero.sprite('r1' if int(t * 8) % 2 else 'r2', color(tl.meta.get('title_shirt', 'white'))), -24 + t * 40, 146, 2)


def frame(tl, T):
    img = np.zeros((VH, VW, 3), np.uint8)
    for kind, T0, T1, d in tl.seg:
        if T0 <= T < T1: break
    else:
        return img
    t = T - T0; d = dict(d); d['dur'] = T1 - T0
    if kind == 'presents': seg_presents(img, tl, t, d)
    elif kind == 'title': seg_title(img, tl, t, d, T)
    elif kind == 'name': seg_name(img, tl, t, d)
    elif kind == 'card': seg_card(img, tl, t, d, T)
    elif kind == 'choice': seg_choice(img, tl, t, d)
    elif kind == 'save': seg_load(img, tl, t, d, T)
    elif kind == 'end': seg_end(img, tl, t, d)
    elif kind == 'level':
        L = d['level']; L.render(t, img)
        hud(img, tl, T, d['world'], d['label'])
        if d.get('bar'): draw_bar(img, t, d['bar'], L.dur)
        for t0, t1, lines in d['dialogs']: dialog(img, t, lines, t0, t1)
    draw_toasts(img, tl, T)
    edge = min(t, T1 - T)
    if kind != 'presents' and kind != 'save' and edge < 0.12: img[:] = (img * (edge / 0.12)).astype(np.uint8)
    return img
