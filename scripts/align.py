#!/usr/bin/env python3
"""Sentence & word-level timings from a voiceover:
  python3 scripts/align.py vo.mp3 script.txt [--out timing.json] [--srt captions.srt] [--asr]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from techcm.timing import main, Timing
from techcm.captions import export_srt

main()
if "--srt" in sys.argv:
    out_timing = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "timing.json"
    srt_path = sys.argv[sys.argv.index("--srt") + 1]
    t = Timing.load(out_timing)
    export_srt(t.words, srt_path)
    print(f"SRT exported -> {srt_path}")
