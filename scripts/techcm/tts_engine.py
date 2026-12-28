"""Built-in Text-to-Speech voiceover generator with exact word-level timing extraction.

Backends:
  edge    - Free Microsoft Edge neural voices (Hindi, Hinglish en-IN, Global English) + exact WordBoundary timestamps
  openai  - OpenAI TTS (requires OPENAI_API_KEY) + optional Whisper word-level alignment
  espeak  - 100% offline fallback via espeak-ng + syllable/silence timing alignment
"""
import asyncio, json, os, re, shutil, subprocess
from pathlib import Path

from . import timing as TM

VOICE_PRESETS = {
    "hinglish-male": ("edge", "en-IN-PrabhatNeural"),
    "hinglish-female": ("edge", "en-IN-NeerjaNeural"),
    "hindi-male": ("edge", "hi-IN-MadhurNeural"),
    "hindi-female": ("edge", "hi-IN-SwaraNeural"),
    "en-male": ("edge", "en-US-AndrewMultilingualNeural"),
    "en-female": ("edge", "en-US-AriaNeural"),
    "uk-male": ("edge", "en-GB-RyanNeural"),
    "doc-deep": ("edge", "en-US-ChristopherNeural"),
    "openai-onyx": ("openai", "onyx"),
    "openai-nova": ("openai", "nova"),
    "openai-ash": ("openai", "ash"),
    "openai-coral": ("openai", "coral"),
    "offline-en": ("espeak", "en"),
    "offline-hi": ("espeak", "hi"),
}


def resolve_voice(voice="hinglish-male", backend="auto"):
    if voice in VOICE_PRESETS:
        b, v = VOICE_PRESETS[voice]
        return (b if backend == "auto" else backend), v
    if backend == "auto":
        if voice in ("alloy", "ash", "ballad", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer", "verse"):
            return "openai", voice
        if "Neural" in voice or "-" in voice:
            return "edge", voice
        return "edge", "en-IN-PrabhatNeural"
    return backend, voice


def _clean_script(text):
    text = re.sub(r"<[^>]+>|\[[^\]]+\]", " ", text)
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


async def _edge_synth(text, voice, out_mp3, rate="+0%", pitch="+0Hz"):
    import edge_tts

    comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    audio_bytes = bytearray()
    word_events = []
    async for chunk in comm.stream():
        if chunk["type"] == "audio":
            audio_bytes.extend(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            s = chunk["offset"] / 1e7
            d = chunk["duration"] / 1e7
            word_events.append((chunk["text"], s, s + d))
    Path(out_mp3).write_bytes(bytes(audio_bytes))
    return word_events


def _openai_synth(text, voice, out_mp3, model="gpt-4o-mini-tts", instructions=None):
    from openai import OpenAI

    client = OpenAI()
    kw = dict(model=model, voice=voice, input=text, response_format="mp3")
    if instructions and "gpt-4o" in model:
        kw["instructions"] = instructions
    resp = client.audio.speech.create(**kw)
    resp.write_to_file(str(out_mp3))


def _espeak_synth(text, voice, out_mp3):
    from .film import ffmpeg

    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        raise RuntimeError("espeak-ng is not installed")
    wav_tmp = Path(out_mp3).with_suffix(".espeak.wav")
    subprocess.run([exe, "-v", voice, "-s", "155", "-w", str(wav_tmp), text], check=True)
    subprocess.run([ffmpeg(), "-y", "-v", "error", "-i", str(wav_tmp), "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3)], check=True)
    wav_tmp.unlink(missing_ok=True)


def synthesize(script_text, out_audio="voice.mp3", out_timing="timing.json", voice="hinglish-male",
               backend="auto", rate="+0%", pitch="+0Hz", instructions=None):
    """Generate voiceover audio AND synced timing.json (sentence + exact word timestamps).
    Returns dict(audio=str, timing=str, backend=str, voice=str, duration=float, words=int, sentences=int).
    """
    text = _clean_script(script_text)
    out_audio = Path(out_audio)
    out_timing = Path(out_timing) if out_timing else None
    out_audio.parent.mkdir(parents=True, exist_ok=True)

    be, vname = resolve_voice(voice, backend)
    raw_words = None
    used_backend = be

    if be == "edge":
        try:
            raw_words = asyncio.run(_edge_synth(text, vname, out_audio, rate=rate, pitch=pitch))
        except Exception as e:
            print(f"tts: edge-tts failed ({e}), falling back...")
            if os.environ.get("OPENAI_API_KEY"):
                used_backend, vname = "openai", "onyx"
                _openai_synth(text, vname, out_audio, instructions=instructions)
            else:
                used_backend, vname = "espeak", "hi" if re.search(r"[ऀ-ॿ]", text) else "en"
                _espeak_synth(text, vname, out_audio)
    elif be == "openai":
        _openai_synth(text, vname, out_audio, instructions=instructions)
    elif be == "espeak":
        _espeak_synth(text, vname, out_audio)
    else:
        raise ValueError(f"Unknown TTS backend '{be}'")

    dur = TM.duration(out_audio)
    sil = [(a, b if b is not None else dur) for a, b in TM.silences(out_audio)]

    timing_data = None
    if raw_words:
        timing_data = TM.map_words_to_script(text, raw_words, dur, sil)
    elif used_backend == "openai" and os.environ.get("OPENAI_API_KEY"):
        timing_data = TM.align_whisper_openai(text, out_audio)

    if timing_data is None:
        timing_data = TM.align(text, out_audio)

    if out_timing:
        out_timing.parent.mkdir(parents=True, exist_ok=True)
        out_timing.write_text(json.dumps(timing_data, ensure_ascii=False, indent=1), encoding="utf-8")

    return dict(
        audio=str(out_audio),
        timing=str(out_timing) if out_timing else None,
        backend=used_backend,
        voice=vname,
        duration=timing_data["duration"],
        sentences=len(timing_data["sentences"]),
        words=len(timing_data.get("words", [])),
    )
