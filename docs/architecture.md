# Voice Studio architecture

The v1.0 release documents the supported XTTS paths without bundling model
weights or depending on a developer-specific Python environment.

```text
scripts/generate.py ───────┐
scripts/app.py ────────────┼──> VoicePipeline ──> XTTSEngine ──> XTTS v2
scripts/render_full.py ────┘          │
scripts/watch_inputs.py ──────────────┘
                                     └──> AudioProcessor ──> FFmpeg / soundfile
```

## Modules

- `voice_app.engine.XTTSEngine` lazily imports Coqui TTS, loads XTTS v2 on the
  first synthesis call, and reuses the model for the life of the process.
- `voice_app.pipeline.VoicePipeline` validates inputs, serializes jobs,
  manages temporary directories, selects a rendering mode, and creates unique
  final paths.
- `voice_app.text` parses line-oriented scripts into speech and silence units,
  including blank-line pauses and `[PAUSE=x]` markers.
- `voice_app.pronunciation` contains optional lexicon hints and the retained
  experimental Hindi romanization helper.
- `voice_app.audio.AudioProcessor` owns FFmpeg invocation, reference
  conversion, resampling, tempo, silence, concatenation, loudness normalization,
  background mixing, and MP3 export.
- `voice_app.paths` owns project-root resolution, reference-file discovery,
  validation, and collision-resistant output names.

## Rendering modes

### Single-pass

The complete script is passed to XTTS once with sentence splitting enabled.
This is the default CLI behavior and the mode used by
`make_session_singlepass.py`.

The optional `peak=0.97` setting is retained for the session wrapper. The CLI
does not add peak or LUFS normalization by default, preserving its prior output
behavior.

### Segmented

The Gradio UI parses the script into lines, synthesizes each spoken unit,
inserts silence, applies tempo per segment, concatenates the result, and then
applies optional loudness normalization and BGM mixing.

### Gradio comparison modes

The UI exposes the shared pipeline as two labels while retaining the original
structured behavior:

- **Natural narration** maps to the single-pass path. The complete original
  script is sent in one synthesis call without application-added pause units,
  punctuation enrichment, or automatic peak/LUFS processing.
- **Structured narration** maps to the segmented path. It keeps line parsing,
  `[PAUSE=x]` markers, optional pause jitter, text enrichment, per-segment
  tempo, loudness normalization, and optional BGM mixing.

Both modes accept the same reference file and language, so the comparison
holds the speaker conditioning inputs constant. The explicit speed control and
optional BGM remain available in either mode.

The pipeline serializes jobs within a process because the XTTS model is shared.
Each render receives a unique output filename and a temporary workspace that is
removed on success or failure.

## Compatibility boundaries

The following supported entry points now use the shared modules:

- `scripts/generate.py`
- `scripts/app.py`
- `scripts/make_session_singlepass.py`
- `scripts/render_full.py`
- `scripts/watch_inputs.py` (optional local automation)

The older segmented renderer, `make_session_xtts.py`, the `pure`/`pure2`
variants, shell launchers, and audio analyzer remain only in the local
workspace as experimental compatibility references. They are ignored by Git
and are not part of the public release.

OpenVoice remains archived experimental work and is deliberately outside this
architecture.

## Audio contract

Intermediate and final WAV files use 24 kHz, mono, PCM16 audio. Reference files
are converted to 16 kHz mono only for the segmented Gradio path, matching its
previous behavior. Background mixing uses an audio timestamp reset with
`asetpts=PTS-STARTPTS`; video-only `setpts` is not used in the audio graph.
