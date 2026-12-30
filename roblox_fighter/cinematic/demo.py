"""The 10 s showcase: one decisive moment of each system, cut together from the director's shots.
  python3 demo.py list      print the --frames spec for render.py
  python3 demo.py video     composite order -> demo_10s.mp4 (with sound if audio.py has run)
  OUT=out_vert python3 demo.py video   same for a 1080x1920 render -> demo_10s_vertical.mp4"""
import os, sys, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, os.environ.get('OUT', 'out_demo'))
# (shot id, shot name, first frame, number of frames, sound)
CUTS = [('02', '02_mirada', 34, 16, 'charge'), ('05', '05_explosion_de_poder', 4, 36, 'roar'), ('06', '06_carrera_y_dash', 36, 18, 'dash'),
        ('07', '07_combinacion', 44, 22, 'hits'), ('08', '08_puno_electrico', 18, 26, 'electric'), ('09', '09_defensa', 42, 18, 'barrier'),
        ('11', '11_vuelo', 28, 20, 'flight'), ('15', '15_gran_esfera', 32, 12, 'charge'), ('15', '15_gran_esfera', 90, 16, 'boom'),
        ('17', '17_puerta_solar', 52, 10, 'charge'), ('17', '17_puerta_solar', 76, 26, 'beam'), ('16', '16_impacto_meteoro', 20, 24, 'boom')]
def frames(): return [(sid, name, i) for sid, name, a, n, _ in CUTS for i in range(a, a + n)]
if __name__ == '__main__':
    if sys.argv[1] == 'list': print(','.join(f'{s}:{i}' for s, _, i in frames()))
    else:
        seq = os.path.join(OUT, 'seq'); shutil.rmtree(seq, ignore_errors=True); os.makedirs(seq)
        for k, (_, name, i) in enumerate(frames()): shutil.copy(os.path.join(OUT, 'png', f'{name}_{i:04d}.png'), os.path.join(seq, f'{k:04d}.png'))
        cmd = ['ffmpeg', '-y', '-v', 'error', '-framerate', '24', '-i', os.path.join(seq, '%04d.png')]
        wav = os.path.join(HERE, 'out_demo', 'demo.wav')
        if os.path.exists(wav): cmd += ['-i', wav, '-c:a', 'aac', '-b:a', '192k', '-shortest']
        vert = os.environ.get('OUT') == 'out_vert'
        cmd += ['-vf', 'scale=1080:1920:flags=lanczos,unsharp=5:5:0.3' if vert else 'scale=1280:720:flags=lanczos,unsharp=5:5:0.5', '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', os.path.join(HERE, 'demo_10s_vertical.mp4' if vert else 'demo_10s.mp4')]
        subprocess.run(cmd, check=True); print('video ok', len(frames()) / 24, 's')
