#!/usr/bin/env python3
"""Built-in TTS generator -> voice.mp3 + word-synced timing.json (+ optional .srt).

Usage:
  python3 scripts/tts.py script.txt [--out voice.mp3] [--timing timing.json] [--srt captions.srt]
                         [--voice hinglish-male|hinglish-female|hindi-male|hindi-female|en-male|en-female|uk-male|doc-deep|<voice-id>]
                         [--backend auto|edge|openai|espeak] [--rate +0%] [--pitch +0Hz]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from techcm.tts_engine import synthesize, VOICE_PRESETS
from techcm.timing import Timing
from techcm.captions import export_srt

args = sys.argv[1:]
if not args or args[0] in ("-h", "--help"):
    print(__doc__)
    print("Voice presets:", ", ".join(sorted(VOICE_PRESETS)))
    sys.exit(0)

if args[0] == "--list-voices":
    for k, (b, v) in sorted(VOICE_PRESETS.items()):
        print(f"  {k:18s} -> {b:6s} : {v}")
    sys.exit(0)

opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
script_path = Path(args[0])
text = script_path.read_text(encoding="utf-8") if script_path.exists() else args[0]
out_audio = opt("--out", "voice.mp3")
out_timing = opt("--timing", "timing.json")

res = synthesize(
    text,
    out_audio=out_audio,
    out_timing=out_timing,
    voice=opt("--voice", "hinglish-male"),
    backend=opt("--backend", "auto"),
    rate=opt("--rate", "+0%"),
    pitch=opt("--pitch", "+0Hz"),
    instructions=opt("--instructions"),
)
print(
    f"TTS OK [{res['backend']}:{res['voice']}] -> {res['audio']} "
    f"({res['duration']}s, {res['sentences']} sentences, {res['words']} words) | {res['timing']}"
)
srt = opt("--srt")
if srt and res["timing"]:
    export_srt(Timing.load(res["timing"]).words, srt)
    print(f"SRT exported -> {srt}")
