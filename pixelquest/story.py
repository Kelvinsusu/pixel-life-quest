"""YAML story -> Timeline (segments, sfx, score, toasts, music cues)."""
import yaml
from .gfx import Hero
from .engine import Timeline, Level
from .pixelate import PhotoBank

DEFAULT_DUR = {'presents': 2.0, 'title': 4.0, 'name': 4.8, 'card': 1.8, 'choice': 3.2, 'save': 2.2, 'end': 9.0}
KEYS = [0, 2, 5, 7, 4, 9, 2, 0]


def _hero(h):
    h = h or {}
    kw = {k: tuple(v) for k, v in h.items() if k in ('hair', 'skin', 'pants', 'shoes')}
    return Hero(glasses=h.get('glasses', True), **kw)


def _dialog_slots(level, dialogs):
    """Spread dialog boxes evenly across the part of a level where nothing else is on top."""
    out = []
    if not dialogs: return out
    lo, hi = 0.3, level.dur - 0.6
    if level.mode == 'fall': hi = 3.4
    if level.mode == 'flag': hi = level.dur - 4.6
    if level.mode == 'next': hi = level.dur - 4.2
    if level.mode == 'fly' and level.cfg.get('boss'): hi = 3.0
    free = [d for d in dialogs if not isinstance(d, dict) or 'at' not in d]
    n = len(free); slot = (hi - lo) / max(1, n); k = 0
    for d in dialogs:
        if isinstance(d, dict) and 'at' in d:
            t0 = float(d['at']); t1 = float(d.get('to', t0 + 3.0)); lines = d.get('lines', d.get('text', ''))
        else:
            t0 = lo + k * slot; t1 = t0 + min(3.4, slot - 0.15); lines = d; k += 1
        out.append((t0, t1, lines if isinstance(lines, list) else [lines]))
    return out


def build(story_path, photo_dir):
    with open(story_path, encoding='utf-8') as f: S = yaml.safe_load(f)
    meta = S.get('meta', {}); tl = Timeline(meta, _hero(S.get('hero')))
    bank = PhotoBank(photo_dir)
    T = 0.0; lv = 0
    for sc in S['scenes']:
        if isinstance(sc, str): kind, d = sc, {}
        else: kind, d = next(iter(sc.items())); d = dict(d or {})
        if kind == 'level':
            world = d.get('world', f'WORLD {lv + 1}-1'); label = d.get('label', '')
            mus = dict(d.get('music') or {}); mus.setdefault('key', KEYS[lv % len(KEYS)])
            if d.get('card', True):
                cd = float(d.get('card_dur', DEFAULT_DUR['card']))
                tl.seg.append(('card', T, T + cd, dict(world=world, label=label, sub=d.get('sub'))))
                tl.music.append(('jingle', T + 0.2, T + cd, {})); tl.add_sfx(T + 0.2, 'start'); T += cd
            L = Level(tl, bank, T, d, lv)
            tl.seg.append(('level', T, T + L.dur, dict(level=L, world=world, label=label, bar=d.get('bar'),
                                                       dialogs=_dialog_slots(L, d.get('dialogs', [])))))
            tl.music.append(('level', T, T + L.dur, dict(mus, mode=L.mode, bonus=bool(d.get('bonus')), boss=bool(d.get('boss')),
                                                         flag_t=getattr(L, 'tf', None))))
            T += L.dur; lv += 1
            continue
        dur = float(d.get('dur', DEFAULT_DUR.get(kind, 3.0)))
        tl.seg.append((kind, T, T + dur, d))
        tl.music.append((kind, T, T + dur, d.get('music') or {}))
        if kind == 'title': tl.add_sfx(T + dur - 0.8, 'start')
        if kind == 'name':
            n = len(meta.get('hero_name', 'HERO')[:8])
            for i in range(n): tl.add_sfx(T + 0.5 + i * 0.22, 'select')
            for i in range(min(6, 1 + len(meta.get('stats', [])))): tl.add_sfx(T + 2.2 + i * 0.25, 'beep')
        if kind == 'choice':
            tl.add_sfx(T + 1.2, 'beep'); tl.add_sfx(T + 2.0, 'beep'); tl.add_sfx(T + 2.4, 'select')
            if d.get('toast'): tl.toast(T + 2.6, d['toast'])
        if kind == 'save':
            for k in range(int(dur / 0.3)): tl.add_sfx(T + k * 0.3, 'glitch')
        T += dur
    tl.dur = T
    return tl
