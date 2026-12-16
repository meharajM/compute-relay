from pathlib import Path
import json

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

cache = Path.home() / ".cache/hyperframes/tts"
model = Kokoro(str(cache / "models/kokoro-v1.0.onnx"), str(cache / "voices/voices-v1.0.bin"))
lines = [
    "What if your coding agent had a local AI teammate?",
    "Codex or Claude stays on your Mac as the lead.",
    "It finds one focused job: summarize these test failures.",
    "Compute Relay would pass that approved subtask to a paired Linux Worker.",
    "A compact model runs locally on the Worker and returns a short result.",
    "The Mac agent reviews the answer and chooses the next step.",
    "Lead agent. Bounded handoff. Local model. Reviewed result.",
    "This is an architecture concept, not a shipped feature.",
    "The public v0.2.6 release supports Worker status only.",
    "Host-side task and model handoff remain in development.",
    "Follow Compute Relay for verified updates.",
]
clips = []
sample_rate = None
timings = []
cursor = 0.0
for line in lines:
    audio, sample_rate = model.create(line, voice="af_heart", speed=1.06, lang="en-us")
    active = np.flatnonzero(np.abs(audio) > 0.008)
    if active.size:
        audio = audio[: active[-1] + int(sample_rate * 0.16)]
    start = cursor
    end = start + len(audio) / sample_rate
    timings.append({"start": start, "end": end, "text": line})
    pause = int(sample_rate * 0.24)
    clips.extend((audio, np.zeros(pause, dtype=audio.dtype)))
    cursor = end + pause / sample_rate
sf.write("voice.wav", np.concatenate(clips), sample_rate)
Path("timings.json").write_text(json.dumps(timings, indent=2) + "\n")

def stamp(seconds, separator):
    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    whole_seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02}:{minutes:02}:{whole_seconds:02}{separator}{milliseconds:03}"

srt, vtt = [], ["WEBVTT", ""]
for number, cue in enumerate(timings, 1):
    srt.extend((str(number), f"{stamp(cue['start'], ',')} --> {stamp(cue['end'], ',')}", cue["text"], ""))
    vtt.extend((f"{stamp(cue['start'], '.')} --> {stamp(cue['end'], '.')}", cue["text"], ""))
Path("captions.srt").write_text("\n".join(srt))
Path("captions.vtt").write_text("\n".join(vtt))
assert len(timings) == len(lines) == 11
print(f"Narration duration: {sum(map(len, clips)) / sample_rate:.2f}s")
