# Voiceover timing, TTS, Captions and Sound

The voiceover is the clock. Either generate it directly with `scripts/tts.py` (which captures exact neural `WordBoundary` timestamps) or supply your own MP3/WAV and align it with `scripts/align.py`.

## 1. Generate or Time the Voiceover

**Option A — Built-in TTS (recommended):**
```bash
python3 SKILL/scripts/tts.py work/script.txt --out work/voice.mp3 --timing work/timing.json --srt work/captions.srt --voice hinglish-male
```
- Presets: `hinglish-male` (`en-IN-PrabhatNeural`), `hinglish-female` (`en-IN-NeerjaNeural`), `hindi-male` (`hi-IN-MadhurNeural`), `hindi-female` (`hi-IN-SwaraNeural`), `en-male`, `en-female`, `uk-male`, `doc-deep`, `openai-onyx`, `openai-nova`, `offline-en`, `offline-hi`.
- Captures exact word timestamps (`words: [{w, s, e, i}]`) alongside sentence boundaries.

**Option B — User-provided MP3/WAV:**
```bash
python3 SKILL/scripts/align.py voice.mp3 work/script.txt --out work/timing.json --srt work/captions.srt [--asr]
```
Pass `--asr` to use OpenAI Whisper word-level alignment when `OPENAI_API_KEY` is set.

## 2. Sync Animations & Captions

```python
T = Timing.load("timing.json")
T[3].start, T[3].end, T[3].dur        # sentence 3
T.at("Constantinople")                # exact spoken timestamp of that word/phrase
film.captions(T, style="pop", accent="#F5C242")   # pop | karaoke | pill | minimal | off
```

## 3. Sound Design & Sidechain Ducking

New YouTube SFX recipes: `sub_drop`, `swipe`, `sparkle`, `chime`, `notify`, `camera`, `vinyl`, `bass_hit`, `type_hit`, `rewind`, `level_up` (plus all 30 original SFX and CC0 foley samples).

New procedural BGM beds: `lofi`, `synthwave`, `tech`, `mystery`, `cinematic` (plus `underwater`, `surface`, `wind`, `room`, `air`, `rain`, `night`, `street`, `battle`, `fire`, `projector`, `drone`, `pulse`, `warm`, `sad`, `tense`, `hopeful`, `epic`).

`film.music_file("track.mp3", gain=0.25, loop=True, fade_in=1.2, fade_out=2.0)` automatically loops and crossfades external tracks. Voiceover triggers an asymmetric lookahead sidechain envelope follower (40 ms attack, 350 ms release) and an 80 Hz high-pass voice clarity pass, followed by `-14 LUFS` YouTube loudness normalization.
