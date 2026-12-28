"""STYLE 5 worked example - MOTION GRAPHICS (16:9 YouTube Explainer with built-in TTS & word-synced captions).
Run:
  python3 motion_youtube_demo.py storyboard
  python3 motion_youtube_demo.py all --out motion_youtube.mp4
  python3 motion_youtube_demo.py all --preset yt-4k --out motion_youtube_4k.mp4
  python3 motion_youtube_demo.py all --preset shorts-1080p --reframe cover --out motion_reframed_short.mp4
"""
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))
from techcm import *
from techcm import motion as mt
from techcm.tts_engine import synthesize

SCRIPT = (
    "One tiny algorithm changed how every creator edits YouTube videos. "
    "Watch time jumped by sixty four percent when visuals moved on every beat. "
    "Compare static slides against kinetic charts, animated counters, and synced captions. "
    "And with one studio pipeline, you export 1080p, 4K, and vertical Shorts automatically."
)

WORK = Path(__file__).resolve().parent / "_motion_demo_work"
WORK.mkdir(exist_ok=True)
VO = WORK / "voice.mp3"
TIMING = WORK / "timing.json"
if not TIMING.exists() or not VO.exists():
    synthesize(SCRIPT, out_audio=VO, out_timing=TIMING, voice="en-male")

T = Timing.load(TIMING)
DUR = T.duration + 1.0

film = Film(dur=DUR, finish="motion", preset="yt-1080p", fade_in=0.35, fade_out=0.6, workdir=WORK)
film.voice(VO)
film.captions(T, style="karaoke", accent="#F5C242")
film.bed("tech", 0, DUR, 0.45)

t0, t1, t2, t3 = T[0].start, T[1].start, T[2].start, T[3].start


@film.scene(0, t1, name="hook title")
def s_hook(ctx, t, S):
    cam = Cam.ken_burns(t1, z0=1.0, z1=1.10, hand=3.5)
    cam.apply(ctx, t)
    mt.backdrop(ctx, S.T, "dark", accent="#38BDF8")
    mt.kinetic_title(
        ctx,
        ["ONE CODE ENGINE.", "ZERO TIMELINE PAIN."],
        t,
        t0=0.1,
        accent="#F5C242",
        sub="2D MOTION GRAPHICS FOR YOUTUBE",
        underline_line=1,
    )
    ctx.identity_matrix()
    mt.lower_third(ctx, "TECHCM STUDIO", "STYLE 05 / MOTION EXPLAINER", t, t0=0.45, dur=max(1.5, t1 - 0.5), accent="#38BDF8")


@film.scene(t1, t2, name="growth chart", trans="whip", td=0.42)
def s_chart(ctx, t, S):
    cam = Cam([(0, 960, 540, 1.0, 0), (S.dur, 980, 530, 1.08, 0, "io")], hand=2.5)
    cam.apply(ctx, t)
    mt.backdrop(ctx, S.T, "slate", accent="#00E5FF")
    mt.line_chart(
        ctx,
        120,
        160,
        1060,
        680,
        [18, 24, 31, 44, 58, 76, 94],
        u=seg(t, 0.15, S.dur * 0.72),
        labels=["W1", "W2", "W3", "W4", "W5", "W6", "W7"],
        title="AUDIENCE RETENTION (%)",
        accent="#00E5FF",
        fmt="{:.0f}%",
    )
    mt.stat_card(
        ctx,
        1240,
        160,
        560,
        320,
        "WATCH TIME LIFT",
        0,
        64,
        u=seg(t, 0.35, S.dur * 0.78),
        fmt="+{:.0f}%",
        unit="VERIFIED METRIC",
        accent="#F5C242",
        delta="TOP 5%",
    )
    mt.progress_ring(ctx, 1520, 680, 120, 0.88, "SYNC ACCURACY", u=seg(t, 0.5, S.dur * 0.85), accent="#3FA7A0")


@film.scene(t2, t3, name="comparison", trans="ink_wipe", td=0.48)
def s_compare(ctx, t, S):
    mt.backdrop(ctx, S.T, "dark", accent="#3FA7A0")
    mt.comparison_split(
        ctx,
        "STATIC SLIDESHOW",
        ["Frozen frames lose viewers", "Manual keyframing takes hours", "Fixed 16:9 only"],
        "CODE MOTION STUDIO",
        ["60fps vector curves & springs", "Exact word-synced captions", "One-click 4K & 9:16 Shorts"],
        u=seg(t, 0.1, S.dur * 0.82),
    )


@film.scene(t3, DUR, name="export payoff", trans="zoom_in", td=0.45)
def s_payoff(ctx, t, S):
    cam = Cam([(0, 960, 540, 1.0, 0), (S.dur, 960, 540, 1.12, 0, "out")], hand=2.0).trauma(0.12, 0.6, 0.45)
    cam.apply(ctx, t)
    mt.backdrop(ctx, S.T, "emerald", accent="#3FA7A0")
    mt.bar_chart(
        ctx,
        180,
        150,
        1560,
        640,
        [("720p HD", 720, "#94A3B8"), ("1080p YT", 1080, "#38BDF8"), ("Shorts 9:16", 1920, "#F5C242"), ("4K UHD", 2160, "#3FA7A0")],
        u=seg(t, 0.1, S.dur * 0.72),
        title="MULTI-FORMAT OUTPUT RESOLUTION (PX)",
        fmt="{:.0f}px",
    )
    ctx.identity_matrix()
    Particles("confetti", count=75, seed=7).draw(ctx, S.T, t0=t3 + 0.35)


film.cue(0.1, "bass_hit", weight=0.7)
film.cue(T.at("sixty four") - 0.15, "level_up")
film.cue(t1 - 0.05, "swipe")
film.cue(t2 - 0.05, "ink", dur=0.5)
film.cue(t3 - 0.05, "whoosh")
film.cue(t3 + 0.3, "sparkle")

if __name__ == "__main__":
    film.run()
