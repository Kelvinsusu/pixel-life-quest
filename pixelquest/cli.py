"""pixelquest CLI: story.yaml + photos -> pixel platformer video, chiptune soundtrack and covers."""
import argparse, os, subprocess, sys, time
import cv2, numpy as np
from . import gfx, story, engine, chiptune, cover


def main(argv=None):
    ap = argparse.ArgumentParser(prog='pixelquest', description='Turn a life story into an 8-bit platformer video.')
    ap.add_argument('story', help='path to story.yaml')
    ap.add_argument('--photos', help='photo folder (default: <story dir>/photos)')
    ap.add_argument('--out', default='out', help='output folder (default: out)')
    ap.add_argument('--name', help='output file stem (default: story file name)')
    ap.add_argument('--font', help='path to a CJK pixel-friendly font (.ttf/.ttc/.otf)')
    ap.add_argument('--font-index', type=int, default=0, help='face index inside a .ttc')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--preview', help='comma-separated seconds, e.g. 5,30.5 - save PNG frames only')
    ap.add_argument('--no-covers', action='store_true')
    ap.add_argument('--no-video', action='store_true', help='only covers + soundtrack')
    a = ap.parse_args(argv)

    gfx.set_font(a.font, a.font_index)
    photos = a.photos or os.path.join(os.path.dirname(os.path.abspath(a.story)), 'photos')
    os.makedirs(a.out, exist_ok=True)
    stem = a.name or os.path.splitext(os.path.basename(a.story))[0]
    t0 = time.time()
    tl = story.build(a.story, photos)
    print(f'timeline: {tl.dur:.1f}s, {len(tl.seg)} segments, {len(tl.sfx)} sfx')

    if a.preview:
        for s in a.preview.split(','):
            p = os.path.join(a.out, f'{stem}_{float(s):06.2f}.png')
            cv2.imwrite(p, gfx.upscale(engine.frame(tl, float(s)))[..., ::-1]); print('preview', p)
        return

    if not a.no_covers:
        all_photos = []
        for kind, _, _, d in tl.seg:
            if kind == 'level': all_photos += [p for p in d['level'].cfg.get('photos', []) if p not in all_photos]
        pick = tl.meta.get('cover', {}).get('photos') or all_photos
        bank = next(d['level'].bank for k, _, _, d in tl.seg if k == 'level')
        cover.make_covers(tl, bank, pick, os.path.join(a.out, f'{stem}_cover_16x9.png'), os.path.join(a.out, f'{stem}_cover_9x16.png'))
        print('covers ok')

    wav = os.path.join(a.out, f'{stem}.wav'); chiptune.render(tl, wav); print('soundtrack ok')
    if a.no_video: return

    mp4 = os.path.join(a.out, f'{stem}.mp4')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1920x1080', '-r', str(a.fps), '-i', '-',
           '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-tune', 'animation', '-crf', '18', '-pix_fmt', 'yuv420p',
           '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', mp4]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(tl.dur * a.fps)
    for i in range(n):
        pr.stdin.write(gfx.upscale(engine.frame(tl, i / a.fps)).tobytes())
        if i % (a.fps * 10) == 0: print(f'  {i / a.fps:5.0f}s / {tl.dur:.0f}s', flush=True)
    pr.stdin.close(); pr.wait()
    if pr.returncode: sys.exit('ffmpeg failed')
    print(f'done: {mp4}  ({time.time() - t0:.0f}s)')


if __name__ == '__main__':
    main()
