# Compute Relay Short, version 2

A 27-second, 9:16 short with original animation, local Kokoro narration and captions. It shows the public GitHub repository and v0.2.6 Host, Worker, SSH pairing and Codex integration screens. The test output is illustrative and labeled EXAMPLE. Device names and IPs are sample values.

- [Watch on the project site](https://meharajm.github.io/compute-relay/#video)
- [Download MP4](../../../site/media/compute-relay-short-v2.mp4)

Source composition, screenshots, voice track, captions, and a frame renderer are included here. To render, install `puppeteer-core`, set `CHROME_PATH` to a Chrome or Chromium executable, and run `node render.cjs`. Then encode the resulting `frames/` and `voice.wav` with FFmpeg:

```sh
npm install --no-save --package-lock=false puppeteer-core
CHROME_PATH="/path/to/chrome" node render.cjs
ffmpeg -framerate 30 -i frames/%04d.jpg -i voice.wav -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest compute-relay-short-v2.mp4
```

The composition uses a 9:16 frame at 30 fps. `captions.srt` is the source caption file; the website serves the matching WebVTT file.

## YouTube metadata

**Title** Run Linux Tests from Codex on Mac | Compute Relay #Shorts

**Description**

See how Compute Relay connects Codex on your Mac to a Linux computer over SSH. Run builds and tests using the Linux machine, then review results on your Mac.

Setup: https://meharajm.github.io/compute-relay/#setup
Source: https://github.com/meharajM/compute-relay
Public release v0.2.6: https://github.com/meharajM/compute-relay/releases/tag/v0.2.6

Verify the SSH fingerprint before pairing. The public release grants the selected Linux account's SSH permissions.

#Shorts #Codex #MCP #OpenSource #Linux #RemoteDevelopment

**Tags** Compute Relay, Codex on Mac, run Linux tests, Linux Worker, MCP server, Model Context Protocol, SSH development, AI coding assistant, remote development, open source developer tools

**Category** Science & Technology
