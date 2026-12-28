"""Voiceover timing: sentence AND word-level timestamps so animations, SFX and captions lock to the spoken words.

  python3 scripts/align.py vo.mp3 script.txt --out timing.json
In a film file:  T = Timing.load("timing.json");  T[4].start;  T.at("Constantinople");  T.words
"""
import difflib, json, os, re, shutil, subprocess, sys
from pathlib import Path


def _ff():
    from .film import ffmpeg
    return ffmpeg()


def duration(path):
    if shutil.which("ffprobe"):
        o = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
            capture_output=True,
            text=True,
        ).stdout
        try:
            return float(o.strip())
        except ValueError:
            pass
    e = subprocess.run([_ff(), "-i", str(path)], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


def silences(path, noise_db=-35, d=0.2):
    e = subprocess.run(
        [_ff(), "-i", str(path), "-af", f"silencedetect=noise={noise_db}dB:d={d}", "-f", "null", "-"],
        capture_output=True,
        text=True,
    ).stderr
    st = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", e)]
    en = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", e)]
    return list(zip(st, en + [None] * (len(st) - len(en))))


def sentences(text):
    text = re.sub(r"<[^>]+>|\[[^\]]+\]", " ", text)
    parts = re.split(r"(?<=[.!?।…])\s+|\n+", text)
    return [p.strip() for p in parts if re.search(r"\w", p)]


def weight(s):
    """Rough spoken length of a sentence or word: syllables for Roman text, letters for Devanagari, extra for digits."""
    w = 0.0
    for word in s.split():
        if re.search(r"[ऀ-ॿ]", word):
            w += max(1, len(re.findall(r"[ऄ-हक़-ॡ]", word)) - len(re.findall("्", word)))
        elif re.search(r"\d", word):
            w += 2 * len(re.findall(r"\d", word))
        else:
            w += max(1, len(re.findall(r"[aeiouy]+", word.lower())))
    return w + 0.6 * len(re.findall(r"[,;:—-]", s))


def _subdivide_words(sents, sil, dur):
    """Derive word-level timings inside each sentence, respecting internal pauses and syllable weights."""
    words = []
    for sent in sents:
        toks = sent["text"].split()
        if not toks:
            continue
        t0, t1 = sent["start"], max(sent["start"] + 0.1, sent["end"] - min(sent.get("pause_after", 0.0), (sent["end"] - sent["start"]) * 0.45))
        # Find active speech sub-intervals within [t0, t1]
        active = []
        cur = t0
        for a, b in sil:
            if b <= t0 or a >= t1:
                continue
            sa, sb = max(t0, a), min(t1, b)
            if sa > cur + 0.03:
                active.append((cur, sa))
            cur = max(cur, sb)
        if t1 > cur + 0.03:
            active.append((cur, t1))
        if not active:
            active = [(t0, t1)]
        tot_act = sum(b - a for a, b in active) or (t1 - t0)
        ww = [max(0.6, weight(tk)) for tk in toks]
        tw = sum(ww) or 1.0

        def map_frac(fr):
            x = max(0.0, min(1.0, fr)) * tot_act
            for a, b in active:
                if x <= b - a:
                    return a + x
                x -= b - a
            return active[-1][1]

        acc = 0.0
        for tk, wv in zip(toks, ww):
            ws = map_frac(acc / tw)
            acc += wv
            we = map_frac(acc / tw)
            words.append(dict(w=tk, s=round(ws, 3), e=round(max(ws + 0.05, min(dur, we)), 3), i=sent["i"]))
    return words


def align_whisper_openai(text, vo):
    """Optional word-level alignment via OpenAI Whisper API when OPENAI_API_KEY is available."""
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        return None
    try:
        from openai import OpenAI
        client = OpenAI()
        with open(vo, "rb") as f:
            resp = client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
                response_format="verbose_json",
                timestamp_granularities=["word"],
            )
        raw_words = getattr(resp, "words", None) or (resp.get("words") if isinstance(resp, dict) else None)
        if not raw_words:
            return None
        asr = []
        for item in raw_words:
            w = item.word if hasattr(item, "word") else item["word"]
            s = item.start if hasattr(item, "start") else item["start"]
            e = item.end if hasattr(item, "end") else item["end"]
            asr.append((w.strip(), float(s), float(e)))
        return map_words_to_script(text, asr, duration(vo), silences(vo))
    except Exception:
        return None


