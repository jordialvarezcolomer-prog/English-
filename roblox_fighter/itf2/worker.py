"""Render one share of the film and push it in small video segments.
  python3 worker.py K [--of 12] [--minutes 105]       resumable: run again until it prints ALL DONE"""
import os, sys, time, glob, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
BRANCH = 'claude/peaceful-franklin-xmoqoy'; CHUNK = 12; N = 3167
argv = sys.argv[1:]; K = int(argv[0])
OF = int(argv[argv.index('--of') + 1]) if '--of' in argv else 12
MINUTES = float(argv[argv.index('--minutes') + 1]) if '--minutes' in argv else 105
SEG = os.path.join(HERE, 'segments'); WORK = os.path.join(HERE, f'out_w{K:02d}'); os.makedirs(SEG, exist_ok=True); os.makedirs(WORK, exist_ok=True)
chunks = list(range((N + CHUNK - 1) // CHUNK)); per = (len(chunks) + OF - 1) // OF; mine = chunks[K * per:(K + 1) * per]
RUNNING = 8                                       # only 8 sessions could start: they also share the other workers' chunks
if K < RUNNING: mine += [c for c in chunks[RUNNING * per:] if c % RUNNING == K]

def git(*a, check=True): return subprocess.run(['git', '-C', ROOT, *a], check=check, capture_output=True, text=True)
def sync():
    """bring in the other sessions' segments (distinct files, so a rebase never conflicts)"""
    git('fetch', 'origin', BRANCH); r = git('rebase', '--autostash', 'FETCH_HEAD', check=False)
    if r.returncode: git('rebase', '--abort', check=False); raise RuntimeError('rebase failed: ' + r.stderr)
def taken(c):
    """is this chunk already on the branch?"""
    git('fetch', 'origin', BRANCH)
    return git('cat-file', '-e', f'FETCH_HEAD:roblox_fighter/itf2/segments/c_{c:03d}.mp4', check=False).returncode == 0
def push(path, msg):
    git('add', path); git('commit', '-m', msg + '\n\nCo-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>', check=False)
    for attempt in range(8):
        try:
            sync(); r = git('push', 'origin', f'HEAD:{BRANCH}', check=False)
            if r.returncode == 0: return True
            print('push refused:', r.stderr.strip()[-300:], flush=True)
        except Exception as e: print('sync failed:', e, flush=True)
        time.sleep(5 * (attempt + 1) + K)
    return False

try: sync()
except Exception as e: print('sync failed:', e, flush=True)
todo = [c for c in mine if not os.path.exists(os.path.join(SEG, f'c_{c:03d}.mp4'))]
print(f'worker {K}: {len(mine) - len(todo)}/{len(mine)} chunks already done', flush=True)
# when its own share is done, a worker helps the others, starting from the end of the one with most left
def helpers():
    left = {}
    for k in range(RUNNING):
        if k == K: continue
        theirs = chunks[k * per:(k + 1) * per] + [c for c in chunks[RUNNING * per:] if c % RUNNING == k]
        left[k] = [c for c in theirs if not os.path.exists(os.path.join(SEG, f'c_{c:03d}.mp4'))]
    best = max(left.values(), key=len)
    return best[-1] if len(best) > 1 else None
if not todo and helpers() is None: print('ALL DONE', flush=True); sys.exit()

sys.argv = ['film', '--res', '1080x1920', '--samples', '8']
sys.path.insert(0, HERE)
import film as F, post
F.setup_render(1080, 1920, 8)
start = time.time(); last = 0.0
def queue():
    yield from todo
    while True:
        try: sync()
        except Exception as e: print('sync failed:', e, flush=True); return
        c = helpers()
        if c is None: return
        print(f'helping with chunk {c}', flush=True); yield c
for c in queue():
    if time.time() - start + last > MINUTES * 60: print('TIME UP, run me again', flush=True); break
    if os.path.exists(os.path.join(SEG, f'c_{c:03d}.mp4')) or taken(c): continue
    t0 = time.time(); first = c * CHUNK; frames = range(first, min(N, first + CHUNK))
    for i in frames:
        png = os.path.join(WORK, f'f_{i:04d}.png')
        if not os.path.exists(png):
            exr = png[:-4] + '.exr'; t = time.time(); F.render_frame(i, exr, 1080, 1920); post.process((exr, png + '.tmp.png', i)); F.overlay(png + '.tmp.png', exr[:-4] + '.json'); os.rename(png + '.tmp.png', png)
            os.remove(exr); os.remove(exr[:-4] + '.json'); print(f'FRAME {i} {time.time() - t:.0f}s', flush=True)
    seg = os.path.join(SEG, f'c_{c:03d}.mp4')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '24', '-start_number', str(first), '-i', os.path.join(WORK, 'f_%04d.png'), '-frames:v', str(len(frames)),
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-f', 'mp4', seg + '.tmp'], check=True)
    os.rename(seg + '.tmp', seg)
    if c not in mine and taken(c): os.remove(seg); sync(); print(f'CHUNK {c} was done by its owner', flush=True)
    else: ok = push(seg, f'Render segment {c:03d} (session {K})'); print(f'CHUNK {c} done, pushed={ok}', flush=True)
    for i in frames: os.remove(os.path.join(WORK, f'f_{i:04d}.png'))
    last = time.time() - t0
if all(os.path.exists(os.path.join(SEG, f'c_{c:03d}.mp4')) for c in mine) and helpers() is None: print('ALL DONE', flush=True)
