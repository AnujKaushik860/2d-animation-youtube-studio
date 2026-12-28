"""Film: scenes on a timeline -> stills, storyboard, chunked parallel render, thumbnails, animated captions,
sound mix, dual 16:9 / 9:16 presets and final MP4.

Commands:
  python film.py stills 2,5.5,9 [--preset shorts-1080p] [--safe-guide]  -> stills/*.png + sheet.png
  python film.py storyboard [--preset ...]                                -> storyboard.png + scene table
  python film.py thumb [--time 4.0] [--title "..."] [--out thumbnail.png] -> 1280x720 YouTube thumbnail
  python film.py render [--jobs N] [--chunk 8] [--redo 12-20] [--fresh] [--crf 22] [--preset ...] [--fps 60]
  python film.py audio                                                    -> audio.wav
  python film.py all [--out x.mp4] [--preset yt-1080p|yt-4k|shorts-1080p] [--reframe native|cover|fit] [--captions pop|karaoke|pill|minimal|off]
"""
import math, os, shutil, subprocess, sys, time
from multiprocessing import get_context
from pathlib import Path

from . import core as C
from .core import cairo


def ffmpeg():
    f = shutil.which("ffmpeg")
    if f:
        return f
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        sys.exit("ffmpeg not found")


class Scene:
    def __init__(self, t0, t1, fn, name, trans, td, focus_x=0.5):
        self.t0, self.t1, self.fn, self.name, self.trans, self.td = t0, t1, fn, name, trans, td
        self.focus_x = focus_x
        self.dur = t1 - t0
        self.u = 0.0
        self.T = 0.0
        self.fi = 0