def _norm(w):
    return re.sub(r"[^\w\u0900-\u097f]", "", w.lower())


def map_words_to_script(text, raw_words, dur, sil=None):
    """Match a list of (word, start, end) events against the script sentences to build timing.json."""
    S = sentences(text)
    script_tokens = []
    for si, st in enumerate(S):
        for tok in st.split():
            script_tokens.append((tok, si))
    if not script_tokens or not raw_words:
        return None

    s_norm = [_norm(t) for t, _ in script_tokens]
    a_norm = [_norm(w[0]) for w in raw_words]
    sm = difflib.SequenceMatcher(a=s_norm, b=a_norm, autojunk=False)
    matched = [None] * len(script_tokens)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            matched[blk.a + k] = (raw_words[blk.b + k][1], raw_words[blk.b + k][2])

    # Interpolate unmatched tokens linearly between neighbors
    for idx in range(len(script_tokens)):
        if matched[idx] is None:
            lo = next((j for j in range(idx - 1, -1, -1) if matched[j] is not None), None)
            hi = next((j for j in range(idx + 1, len(script_tokens)) if matched[j] is not None), None)
            if lo is not None and hi is not None:
                f = (idx - lo) / (hi - lo)
                s_val = matched[lo][0] + (matched[hi][0] - matched[lo][0]) * f
                e_val = s_val + 0.25
            elif lo is not None:
                s_val = matched[lo][1] + 0.04
                e_val = s_val + 0.25
            elif hi is not None:
                s_val = max(0.0, matched[hi][0] - 0.25)
                e_val = matched[hi][0]
            else:
                s_val, e_val = idx * 0.3, idx * 0.3 + 0.25
            matched[idx] = (s_val, e_val)

    words = []
    for idx, ((tok, si), (ws, we)) in enumerate(zip(script_tokens, matched)):
        nxt_s = matched[idx + 1][0] if idx + 1 < len(matched) else dur
        we = max(ws + 0.06, min(we if we > ws else nxt_s, dur))
        words.append(dict(w=tok, s=round(ws, 3), e=round(we, 3), i=si))

    sil = sil or []
    sents_out = []
    for si, st in enumerate(S):
        sw = [w for w in words if w["i"] == si]
        if sw:
            s0 = sw[0]["s"]
            s1 = words[words.index(sw[-1]) + 1]["s"] if words.index(sw[-1]) + 1 < len(words) else dur
            pause = max((s1 - sw[-1]["e"], 0.0))
        else:
            s0 = sents_out[-1]["end"] if sents_out else 0.0
            s1 = dur if si == len(S) - 1 else s0 + 1.0
            pause = 0.0
        sents_out.append(dict(i=si, text=st, start=round(s0, 2), end=round(s1, 2), pause_after=round(pause, 2)))

    return dict(
        duration=round(dur, 2),
        sentences=sents_out,
        words=words,
        silences=[(round(a, 2), round(b, 2)) for a, b in sil],
    )


