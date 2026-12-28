#!/usr/bin/env python3
"""Start a new film from a worked example.
  python3 scripts/new_film.py <water|documentary|stickman|empire|motion|shorts> <folder> [--preset yt-1080p|yt-4k|shorts-1080p]
Creates <folder>/film.py wired to this skill."""
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
MAP = {
    "water": "water_demo.py",
    "documentary": "documentary_demo.py",
    "stickman": "stickman_demo.py",
    "empire": "empire_demo.py",
    "motion": "motion_youtube_demo.py",
    "shorts": "shorts_vertical_demo.py",
}
args = sys.argv[1:]
if len(args) < 2 or args[0] not in MAP:
    sys.exit(__doc__)
style, folder = args[0], Path(args[1])
folder.mkdir(parents=True, exist_ok=True)
preset = args[args.index("--preset") + 1] if "--preset" in args else None
src = (SKILL / "examples" / MAP[style]).read_text(encoding="utf-8").splitlines()
out_lines = []
for l in src:
    if l.startswith("SKILL = "):
        out_lines.append(f'SKILL = Path(r"{SKILL}")')
    elif preset and l.startswith("film = Film(") and "preset=" not in l:
        out_lines.append(l[:-1] + f', preset="{preset}")')
    else:
        out_lines.append(l)
(folder / "film.py").write_text("\n".join(out_lines) + "\n", encoding="utf-8")
print(f"created {folder / 'film.py'} from {MAP[style]}. Next: python3 {folder / 'film.py'} storyboard")