class Film:
    def __init__(self, dur=None, fps=None, finish="clean", bg="#000000", fade_in=0.4, fade_out=0.6,
                 workdir=None, preset=None, stage=None, reframe="native", focus_x=0.5):
        if preset:
            C.set_preset(preset, native=(reframe == "native"), stage=stage, fps=fps)
        elif stage is not None:
            C.set_stage(*stage, fps=fps) if hasattr(C, "set_stage") else C.set_preset((stage[0], stage[1], fps or C.FPS))
        elif fps is not None:
            C.FPS = int(fps)

        self.fps = int(fps) if fps is not None else C.FPS
        self.bg, self.fade_in, self.fade_out = bg, fade_in, fade_out
        self.finish = dict(C.FINISH[finish]) if isinstance(finish, str) else dict(finish)
        self.scenes, self.overlays, self.cues, self.beds, self.voice_file = [], [], [], [], None
        self._dur = dur
        self.music = None
        self.voice_at = 0.0
        self.voice_gain = 0.0
        self.crf = 22
        self.reframe = reframe
        self.focus_x = focus_x
        self.caption_renderer = None
        self.safe_guide = False
        self.duck_amb = 0.68
        self.duck_fx = 0.30
        self.dir = Path(workdir or Path(sys.argv[0]).resolve().parent)

    def apply_preset(self, preset, reframe=None, fps=None):
        """Switch export resolution / aspect ratio / FPS at runtime (e.g. from CLI)."""
        if reframe:
            self.reframe = reframe
        if self.reframe in ("cover", "fit"):
            C.set_preset(preset, native=False, stage=(C.W, C.H), fps=fps or self.fps)
        else:
            C.set_preset(preset, native=True, fps=fps or self.fps)
        self.fps = C.FPS
        return self

    # ---- building
    def scene(self, t0, t1, fn=None, name=None, trans="cut", td=0.5, focus_x=0.5):
        """Add a scene. fn(ctx, t, S): t = seconds since scene began, S.u = 0..1, S.T = film time.
        trans: cut | fade | dip | white | whip | whipr | whip_up | whip_down | push | slide_up | slide_down |
               wipe | ink_wipe | iris | zoom | zoom_in | zoom_out | glitch | split
        """
        def add(f):
            self.scenes.append(Scene(t0, t1, f, name or f.__name__, trans, td, focus_x=focus_x))
            self.scenes.sort(key=lambda s: s.t0)
            return f
        return add(fn) if fn else add

    def overlay(self, fn):
        """fn(ctx, T, fi) drawn over every frame before the finish."""
        self.overlays.append(fn)
        return fn

    def captions(self, source, style="pop", **kw):
        """Attach word-synced animated captions (pop | karaoke | pill | minimal | off)."""
        from .captions import Captions
        if style == "off":
            self.caption_renderer = None
            return self
        self.caption_renderer = Captions(source, style=style, **kw)
        return self

    def export_srt(self, source, out="captions.srt"):
        from .captions import export_srt
        import json
        if isinstance(source, (str, Path)):
            words = json.loads(Path(source).read_text(encoding="utf-8")).get("words") or []
        elif hasattr(source, "words"):
            words = source.words
        else:
            words = list(source)
        return export_srt(words, self.dir / out)

    def cue(self, t, name, **kw):
        """Sound effect on the picture's clock."""
        self.cues.append((t, name, kw))
        return self

    def bed(self, name, t0=0.0, t1=None, gain=1.0, **kw):
        """Ambience or music bed between t0 and t1."""
        self.beds.append((name, t0, t1, gain, kw))
        return self

    def voice(self, path, at=0.0, gain_db=0.0):
        self.voice_file, self.voice_at, self.voice_gain = str(path), at, gain_db
        return self

    def music_file(self, path, t0=0.0, gain=0.25, loop=True, fade_in=1.2, fade_out=2.0, t1=None):
        """A music track uploaded by the user, auto-looped & crossfaded under speech."""
        self.music = (str(path), t0, gain, loop, fade_in, fade_out, t1)
        return self

    @property
    def dur(self):
        return self._dur if self._dur else max(s.t1 for s in self.scenes)

    @property
    def frames(self):
        return int(round(self.dur * self.fps))

    # ---- drawing one frame
    def _draw_scene(self, ctx, s, T, fi):
        s.T, s.fi = T, fi
        lt = T - s.t0
        s.u = C.clamp(lt / s.dur) if s.dur else 0
        ctx.save()
        s.fn(ctx, lt, s)
        ctx.restore()

    def _make_ctx(self, surf):
        ow, oh = surf.get_width(), surf.get_height()
        raw = cairo.Context(surf)
        if ow == C.W and oh == C.H:
            return raw
        return C.ScaledContext(raw, ow / C.W, oh / C.H)

    def _render_stage_surface(self, s, idx, T, fi, w, h):
        surf, raw_ctx = C.layer(w, h, alpha=False)
        ctx = self._make_ctx(surf)
        C.src(ctx, self.bg)
        ctx.paint()
        lt = T - s.t0
        if idx > 0 and s.trans != "cut" and lt < s.td:
            p = self.scenes[idx - 1]
            u = lt / s.td
            a_s, _ = C.layer(w, h, alpha=False)
            ac = self._make_ctx(a_s)
            C.src(ac, self.bg)
            ac.paint()
            self._draw_scene(ac, s, T, fi)

            b_s, _ = C.layer(w, h, alpha=False)
            bc = self._make_ctx(b_s)
            C.src(bc, self.bg)
            bc.paint()
            self._draw_scene(bc, p, T, fi)
            self._transition(ctx, s.trans, u, b_s, a_s, fi)
        else:
            self._draw_scene(ctx, s, T, fi)

        for o in self.overlays:
            ctx.save()
            o(ctx, T, fi)
            ctx.restore()
        return surf, ctx

    def frame(self, fi):
        T = fi / self.fps
        idx = max((i for i, s in enumerate(self.scenes) if s.t0 <= T), default=0)
        s = self.scenes[idx]
        ow, oh = C.OUT_W, C.OUT_H

        if self.reframe in ("cover", "fit") and (ow != C.W or oh != C.H) and abs(ow / oh - C.W / C.H) > 0.05:
            # Render at logical stage resolution, then smart-reframe into target aspect (e.g., 16:9 -> 9:16 Shorts)
            stage_s, _ = self._render_stage_surface(s, idx, T, fi, C.W, C.H)
            surf, raw = C.layer(ow, oh, alpha=False)
            C.src(raw, self.bg)
            raw.paint()
            if self.reframe == "fit":
                # Blurred darkened backdrop + crisp centered frame
                bg_scale = max(ow / C.W, oh / C.H)
                bx = (ow - C.W * bg_scale) / 2
                by = (oh - C.H * bg_scale) / 2
                C.paint(raw, stage_s, bx, by, a=0.45, scale=bg_scale)
                C.flash(raw, 0.45, "#05070B")
                fg_scale = min(ow / C.W, oh / C.H)
                fx = (ow - C.W * fg_scale) / 2
                fy = (oh - C.H * fg_scale) / 2
                C.paint(raw, stage_s, fx, fy, a=1.0, scale=fg_scale)
            else:
                fx_norm = s.focus_x(T - s.t0) if callable(s.focus_x) else s.focus_x
                sc = max(ow / C.W, oh / C.H)
                ox = -(C.W * sc - ow) * C.clamp(fx_norm)
                oy = -(C.H * sc - oh) * 0.5
                C.paint(raw, stage_s, ox, oy, a=1.0, scale=sc)
            ctx = C.ScaledContext(raw, ow / ow, oh / oh)
            # Draw captions cleanly in output coordinates
            old_w, old_h = C.W, C.H
            C.W, C.H = ow, oh
            try:
                if self.caption_renderer:
                    ctx.save()
                    self.caption_renderer.draw(ctx, T)
                    ctx.restore()
                if self.safe_guide:
                    C.safe_guide(ctx)
                self._apply_finish(ctx, surf, T, fi)
            finally:
                C.W, C.H = old_w, old_h
            return surf

        surf, ctx = self._render_stage_surface(s, idx, T, fi, ow, oh)
        if self.caption_renderer:
            ctx.save()
            ctx.identity_matrix()
            self.caption_renderer.draw(ctx, T)
            ctx.restore()
        if self.safe_guide:
            ctx.save()
            ctx.identity_matrix()
            C.safe_guide(ctx)
            ctx.restore()
        self._apply_finish(ctx, surf, T, fi)
        return surf

    def _apply_finish(self, ctx, surf, T, fi):
        ctx.save()
        ctx.identity_matrix()
        f = self.finish
        if f.get("bloom"):
            C.bloom(ctx, surf, f["bloom"])
        if f.get("tint"):
            C.grade(ctx, *f["tint"])
        if f.get("vignette"):
            C.vignette(ctx, f["vignette"])
        if f.get("grain"):
            C.grain(ctx, fi, f["grain"])
        if f.get("post"):
            f["post"](ctx, surf, T, fi)
        k = min(
            C.seg(T, 0, self.fade_in) if self.fade_in else 1,
            C.seg(self.dur - T, 0, self.fade_out) if self.fade_out else 1,
        )
        if k < 1:
            C.flash(ctx, 1 - C.smooth(k), "#000000")
        ctx.restore()

    def _transition(self, ctx, kind, u, B, A, fi=0):
        """Composite B -> A in logical stage space (W x H)."""
        e = C.ease_io(u, 3)
        W, H = C.W, C.H
        bw, bh = B.get_width(), B.get_height()
        sx, sy = W / bw, H / bh

        def draw_surf(s, x=0, y=0, a=1.0, sc=1.0):
            ctx.save()
            ctx.translate(x, y)
            ctx.scale(sc * sx, sc * sy)
            ctx.set_source_surface(s, 0, 0)
            ctx.get_source().set_filter(cairo.FILTER_BILINEAR)
            ctx.paint_with_alpha(C.clamp(a))
            ctx.restore()

        if kind == "fade":
            draw_surf(B)
            draw_surf(A, a=C.smooth(u))
        elif kind in ("dip", "white"):
            col = "#000000" if kind == "dip" else "#ffffff"
            draw_surf(B if u < 0.5 else A)
            C.flash(ctx, 1 - abs(2 * u - 1) ** 1.5, col)
        elif kind in ("whip", "whipr", "push"):
            d = -1 if kind == "whipr" else 1
            off = e * W * d
            for k in range(1 if kind == "push" else 5):
                sm = (k - 2) * 26 * math.sin(math.pi * u) if kind != "push" else 0
                al = 1 if k == 0 else 0.32
                draw_surf(B, -off + sm, 0, al)
                draw_surf(A, (W * d) - off + sm, 0, al)
        elif kind in ("whip_up", "whip_down", "slide_up", "slide_down"):
            d = -1 if kind in ("whip_down", "slide_down") else 1
            off = e * H * d
            is_whip = kind.startswith("whip")
            for k in range(5 if is_whip else 1):
                sm = (k - 2) * 28 * math.sin(math.pi * u) if is_whip else 0
                al = 1 if k == 0 else 0.32
                draw_surf(B, 0, -off + sm, al)
                draw_surf(A, 0, (H * d) - off + sm, al)
        elif kind == "wipe":
            draw_surf(B)
            x = -200 + (W + 400) * e
            ctx.save()
            ctx.scale(sx, sy)
            ctx.set_source_surface(A, 0, 0)
            ctx.mask(C.lin((x - 200) / sx, 0, x / sx, 0, [(0, "#000", 1), (1, "#000", 0)]))
            ctx.restore()
        elif kind == "ink_wipe":
            draw_surf(B)
            ctx.save()
            x = -120 + (W + 240) * e
            pts = [(0, 0)]
            for y in range(0, H + 40, 40):
                pts.append((x + C.noise1(y * 0.02, 7) * 90, y))
            pts += [(0, H)]
            C.poly(ctx, pts)
            ctx.clip()
            draw_surf(A)
            ctx.restore()
        elif kind == "split":
            draw_surf(A)
            half = W / 2
            off = half * C.ease_in(u, 2.2)
            for side in (-1, 1):
                ctx.save()
                if side < 0:
                    ctx.rectangle(0, 0, half - off, H)
                else:
                    ctx.rectangle(half + off, 0, half - off, H)
                ctx.clip()
                draw_surf(B, side * (-off), 0)
                ctx.restore()
        elif kind == "iris":
            R = math.hypot(W, H) / 2
            if u < 0.5:
                draw_surf(B)
                r = R * (1 - C.ease_io(u * 2))
            else:
                draw_surf(A)
                r = R * C.ease_io(u * 2 - 1)
            ctx.save()
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
            ctx.rectangle(0, 0, W, H)
            C.ell(ctx, W / 2, H / 2, max(r, 0.5), max(r, 0.5))
            C.fill(ctx, "#000000")
            ctx.restore()
        elif kind in ("zoom", "zoom_in", "zoom_out"):
            z_b = 1 + e * (0.65 if kind == "zoom_in" else -0.25 if kind == "zoom_out" else 0.5)
            z_a = (0.72 + 0.28 * e) if kind != "zoom_out" else (1.35 - 0.35 * e)
            ctx.save()
            ctx.translate(W / 2, H / 2)
            ctx.scale(z_b, z_b)
            ctx.translate(-W / 2, -H / 2)
            draw_surf(B, a=1 - C.smooth(u))
            ctx.restore()
            ctx.save()
            ctx.translate(W / 2, H / 2)
            ctx.scale(z_a, z_a)
            ctx.translate(-W / 2, -H / 2)
            draw_surf(A, a=C.smooth(u))
            ctx.restore()
        elif kind == "glitch":
            base_s = B if u < 0.5 else A
            tmp, tc = C.layer(bw, bh, alpha=False)
            tc.set_source_surface(base_s, 0, 0)
            tc.paint()
            px = int(28 * math.sin(math.pi * u)) + 4
            C.rgb_split(tmp, px=px, slices=6, seed=fi)
            draw_surf(tmp)
        else:
            draw_surf(A)

    # ---- outputs
    def stills(self, times, folder="stills", sheet="sheet.png", cols=3):
        out = self.dir / folder
        out.mkdir(exist_ok=True)
        surfs = []
        for t in times:
            fi = min(self.frames - 1, max(0, int(round(t * self.fps))))
            s = self.frame(fi)
            s.write_to_png(str(out / f"t{t:07.2f}.png"))
            surfs.append((t, s))
        self._sheet(surfs, self.dir / sheet, cols)
        print("sheet:", self.dir / sheet)

    def _sheet(self, surfs, path, cols=3):
        ow, oh = C.OUT_W, C.OUT_H
        cols = min(cols, len(surfs))
        rows = math.ceil(len(surfs) / cols)
        tw = 1920 // cols
        th = int(tw * oh / ow)
        S, c = C.layer(tw * cols, th * rows, alpha=False)
        C.src(c, "#111111")
        c.paint()
        for i, (t, s) in enumerate(surfs):
            x, y = (i % cols) * tw, (i // cols) * th
            c.save()
            c.translate(x, y)
            c.scale(tw / ow, th / oh)
            c.set_source_surface(s, 0, 0)
            c.paint()
            c.restore()
            C.rrect(c, x + 8, y + 8, 175, 34, 6)
            C.fill(c, "#000000", 0.72)
            sc = self._scene_at(t)
            C.text(c, f"{t:.2f}s  {sc.name[:16]}", x + 16, y + 32, 20, "#ffffff", "mono", max_w=158)
        S.write_to_png(str(path))

    def _scene_at(self, T):
        return self.scenes[max((i for i, s in enumerate(self.scenes) if s.t0 <= T), default=0)]

    def storyboard(self):
        self.stills(
            [s.t0 + s.dur * 0.45 for s in self.scenes],
            "storyboard",
            "storyboard.png",
            cols=4 if len(self.scenes) > 9 else 3,
        )
        for i, s in enumerate(self.scenes):
            print(f"{i + 1:>2} | {s.t0:6.2f}-{s.t1:6.2f} | {s.name} | arrives by {s.trans}")

    def thumbnail(self, t=None, title=None, sub=None, out="thumbnail.png", accent="#F5C242"):
        """Generate a crisp 1280x720 YouTube thumbnail from frame t with optional high-contrast title bar."""
        if t is None:
            t = min(self.dur * 0.45, self.scenes[min(1, len(self.scenes) - 1)].t0 + 1.0)
        fi = min(self.frames - 1, max(0, int(round(t * self.fps))))
        saved_cap = self.caption_renderer
        self.caption_renderer = None
        try:
            frame_s = self.frame(fi)
        finally:
            self.caption_renderer = saved_cap
        tw, th = 1280, 720
        S, c = C.layer(tw, th, alpha=False)
        fw, fh = frame_s.get_width(), frame_s.get_height()
        sc = max(tw / fw, th / fh)
        c.save()
        c.translate((tw - fw * sc) / 2, (th - fh * sc) / 2)
        c.scale(sc, sc)
        c.set_source_surface(frame_s, 0, 0)
        c.get_source().set_filter(cairo.FILTER_BILINEAR)
        c.paint()
        c.restore()
        if title:
            c.set_source(C.lin(0, th * 0.45, 0, th, [(0, "#000", 0), (0.6, "#000", 0.55), (1, "#000", 0.88)]))
            c.rectangle(0, th * 0.45, tw, th * 0.55)
            c.fill()
            C.text(
                c,
                title,
                tw / 2,
                th - (125 if sub else 75),
                92,
                "#FFFFFF",
                "display",
                bold=True,
                align="center",
                max_w=tw - 140,
                shadow=("#000000", 0, 8, 0.85),
                outline=("#0B0E14", 10, 1.0),
            )
            if sub:
                C.text(
                    c,
                    sub,
                    tw / 2,
                    th - 54,
                    40,
                    accent,
                    "cond",
                    bold=True,
                    align="center",
                    track=0.08,
                    max_w=tw - 160,
                    shadow=("#000000", 0, 4, 0.8),
                )
        out_p = self._out_path(out)
        S.write_to_png(str(out_p))
        print("thumbnail:", out_p)
        return out_p

    def _out_path(self, p):
        p = Path(p)
        if p.is_absolute():
            res = p
        elif p.parent != Path(".") and not (self.dir / p).parent.exists():
            res = Path.cwd() / p
        else:
            res = self.dir / p
        res.parent.mkdir(parents=True, exist_ok=True)
        return res

    def _render_range(self, a, b, path):
        ow, oh = C.OUT_W, C.OUT_H
        tmp = str(path) + ".tmp.mp4"
        p = subprocess.Popen(
            [
                ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr0",
                "-s", f"{ow}x{oh}", "-r", str(self.fps), "-i", "-",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", str(self.crf),
                "-maxrate", "18M" if ow >= 3840 else "8M",
                "-bufsize", "36M" if ow >= 3840 else "16M",
                "-pix_fmt", "yuv420p", "-g", str(self.fps), tmp,
            ],
            stdin=subprocess.PIPE,
        )
        for fi in range(a, b):
            p.stdin.write(bytes(self.frame(fi).get_data()))
        p.stdin.close()
        if p.wait() == 0:
            os.replace(tmp, path)

    def render(self, out="silent.mp4", jobs=0, chunk=8.0, redo=None, fresh=False, crf=22):
        parts = self.dir / "parts"
        self.crf = crf
        sig = f"{crf}:{C.OUT_W}x{C.OUT_H}@{self.fps}:{self.reframe}"
        if (parts / "sig.txt").exists() and (parts / "sig.txt").read_text() != sig:
            fresh = True
        if fresh and parts.exists():
            shutil.rmtree(parts)
        parts.mkdir(exist_ok=True)
        (parts / "sig.txt").write_text(sig)
        n = self.frames
        step = max(1, int(chunk * self.fps))
        todo, files = [], []
        for a in range(0, n, step):
            b = min(n, a + step)
            f = parts / f"c_{a:06d}_{b:06d}.mp4"
            files.append(f)
            if redo and a / self.fps < redo[1] and b / self.fps > redo[0]:
                f.unlink(missing_ok=True)
            if not f.exists():
                todo.append((a, b, f))
        for f in parts.glob("c_*.mp4"):
            if f not in files:
                f.unlink()
        jobs = jobs or max(1, min(os.cpu_count() or 2, 8, len(todo) or 1))
        t0 = time.time()
        print(f"render: {n} frames ({C.OUT_W}x{C.OUT_H}@{self.fps}fps), {len(todo)}/{len(files)} chunks to do, {jobs} jobs", flush=True)
        if todo:
            ctx = get_context("fork")
            running = []
            for job in todo:
                while len(running) >= jobs:
                    running = [p for p in running if p.is_alive()]
                    time.sleep(0.05)
                p = ctx.Process(target=self._render_range, args=job)
                p.start()
                running.append(p)
            for p in running:
                p.join()
        missing = [f.name for f in files if not f.exists()]
        if missing:
            sys.exit(f"chunks failed: {missing}. Run the same command again to resume.")
        lst = parts / "list.txt"
        lst.write_text("".join(f"file '{f.name}'\n" for f in files))
        out_p = self._out_path(out)
        subprocess.run(
            [ffmpeg(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out_p)],
            check=True,
        )
        print(f"rendered {out_p} in {time.time() - t0:.0f}s", flush=True)

    def audio(self, out="audio.wav"):
        from .audio import Mix
        m = Mix(self.dur, duck_amb=self.duck_amb, duck_fx=self.duck_fx)
        for name, t0, t1, gain, kw in self.beds:
            m.bed(name, t0, self.dur if t1 is None else t1, gain, **kw)
        for t, name, kw in sorted(self.cues, key=lambda c: c[0]):
            m.play(name, t, **kw)
        if self.music:
            path, t0, gain, loop, fi_s, fo_s, t1 = (self.music + (True, 1.2, 2.0, None))[:7] if len(self.music) == 3 else self.music
            p = Path(path)
            m.music_file(p if p.is_absolute() else self.dir / p, t0, gain, loop=loop, fade_in=fi_s, fade_out=fo_s, t1=t1)
        if self.voice_file:
            vp = Path(self.voice_file)
            m.voice(vp if vp.is_absolute() else self.dir / vp, self.voice_at, self.voice_gain)
        out_p = self._out_path(out)
        m.export(out_p)
        print(m.report())
        return out_p

    def mux(self, silent="silent.mp4", audio="audio.wav", out="final.mp4", lufs=-14):
        out_p = self._out_path(out)
        sil_p = self._out_path(silent)
        aud_p = self._out_path(audio)
        qc_p = out_p.parent / "qc_sheet.jpg"
        subprocess.run(
            [
                ffmpeg(), "-y", "-loglevel", "error", "-i", str(sil_p), "-i", str(aud_p),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
                "-shortest", "-movflags", "+faststart", str(out_p),
            ],
            check=True,
        )
        mb = out_p.stat().st_size / 1e6
        n = min(24, max(8, int(self.dur // 5)))
        scale_w = 420 if C.OUT_H > C.OUT_W else 640
        subprocess.run(
            [
                ffmpeg(), "-y", "-loglevel", "error", "-i", str(out_p), "-vf",
                f"fps={n}/{self.dur:.3f},scale={scale_w}:-1,tile=4x{math.ceil(n / 4)}", "-frames:v", "1",
                str(qc_p),
            ],
            check=True,
        )
        print(f"FINAL {out_p} | {C.OUT_W}x{C.OUT_H}@{self.fps}fps, {self.dur:.1f}s, {mb:.1f} MB | QC sheet: {qc_p}", flush=True)

    def run(self, argv=None):
        a = list(sys.argv[1:] if argv is None else argv)
        cmd = a[0] if a and not a[0].startswith("-") else "storyboard"

        def opt(k, d=None, cast=str):
            return cast(a[a.index(k) + 1]) if k in a else d

        preset = opt("--preset")
        reframe = opt("--reframe")
        fps_opt = opt("--fps", None, int)
        if preset or reframe or fps_opt:
            self.apply_preset(preset or (C.OUT_W, C.OUT_H, fps_opt or self.fps), reframe=reframe, fps=fps_opt)

        cap_style = opt("--captions")
        if cap_style:
            if cap_style == "off":
                self.caption_renderer = None
            elif self.caption_renderer is not None:
                self.caption_renderer.style = cap_style
            elif (self.dir / "timing.json").exists():
                self.captions(self.dir / "timing.json", style=cap_style)

        if "--safe-guide" in a:
            self.safe_guide = True

        out = opt("--out", "final.mp4")
        redo = tuple(float(x) for x in opt("--redo").split("-")) if "--redo" in a else None

        if cmd == "stills":
            self.stills([float(x) for x in a[1].split(",")])
        elif cmd == "storyboard":
            self.storyboard()
        elif cmd == "thumb":
            self.thumbnail(
                t=opt("--time", None, float),
                title=opt("--title"),
                sub=opt("--sub"),
                out=opt("--out", "thumbnail.png"),
            )
        elif cmd == "audio":
            self.audio()
        elif cmd in ("render", "all"):
            self.render("silent.mp4", opt("--jobs", 0, int), opt("--chunk", 8.0, float), redo, "--fresh" in a, opt("--crf", 22, int))
            if cmd == "all":
                self.audio()
                self.mux(out=out)
        elif cmd == "mux":
            self.audio()
            self.mux(out=out)
        else:
            sys.exit(__doc__)
