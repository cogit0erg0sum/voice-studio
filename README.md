# Voice Studio

Local Hindi voice synthesis and voice-cloning experiments using Coqui XTTS v2,
PyTorch, FFmpeg, and Gradio.

This repository is a non-commercial portfolio project. The verified runtime is
Python 3.10.13. The XTTS model is expected to remain in the local model cache
and is intentionally not committed to Git.

**Release target:** v1.0.0

## Project overview

Voice Studio is a single-user local application, not a hosted service or
commercial SaaS product. It provides:

- XTTS v2 voice conditioning from an authorized local reference recording.
- A shared single-pass/segmented pipeline for the CLI and Gradio UI.
- Natural and structured narration comparison modes.
- Optional debounced file watching for local text-to-speech workflows.
- Tempo adjustment, pause handling, loudness normalization, BGM mixing, and
  24 kHz mono PCM WAV output.
- Lazy model loading, unique output paths, temporary-file cleanup, and
  model-free regression tests.

## Verified functionality

The working baseline is the CLI below. It reads UTF-8 text, conditions XTTS v2
on a local reference recording, and writes timestamped WAV and MP3 files.

```bash
.venv/bin/python scripts/generate.py \
  local_inputs/script.txt \
  --ref /absolute/path/to/authorized-reference.wav
```

The local workspace also contains preserved session renderers, audio-analysis
helpers, and archived OpenVoice experiments. Obsolete local implementations
are retained for comparison but are excluded from the supported public release.

## Installation from a clean checkout

The release does not depend on the developer's existing virtual environment.
Use Python 3.10.x; Python 3.10.13 is the verified runtime. FFmpeg and ffprobe
must be installed separately and available on `PATH`.

```bash
git clone <repository-url>
cd voice-app
python3.10 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements-xtts.txt
ffmpeg -version
ffprobe -version
```

The first XTTS synthesis downloads model weights into the local cache. Weights
are intentionally not stored in Git and are never downloaded by CI.

## Local Gradio interface

The UI is local-only by default:

```bash
./.venv/bin/python scripts/app.py
```

Open `http://127.0.0.1:7865` manually. The application uses `share=False` and
binds to `127.0.0.1`; it does not create a public Gradio link.

### CLI example

Create a local UTF-8 script and use a reference recording for which you have
explicit cloning permission:

```bash
mkdir -p local_inputs
printf 'अपनी आँखें बंद करें।\nएक गहरी साँस लें।\n' > local_inputs/script.txt

.venv/bin/python scripts/generate.py \
  local_inputs/script.txt \
  --ref /absolute/path/to/authorized-reference.wav \
  --lang hi \
  --tempo 1.0
```

The CLI writes timestamped WAV and MP3 files to `outputs/`.

### Optional file watcher

The watcher is included for local convenience. It uses the same Python
interpreter that launches it, watches the ignored `inputs/` directory, and
renders changed `.txt` files using `inputs/ref.wav`:

```bash
mkdir -p inputs
cp examples/sample_hi.txt inputs/sample_hi.txt
cp /absolute/path/to/authorized-reference.wav inputs/ref.wav
.venv/bin/python scripts/watch_inputs.py
```

Keep `inputs/ref.wav` private and stop the watcher with Ctrl-C. The watcher
does not upload files or expose a network endpoint.

## Architecture

```text
UTF-8 script + reference audio
        ↓
XTTSEngine generation (CPU, cached XTTS v2 weights)
        ↓
24 kHz mono PCM WAV
        ↓
optional pauses, tempo, loudness normalization, and BGM
        ↓
WAV / MP3 / M4A delivery files
```

The current verified CLI uses one XTTS inference call. The session renderers
provide alternate segmented and single-pass workflows with explicit pauses.
See [`docs/architecture.md`](docs/architecture.md) for the module boundaries,
rendering modes, and compatibility notes.

The CLI's `--tempo` option is implemented by FFmpeg's `atempo` filter. Valid
values are between `0.5` and `2.0`.

```mermaid
flowchart LR
    A[CLI or local Gradio UI] --> B[VoicePipeline]
    B --> C[XTTSEngine]
    C --> D[Cached XTTS v2 model]
    B --> E[Text and pronunciation helpers]
    B --> F[AudioProcessor]
    F --> G[FFmpeg and SoundFile]
    G --> H[24 kHz mono output]
```

## Voice quality comparison

The Gradio interface provides two modes that use the same reference recording,
language, XTTS engine, and output contract:

- **Natural narration** makes one XTTS synthesis call with the original script.
  It does not split the script into application-managed segments, insert pause
  jitter, enrich punctuation, or apply automatic peak/LUFS normalization.
- **Structured narration** preserves the existing segmented workflow. It parses
  lines and `[PAUSE=x]` markers, can add configurable pause jitter, enriches
  longer lines with an ellipsis hint, applies per-segment tempo, and performs
  the existing loudness/BGM processing.

The speed control and optional BGM remain explicit user choices in both modes.
This comparison changes the narration path only; it does not add another model
or duplicate XTTS inference code.

## Privacy and consent

Reference recordings are voice identity data and must be handled as private
inputs unless the speaker has explicitly authorized cloning and distribution.
Do not commit reference recordings, candidate clips, generated voice outputs,
or derived speaker embeddings. Obtain permission covering the intended demos,
languages, outputs, retention period, and public distribution. Label generated
audio as AI-generated where appropriate.

## Licensing

The Coqui TTS code is licensed under [MPL-2.0](https://github.com/coqui-ai/TTS/blob/dev/LICENSE.txt).
The XTTS v2 model and its outputs are governed by the
[Coqui Public Model License 1.0.0](https://huggingface.co/coqui/XTTS-v2/blob/main/LICENSE.txt),
which permits non-commercial use only. This portfolio project is therefore
documented and scoped as non-commercial. Review the model license before any
monetized, client, hosted, or revenue-generating use.

The local OpenVoice tree is archived experimental work and is excluded from the
public project surface by `.gitignore`. If it is distributed separately, retain
the upstream [MIT license](https://github.com/myshell-ai/OpenVoice/blob/main/LICENSE)
and verify the licenses of its checkpoints, dependencies, and demo media
independently.

## Tests

The test suite is model-free and does not load Coqui TTS, PyTorch weights, or
download models:

```bash
.venv/bin/python -m pip install -r requirements-test.txt
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```

GitHub Actions runs the same model-free suite on Python 3.10 with only the test
manifest and FFmpeg. It does not install `requirements-xtts.txt` or download
XTTS weights.

## Security posture

- Gradio is local-only; public sharing is disabled.
- Model weights, virtual environments, secrets, private recordings, and
  generated outputs are excluded from Git.
- OpenVoice is archived and excluded from the public project surface.
- FFmpeg remains an external executable and should be kept up to date by the
  host environment.

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for direct dependency,
model, and external-tool license notices.

## Known limitations

- XTTS weights are large and must be downloaded locally on first use.
- CPU synthesis can be slow and memory-intensive.
- Output quality depends on reference cleanliness, speaker consent, language,
  script content, and pronunciation.
- English pronunciation can remain imperfect when conditioning on a Hindi
  reference voice.
- CI validates paths, filters, and audio contracts, not perceptual quality or
  real model inference.
- FFmpeg must be installed separately and its build may contain GPL components.
- Private media, generated outputs, caches, virtual environments, model
  weights, and archived OpenVoice experiments are intentionally excluded from
  the release.
