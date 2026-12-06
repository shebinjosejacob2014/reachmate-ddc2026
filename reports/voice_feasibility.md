# Offline voice commands on the RDK S100P: feasibility (2026-12-06)

## Findings (measured on the board)
- **No microphone right now.** `arecord -l` reports "no soundcards found"; PulseAudio has only the null sink.
  The Orbbec Gemini 336L has no audio interface.
- **A USB microphone would work out of the box.** The kernel ships `snd-usb-audio` as a module
  (`CONFIG_SND_USB_AUDIO=m`), and `arecord` (alsa-utils) is installed.
- **The board has no internet access** (DNS fails). Any Python wheel and model must be downloaded on the Mac
  and copied over with rsync.

## Prototype (written, logic-tested, not integrated)
- `voice_cmd.py`
  - `CommandFilter` (pure): maps keywords and synonyms, applies a confidence threshold, debounces each command
    for 2 s ("stop" for only 0.5 s), and ignores unknown words.
  - `VoiceCommands(on_command)`: a background thread that reads `arecord` 16 kHz mono into a sherpa-onnx
    keyword spotter and passes accepted commands to the callback with their latency. If the microphone or
    the model is missing, it logs "voice commands off" and the session continues.
- `tools/voice_test.py`: listens for 30 s and prints each command with its latency and the CPU use.
- `tests/test_voice_cmd.py`: unit tests for the mapping, threshold and debounce logic.

## To enable (about 30 min, once a USB mic is plugged in)
1. On the Mac, download the aarch64 / cp310 `sherpa-onnx` wheel and a small English keyword-spotting model
   (sherpa-onnx "kws zipformer gigaspeech", about 20 MB). Copy both to the board with rsync, install the
   wheel into `~/reach_coach/.venv`, and put the model in `~/reach_coach/models/kws/`. That folder needs
   `encoder.onnx`, `decoder.onnx`, `joiner.onnx`, `tokens.txt` and `keywords.txt` (tokenised with the
   model's script).
2. Run `python tools/voice_test.py`. This measures latency and CPU use and shows false triggers in the noisy
   hall. Small keyword-spotting models typically use one core lightly; that is still to be measured here.

## Integration suggestion (not done)
- "stop" / "pause": the existing gentle-stop path (the same one used for "hand moved"). Never an e-stop.
  This adds to the physical e-stop; it never replaces it.
- "continue": resume after a pause.
- "easier" / "harder": shift the adaptive core's target by one level for the next reps, and log it as a
  patient-reported effort event.
- Risk: a noisy hackathon hall means false triggers. Use the keyword list only (no open vocabulary), a
  close-talk or headset mic, and show every heard command on the live page.
