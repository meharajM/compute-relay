# Compute Relay AI handoff concept

A 39-second vertical architecture preview. It illustrates a Mac-based Codex or Claude lead agent delegating a focused text task through Compute Relay to a compact local model on a paired Linux Worker, then reviewing the returned result.

**This is a concept, not a live feature demo.** The public v0.2.6 release supports Worker status only. Host-side task and model handoff remain in development. UI screenshots show the existing app; task routing and model output are illustrative.

- [Watch the architecture concept on the project site](https://meharajm.github.io/compute-relay/#ai-handoff)
- [Download MP4](../../../site/media/compute-relay-ai-handoff-v3.mp4)
- [Watch the current app walkthrough](https://meharajm.github.io/compute-relay/#video)

The source composition, UI screenshots, narration, timing data and captions are included here. Render with Chrome or Chromium and `puppeteer-core`:

```sh
npm install --no-save --package-lock=false puppeteer-core
CHROME_PATH="/path/to/chrome" node render.cjs
ffmpeg -framerate 30 -i frames/%04d.jpg -i voice.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -shortest compute-relay-ai-handoff-v3.mp4
```

`voice.py` regenerates narration and both caption files with Kokoro ONNX, NumPy and SoundFile. It expects the Kokoro model and voice files under `~/.cache/hyperframes/tts/`.

## YouTube metadata

**Title** What If Codex Had a Local AI Teammate? | Compute Relay #Shorts

**Description**

Architecture concept: Codex or Claude stays on your Mac as the lead agent, hands a focused text task through Compute Relay to a compact local model on a paired Linux Worker, then reviews the returned result.

This is not a live inference demo. The public v0.2.6 release supports Worker status only. Host-side task and model handoff remain in development.

Current app walkthrough: https://meharajm.github.io/compute-relay/#video
Project and setup: https://meharajm.github.io/compute-relay/#setup
Source: https://github.com/meharajM/compute-relay

#Shorts #LocalAI #AIAgents #Codex #ClaudeCode #Linux #OpenSource

**Tags** Compute Relay, AI agent handoff, local AI model, local LLM on Linux, Codex on Mac, Claude Code, coding agent subagent, subagent architecture, MCP server, Linux Worker, Mac development, AI architecture, agent orchestration, developer tools, open source

**Category** Science & Technology
