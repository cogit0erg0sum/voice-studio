# Third-party notices

The MIT license in LICENSE applies only to the original Voice Studio source
code in this repository. It does not relicense the model, generated audio,
external executables, or third-party packages.

## Runtime software

- **Coqui TTS 0.21.3** — Mozilla Public License 2.0 (MPL-2.0).
  [Upstream license](https://github.com/coqui-ai/TTS/blob/dev/LICENSE.txt)
- **XTTS v2 model** — Coqui Public Model License 1.0.0 (CPML). The model and
  its outputs are restricted to non-commercial use under the model terms.
  [Model card](https://huggingface.co/coqui/XTTS-v2) ·
  [Model license](https://huggingface.co/coqui/XTTS-v2/blob/main/LICENSE.txt)
- **PyTorch 2.5.1** — BSD-3-Clause for the PyTorch project, with additional
  notices for bundled components where applicable.
  [Upstream license information](https://github.com/pytorch/pytorch/blob/main/pyproject.toml)
- **Gradio 3.50.2** — Apache License 2.0.
  [Upstream license](https://github.com/gradio-app/gradio/blob/main/LICENSE)
- **NumPy 1.22.0** — modified BSD license.
  [Project license information](https://numpy.org/about/)
- **SoundFile 0.13.1** — BSD-3-Clause. Its bundled or system libsndfile
  dependency is separately LGPL-licensed.
  [Upstream project](https://github.com/bastibe/python-soundfile)
- **pydub 0.25.1** — MIT.
  [Upstream license](https://github.com/jiaaro/pydub/blob/master/LICENSE)
- **pyloudnorm 0.1.1** — MIT.
  [Upstream project](https://github.com/csteinmetz1/pyloudnorm)
- **Rich 14.2.0** — MIT.
  [Upstream license](https://github.com/Textualize/rich/blob/main/LICENSE)
- **watchdog 6.0.0** — Apache License 2.0.
  [Upstream notice](https://github.com/gorakhargosh/watchdog/blob/master/COPYING)
- **matplotlib 3.8.4** — matplotlib license and bundled-component notices
  apply if the optional analyzer is used locally.

## FFmpeg

FFmpeg is an external system executable and is not distributed in this
repository. FFmpeg is primarily LGPL 2.1-or-later, but optional GPL
components can change the licensing of a particular build.
[FFmpeg legal information](https://ffmpeg.org/legal.html)

Use a system build whose licensing is appropriate for your distribution. This
portfolio release does not bundle, modify, or redistribute FFmpeg binaries.

## Archived OpenVoice work

OpenVoice is intentionally excluded from the public release. The local
archived copy is preserved outside Git and should be reviewed separately if it
is ever distributed. The upstream project states that OpenVoice V1/V2 are MIT
licensed, subject to its own notices and dependencies:
[OpenVoice license](https://github.com/myshell-ai/OpenVoice/blob/main/LICENSE)
