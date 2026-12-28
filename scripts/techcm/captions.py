"""Animated word-synced YouTube & Shorts captions overlay.

Supports four creator caption styles:
  pop      - 1-3 word bold dynamic chunks, active word pops with spring scale + accent color + dark stroke
  karaoke  - 3-5 word line with smooth highlighting pill/color tracking the active spoken word
  pill     - frosted dark rounded pill behind 3-4 words with crisp active word highlight
  minimal  - clean editorial subtitle bar for long-form documentaries

Automatically adapts placement and sizing for 16:9 YouTube and 9:16 YouTube Shorts / Reels safe zones.
"""
import json, re
from pathlib import Path

from . import core as C

SMALL_WORDS = {
    "a", "an", "the", "at", "to", "of", "in", "on", "and", "or", "but", "for", "with", "by", "it",
    "is", "as", "so", "ki", "ka", "ke", "ko", "se", "me", "mein", "aur", "par", "toh", "hai", "thi", "tha",
}


def chunk_words(words, max_words=3, max_chars=20):
    """Group word dicts [{w, s, e, ...}] into natural 1-3 word caption beats broken on punctuation."""
    groups, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        txt = " ".join(x["w"] for x in cur)
        stop = bool(re.search(r"[.?!;:।,…]$", w["w"]))
        raw_clean = re.sub(r"[^\w]", "", w["w"].lower())
        dangling = raw_clean in SMALL_WORDS and i + 1 < len(words) and len(cur) < max_words + 1
        if stop or ((len(cur) >= max_words or len(txt) >= max_chars) and not dangling):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


