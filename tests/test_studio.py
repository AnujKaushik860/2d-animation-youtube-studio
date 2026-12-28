"""Automated verification suite for TechCM Creative Studio."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from techcm import core as C, audio as A, captions as CAP, motion as MT, stick as ST, water as WT, board as BD, empire as EM, timing as TM
from techcm.film import Film


class TestStudio(unittest.TestCase):
    def tearDown(self):
        C.set_preset("yt-1080p")

    def test_presets_and_4k_vector_scaling(self):
        for name, (ew, eh, efps) in C.PRESETS.items():
            C.set_preset(name)
            self.assertEqual((C.OUT_W, C.OUT_H, C.FPS), (ew, eh, efps))

        C.set_preset("yt-4k")
        self.assertEqual((C.W, C.H, C.OUT_W, C.OUT_H), (1920, 1080, 3840, 2160))
        f = Film(dur=1.0, finish="motion", preset="yt-4k")
        f.scene(0, 1.0, lambda ctx, t, S: (MT.backdrop(ctx, t), ctx.identity_matrix(), MT.kinetic_title(ctx, ["4K TEST"], t)))
        surf = f.frame(5)
        self.assertEqual((surf.get_width(), surf.get_height()), (3840, 2160))

    def test_vertical_native_and_reframe(self):
        C.set_preset("shorts-1080p")
        self.assertTrue(C.is_vertical())
        x0, y0, x1, y1 = C.safe_rect()
        self.assertLess(y1, 1600)

        f = Film(dur=1.0, finish="stick", preset="shorts-1080p")
        f.scene(0, 1.0, lambda ctx, t, S: (ST.street(ctx, t, "dusk"), ST.person(ctx, 540, 1100, 1.1, t, "hero")))
        s = f.frame(4)
        self.assertEqual((s.get_width(), s.get_height()), (1080, 1920))

        # Test 16:9 -> 9:16 cover and fit reframing
        for mode in ("cover", "fit"):
            f2 = Film(dur=1.0, finish="water", preset="yt-1080p")
            f2.scene(0, 1.0, lambda ctx, t, S: (WT.ocean(ctx, t, 190), WT.creature(ctx, "shark", 960, 540, 1.0, t)))
            f2.apply_preset("shorts-1080p", reframe=mode)
            s2 = f2.frame(3)
            self.assertEqual((s2.get_width(), s2.get_height()), (1080, 1920))

    def test_all_transitions_and_particles(self):
        C.set_preset("yt-720p")
        trans_list = [
            "cut", "fade", "dip", "white", "whip", "whipr", "whip_up", "whip_down",
            "push", "slide_up", "slide_down", "wipe", "ink_wipe", "iris",
            "zoom", "zoom_in", "zoom_out", "glitch", "split",
        ]
        f = Film(dur=len(trans_list) * 1.0, finish="clean", preset="yt-720p")
        for i, tr in enumerate(trans_list):
            f.scene(i * 1.0, (i + 1) * 1.0, lambda ctx, t, S, idx=i: (
                C.src(ctx, "#102030" if idx % 2 else "#301020"),
                ctx.paint(),
                C.Particles("dust", count=15, seed=idx + 1).draw(ctx, t),
            ), name=tr, trans=tr, td=0.5)
        for i in range(1, len(trans_list)):
            fi = int((i + 0.25) * C.FPS)
            s = f.frame(fi)
            self.assertEqual((s.get_width(), s.get_height()), (1280, 720))

        surf, ctx = C.layer(640, 360)
        for kind in ("dust", "snow", "embers", "sparks", "rain", "confetti", "bubbles", "speedlines", "stars"):
            C.Particles(kind, count=12, seed=2).draw(ctx, 0.5, t0=0.0)

    def test_captions_srt_and_timing_words(self):
        data = {
            "duration": 3.0,
            "sentences": [
                {"i": 0, "text": "Hello world test!", "start": 0.1, "end": 1.5, "pause_after": 0.2},
                {"i": 1, "text": "Second beat drops now.", "start": 1.7, "end": 2.9, "pause_after": 0.1},
            ],
            "words": [
                {"w": "Hello", "s": 0.10, "e": 0.45, "i": 0},
                {"w": "world", "s": 0.46, "e": 0.85, "i": 0},
                {"w": "test!", "s": 0.86, "e": 1.30, "i": 0},
                {"w": "Second", "s": 1.70, "e": 2.05, "i": 1},
                {"w": "beat", "s": 2.06, "e": 2.35, "i": 1},
                {"w": "drops", "s": 2.36, "e": 2.62, "i": 1},
                {"w": "now.", "s": 2.63, "e": 2.88, "i": 1},
            ],
        }
        T = TM.Timing(data)
        self.assertAlmostEqual(T.at("beat"), 2.06, places=2)
        self.assertEqual(T.word_at(0.5)["w"], "world")
        with tempfile.TemporaryDirectory() as td:
            srt = Path(td) / "out.srt"
            CAP.export_srt(T.words, srt)
            self.assertIn("00:00:00,100 -->", srt.read_text())

        C.set_preset("yt-1080p")
        for st_name in ("pop", "karaoke", "pill", "minimal"):
            cap = CAP.Captions(T, style=st_name)
            _, ctx = C.layer(1920, 1080)
            cap.draw(ctx, 0.55)

    def test_audio_sfx_beds_and_ducking(self):
        m = A.Mix(4.0)
        for bed in ("lofi", "synthwave", "tech", "mystery", "cinematic", "underwater"):
            m.bed(bed, 0.0, 2.0, 0.4)
        for rname in ("sub_drop", "swipe", "sparkle", "chime", "notify", "camera", "vinyl", "bass_hit", "type_hit", "rewind", "level_up"):
            m.play(rname, 0.5, gain=0.4)
        # Synthesize synthetic voice array to verify sidechain ducking
        import numpy as np
        m.vo = np.zeros(m.n)
        m.vo[A.SR:2 * A.SR] = 0.7 * np.sin(np.linspace(0, 440 * 6.28, A.SR))
        master = m.master()
        self.assertEqual(master.shape, (m.n, 2))
        self.assertIn("voice yes", m.report())

    def test_tts_and_thumbnail(self):
        from techcm.tts_engine import synthesize
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            res = synthesize("Testing one two three.", out_audio=td / "vo.mp3", out_timing=td / "timing.json", voice="en-male")
            self.assertTrue((td / "vo.mp3").exists())
            self.assertGreater(res["words"], 0)
            C.set_preset("yt-1080p")
            f = Film(dur=1.0, finish="motion", workdir=td, preset="yt-1080p")
            f.scene(0, 1.0, lambda ctx, t, S: MT.backdrop(ctx, t))
            tp = f.thumbnail(t=0.5, title="BIG TEST TITLE", sub="SUBTITLE")
            self.assertTrue(tp.exists())


if __name__ == "__main__":
    unittest.main()
