"""NATIVE 9:16 VERTICAL SHORTS / REELS example (1080x1920) - combines Stickman + Motion + Pop Captions.
Run:
  python3 shorts_vertical_demo.py storyboard
  python3 shorts_vertical_demo.py stills 1.2,4.5,8.0 --safe-guide
  python3 shorts_vertical_demo.py all --out shorts_demo.mp4
"""
import math, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))
from techcm import *
from techcm import motion as mt, stick as st
from techcm.tts_engine import synthesize

SCRIPT = (
    "Stop scrolling! Most stickman shorts look stiff because their feet slide. "
    "Lock every footstep to the ground, add dusk rim lighting, and pop captions word by word. "
    "Suddenly a simple 2D short feels like cinema!"
)

WORK = Path(__file__).resolve().parent / "_shorts_demo_work"
WORK.mkdir(exist_ok=True)
VO = WORK / "voice.mp3"
TIMING = WORK / "timing.json"
if not TIMING.exists() or not VO.exists():
    synthesize(SCRIPT, out_audio=VO, out_timing=TIMING, voice="en-male", rate="+4%")

T = Timing.load(TIMING)
DUR = T.duration + 0.8

film = Film(dur=DUR, finish="stick", preset="shorts-1080p", fade_in=0.25, fade_out=0.5, workdir=WORK)
film.voice(VO)
film.captions(T, style="pop", accent="#F5C242", y_frac=0.69)
film.bed("lofi", 0, DUR, 0.5)

t0, t1, t2, t3 = T[0].start, T[1].start, T[2].start, T[3].start
GY = 1140


@film.scene(0, t2, name="hook walk")
def s_hook(ctx, t, S):
    cam = Cam([(0, 540, 920, 1.0, 0), (S.dur, 560, 940, 1.12, 0, "io")], hand=5)
    cam.apply(ctx, t)
    st.street(ctx, S.T, "dusk", ground=GY - 90)
    w = st.walk(t, 0.1, max(1.2, S.dur - 0.3), 180, 680, steps=6)
    def char_fn(c):
        st.person(c, w["x"], GY, 1.25, S.T, "hero", 1, "shock" if t < t1 else "happy", hands=dict(r="point"), walk=w if w["moving"] else None, talk=True, rim="#FFD49A")
    st.reflect(ctx, char_fn, GY + 8, 0.22)
    char_fn(ctx)
    ctx.identity_matrix()
    mt.kinetic_title(ctx, ["STOP SLIDING", "FEET!"], t, y=320, size=86, accent="#F5C242", underline_line=1)


@film.scene(t2, t3, name="rim + blueprint", trans="whip_up", td=0.38)
def s_tech(ctx, t, S):
    cam = Cam([(0, 540, 960, 1.0, 0), (S.dur, 540, 940, 1.09, 0, "io")], hand=3)
    cam.apply(ctx, t)
    mt.backdrop(ctx, S.T, "dark", accent="#38BDF8")
    Particles("embers", count=32, seed=9).draw(ctx, S.T)
    mt.callout_card(ctx, 90, 260, 900, 310, "STEP 01", "PLANTED FOOT IK", "Two-bone inverse kinematics anchors every stride cleanly to the pavement.", seg(t, 0.05, 0.85), accent="#38BDF8", icon="bolt")
    mt.callout_card(ctx, 90, 620, 900, 310, "STEP 02", "WORD-SYNCED CAPTIONS", "Exact neural WordBoundary timestamps pop every spoken keyword in the safe zone.", seg(t, 0.55, 1.65), accent="#F5C242", icon="chart")


@film.scene(t3, DUR, name="cinema payoff", trans="zoom_in", td=0.38)
def s_payoff(ctx, t, S):
    cam = Cam([(0, 540, 920, 1.05, 0), (S.dur, 540, 940, 1.18, 0, "out")], hand=4).trauma(0.15, 0.7, 0.5)
    cam.apply(ctx, t)
    st.park(ctx, S.T, "dawn", ground=GY - 90)
    st.person(ctx, 540, GY, 1.35, S.T, "hero", 1, "laugh", hands=dict(r=(98, -76), l="hip"), talk=True, rim="#FFE2B0")
    ctx.identity_matrix()
    shockwave(ctx, 540, GY - 220, t, 0.12, rmax=420, c="#F5C242")
    Particles("confetti", count=65, seed=14).draw(ctx, S.T, t0=t3 + 0.1)


film.cue(0.05, "bass_hit")
film.cue(t2 - 0.04, "swipe")
film.cue(t2 + 0.6, "notify")
film.cue(t3 - 0.04, "level_up")

if __name__ == "__main__":
    film.run()