def export_srt(words, out_path, max_words=6, max_chars=42):
    """Export standard .srt subtitle file from word timings (great for YouTube Studio uploads)."""
    def fmt(sec):
        ms = int(round(max(0.0, sec) * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    groups = chunk_words(words, max_words=max_words, max_chars=max_chars)
    lines = []
    for idx, g in enumerate(groups, 1):
        txt = " ".join(x["w"] for x in g)
        lines.append(f"{idx}\n{fmt(g[0]['s'])} --> {fmt(g[-1]['e'])}\n{txt}\n")
    Path(out_path).write_text("\n".join(lines), encoding="utf-8")
    return out_path


class Captions:
    """Word-synced animated caption renderer for Film.captions(...)."""

    def __init__(self, source, style="pop", accent="#F5C242", text_col="#FFFFFF", role="sans",
                 y_frac=None, max_words=None, max_chars=None, lowercase=False, size=None,
                 outline_col="#121218", bg_col="#0A0E17", bg_alpha=0.72, at=0.0):
        if isinstance(source, (str, Path)):
            data = json.loads(Path(source).read_text(encoding="utf-8"))
            words = data.get("words") or []
        elif hasattr(source, "words"):
            words = source.words
        else:
            words = list(source)

        self.style = style
        self.accent = accent
        self.text_col = text_col
        self.role = role
        self.y_frac = y_frac
        self.lowercase = lowercase
        self.size = size
        self.outline_col = outline_col
        self.bg_col = bg_col
        self.bg_alpha = bg_alpha
        self.at = at

        if max_words is None:
            max_words = 2 if (style == "pop" and C.is_vertical()) else (3 if style == "pop" else (5 if style == "minimal" else 4))
        if max_chars is None:
            max_chars = 16 if (style == "pop" and C.is_vertical()) else (22 if style == "pop" else 36)
        self.groups = chunk_words(words, max_words=max_words, max_chars=max_chars)
        self.windows = []
        for idx, g in enumerate(self.groups):
            s = g[0]["s"] + at
            e = g[-1]["e"] + at
            if idx + 1 < len(self.groups):
                nxt_s = self.groups[idx + 1][0]["s"] + at
                e = min(nxt_s - 0.01, max(e, min(e + 0.18, nxt_s)))
            self.windows.append((s, e, g))

    def _active_group(self, t):
        for s, e, g in self.windows:
            if s <= t <= e:
                return s, e, g
        return None

    def draw(self, ctx, t):
        if self.style == "off" or not self.windows:
            return
        hit = self._active_group(t)
        if not hit:
            return
        s, e, g = hit
        W, H = C.W, C.H
        vert = C.is_vertical()
        y_frac = self.y_frac if self.y_frac is not None else (0.70 if vert else (0.885 if self.style == "minimal" else 0.84))
        cy = H * y_frac
        max_w = W * (0.82 if vert else 0.78)
        base_size = self.size or (64 if vert and self.style == "pop" else 56 if self.style == "pop" else (46 if vert else 42))
        gap = base_size * 0.34

        def clean_word(w):
            txt = w["w"].strip()
            if self.style == "pop":
                txt = re.sub(r"[.,;:]+$", "", txt)
            return txt.lower() if self.lowercase else txt

        tokens = [clean_word(w) for w in g]
        # Scale down cleanly if total width exceeds safe area
        widths = [C.text_w(ctx, tk, self.role, base_size, bold=True) for tk in tokens]
        tot_w = sum(widths) + gap * max(0, len(tokens) - 1)
        size = base_size
        if tot_w > max_w and tot_w > 0:
            scale_k = max_w / tot_w
            size = base_size * scale_k
            gap *= scale_k
            widths = [C.text_w(ctx, tk, self.role, size, bold=True) for tk in tokens]
            tot_w = sum(widths) + gap * max(0, len(tokens) - 1)

        # Pop-in transition for the caption chunk
        enter = C.seg(t, s, s + 0.11)
        chunk_scale = 0.88 + 0.12 * C.back_out(enter, 1.8)
        alpha = C.clamp(enter * 2.0)

        ctx.save()
        ctx.translate(W / 2, cy)
        ctx.scale(max(0.05, chunk_scale), max(0.05, chunk_scale))

        if self.style in ("pill", "minimal"):
            pad_x, pad_y = size * 0.65, size * 0.42
            bw, bh = tot_w + pad_x * 2, size * 1.35 + pad_y
            C.rrect(ctx, -bw / 2, -bh * 0.64, bw, bh, bh * (0.45 if self.style == "pill" else 0.18))
            C.fill(ctx, self.bg_col, self.bg_alpha * alpha)

        x_cur = -tot_w / 2
        for tk, wv, wdict in zip(tokens, widths, g):
            ws, we = wdict["s"] + self.at, wdict["e"] + self.at
            is_active = ws <= t <= we
            was_spoken = t > we
            wx = x_cur + wv / 2
            wy = size * 0.28

            if self.style == "pop":
                sc = 1.0 + (0.14 * C.there_and_back(C.seg(t, ws, min(we + 0.08, ws + 0.26))) if is_active else 0.0)
                col = self.accent if is_active else self.text_col
                ctx.save()
                ctx.translate(wx, 0)
                ctx.scale(sc, sc)
                C.text(
                    ctx, tk, 0, wy, size, col, self.role, bold=True, align="center", a=alpha,
                    shadow=("#000000", 0, 5, 0.72),
                    outline=(self.outline_col, max(4.0, size * 0.14), alpha),
                )
                ctx.restore()
            elif self.style == "karaoke":
                if is_active:
                    C.rrect(ctx, x_cur - gap * 0.35, -size * 0.68, wv + gap * 0.7, size * 1.32, size * 0.28)
                    C.fill(ctx, self.accent, 0.94 * alpha)
                    col = "#10141C"
                    outl = None
                else:
                    col = self.text_col if not was_spoken else C.mix(self.text_col, self.accent, 0.35)
                    outl = (self.outline_col, max(3.5, size * 0.12), alpha)
                C.text(
                    ctx, tk, wx, wy, size, col, self.role, bold=True, align="center", a=alpha,
                    shadow=("#000000", 0, 4, 0.55) if not is_active else None,
                    outline=outl,
                )
            else:  # pill or minimal
                col = self.accent if is_active else (self.text_col if was_spoken or self.style == "minimal" else C.mix(self.text_col, "#9AA8B8", 0.45))
                C.text(ctx, tk, wx, wy, size, col, self.role, bold=(self.style == "pill" or is_active), align="center", a=alpha)

            x_cur += wv + gap

        ctx.restore()