def align(text, vo, noise_db=-35, d=0.2, use_asr=False):
    """Sentence and word timings from a voiceover audio file."""
    if use_asr:
        res = align_whisper_openai(text, vo)
        if res is not None:
            return res

    S = sentences(text)
    D = duration(vo)
    sil = [(a, b if b is not None else D) for a, b in silences(vo, noise_db, d)]
    if len(sil) < max(2, len(S) // 3):
        sil = [(a, b if b is not None else D) for a, b in silences(vo, noise_db + 3, 0.14)]
    speech, t = [], 0.0
    for a, b in sil:
        if a > t + 0.02:
            speech.append((t, a))
        t = b
    if D > t + 0.02:
        speech.append((t, D))
    tot = sum(b - a for a, b in speech) or D
    W_ = [weight(s) for s in S]
    TW = sum(W_) or 1

    def spot(fr):
        x = fr * tot
        for a, b in speech:
            if x <= b - a:
                return a + x
            x -= b - a
        return D

    ends = [b for a, b in sil] + [speech[0][0] if speech else 0.0]
    starts, c = [], 0.0
    for w in W_:
        g = spot(c / TW)
        near = min(ends, key=lambda e: abs(e - g))
        starts.append(round(near if abs(near - g) < 1.1 else g, 2))
        c += w
    for i in range(1, len(starts)):
        if starts[i] <= starts[i - 1]:
            starts[i] = round(starts[i - 1] + 0.25, 2)
    out = []
    for i, s in enumerate(S):
        nxt = starts[i + 1] if i + 1 < len(S) else D
        pause = max((b - a for a, b in sil if starts[i] < a <= nxt), default=0)
        out.append(dict(i=i, text=s, start=starts[i], end=round(nxt, 2), pause_after=round(pause, 2)))
    words = _subdivide_words(out, sil, D)
    return dict(
        duration=round(D, 2),
        sentences=out,
        words=words,
        silences=[(round(a, 2), round(b, 2)) for a, b in sil],
    )


class _S:
    def __init__(self, d):
        self.__dict__.update(d)
        self.dur = self.end - self.start


class Timing:
    """Loaded timing.json.
    T[i] = sentence i (.start .end .dur .text).
    T.words = [{w, s, e, i}, ...]
    T.at('phrase') = exact spoken timestamp when word timings exist, else sentence interpolation.
    """

    def __init__(self, data):
        self.duration = data["duration"]
        self.s = [_S(x) for x in data["sentences"]]
        self.words = data.get("words") or _subdivide_words(data["sentences"], data.get("silences", []), self.duration)

    @classmethod
    def load(cls, path):
        return cls(json.load(open(path, encoding="utf-8")))

    def __getitem__(self, i):
        return self.s[i]

    def __len__(self):
        return len(self.s)

    def word_at(self, t):
        """Return the active word dict at film time t, or None."""
        for w in self.words:
            if w["s"] <= t <= w["e"]:
                return w
        return None

    def at(self, phrase, nth=0):
        """Time a word or phrase is spoken. Uses exact word timestamps if matched, otherwise interpolates in sentence."""
        target = [_norm(p) for p in phrase.split() if _norm(p)]
        if target and self.words:
            w_norms = [_norm(w["w"]) for w in self.words]
            matches = []
            for idx in range(len(w_norms) - len(target) + 1):
                if w_norms[idx:idx + len(target)] == target:
                    matches.append(self.words[idx]["s"])
            if not matches and len(target) == 1:
                matches = [self.words[idx]["s"] for idx, wn in enumerate(w_norms) if target[0] in wn]
            if matches:
                return round(matches[min(nth, len(matches) - 1)], 2)

        hits = [s for s in self.s if phrase.lower() in s.text.lower()]
        if not hits:
            raise KeyError(f"'{phrase}' is not in the script")
        s = hits[min(nth, len(hits) - 1)]
        k = s.text.lower().index(phrase.lower()) / max(1, len(s.text))
        return round(s.start + (s.dur - min(s.pause_after, s.dur * 0.5)) * k, 2)


def main():
    if len(sys.argv) < 3:
        sys.exit("usage: align.py voiceover.mp3 script.txt [--out timing.json] [--noise -35] [--d 0.2] [--asr]")
    a = sys.argv
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    r = align(Path(a[2]).read_text(encoding="utf-8"), a[1], float(opt("--noise", -35)), float(opt("--d", 0.2)), "--asr" in a)
    out = opt("--out", "timing.json")
    json.dump(r, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"voiceover {r['duration']}s, {len(r['sentences'])} sentences, {len(r.get('words', []))} words, {len(r['silences'])} pauses -> {out}")
    for s in r["sentences"]:
        print(f"{s['i']:>3} | {s['start']:7.2f} - {s['end']:7.2f} | pause {s['pause_after']:.2f} | {s['text'][:90]}")
