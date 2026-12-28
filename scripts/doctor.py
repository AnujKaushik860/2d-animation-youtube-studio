#!/usr/bin/env python3
"""Check this machine can render TechCM Studio films (16:9 1080p/4K & 9:16 Shorts) and generate TTS voiceovers.
Run once before the first render:  python3 scripts/doctor.py"""
import importlib.util, os, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ok = True


def have(mod):
    return importlib.util.find_spec(mod) is not None


def pip(pkg):
    for extra in ([], ["--user"], ["--break-system-packages"]):
        try:
            if subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--retries", "0", "--timeout", "8", *extra, pkg], capture_output=True, timeout=60).returncode == 0:
                return True
        except Exception:
            pass
    return False


print("TechCM Creative Studio doctor")
print(f"  python   {sys.version.split()[0]}   cores {os.cpu_count()}")
for mod, pkg, need in (("numpy", "numpy", True), ("cairo", "pycairo", True)):
    if not have(mod):
        print(f"  {mod:8s} missing, trying: pip install {pkg}")
        pip(pkg)
        importlib.invalidate_caches()
    good = have(mod)
    ok &= good or not need
    print(f"  {mod:8s} {'OK' if good else 'MISSING  <- required'}")

ff = shutil.which("ffmpeg")
if not ff and have("imageio_ffmpeg"):
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
print(f"  ffmpeg   {'OK ' + ff if ff else 'MISSING  <- required'}")
ok &= bool(ff)

print(f"  edge_tts {'OK (free neural TTS + word sync)' if have('edge_tts') else 'no (install edge-tts for free neural TTS)'}")
print(f"  espeak   {'OK (offline TTS fallback)' if (shutil.which('espeak-ng') or shutil.which('espeak')) else 'no'}")
print(f"  openai   {'OK (SDK ready)' if have('openai') else 'no'}  | OPENAI_API_KEY {'set' if os.environ.get('OPENAI_API_KEY') else 'not set'}")
for mod, why in (("PIL", "optional"), ("gi", "optional: Devanagari on-screen text via Pango")):
    print(f"  {mod:8s} {'yes' if have(mod) else 'no'}   ({why})")

if not ok:
    print("\nNOT READY. Needs python3 + numpy + pycairo + ffmpeg.")
    sys.exit(1)

from techcm import *  # noqa: E402
from techcm.film import Film  # noqa: E402

s, c = layer(900, 420, alpha=False)
src(c, "#081B29")
c.paint()
for i, (role, fam) in enumerate(FONTS.items()):
    text(c, f"{role}: TechCM Studio 1453", 30, 44 + i * 42, 32, "#ffffff", role)
out = Path.cwd() / "doctor_fonts.png"
s.write_to_png(str(out))
if shutil.which("fc-list"):
    fams = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout
    missing = [f"{r} ({f})" for r, f in FONTS.items() if f not in fams]
    print(f"  fonts    {'all 9 bundled fonts registered' if not missing else 'fallback used for: ' + ', '.join(missing)}   (proof: {out})")

f = Film(dur=1, workdir=Path.cwd(), finish="water")
f.scene(0, 1, lambda ctx, t, S: (src(ctx, "#134B5E"), ctx.paint(), hand_circle(ctx, 960, 540, 300, 200, "#F5C242", 8, S.u)))
t0 = time.time()
[f.frame(i) for i in range(6)]
per = (time.time() - t0) / 6
jobs = max(1, min(os.cpu_count() or 2, 8))
print(f"  presets  {', '.join(sorted(PRESETS))}")
print(f"  speed    ~{per * 1000:.0f} ms/frame simple; plan 0.08-0.25s/frame/core for full scenes")
for mins in (1, 3, 6):
    lo, hi = mins * 1800 * 0.08 / jobs / 60, mins * 1800 * 0.25 / jobs / 60
    print(f"           {mins} min @1080p30 ({mins * 1800} frames) -> ~{lo:.1f}-{hi:.1f} min with {jobs} job(s)")
print("\nREADY. Render with:  python3 <film>.py all --out final.mp4 [--preset yt-1080p|yt-4k|shorts-1080p]")
