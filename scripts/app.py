"""Local Gradio interface for the shared XTTS voice pipeline."""

from __future__ import annotations

from pathlib import Path
import sys

import gradio as gr


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from voice_app.paths import ensure_output_dir
from voice_app.pipeline import NATURAL_NARRATION, STRUCTURED_NARRATION, VoicePipeline


OUT = ensure_output_dir()
PIPELINE = VoicePipeline()  # XTTS remains lazy until the first Generate click.


def generate_audio(
    script_text: str,
    reference_file,
    language: str,
    speed: float,
    bgm_file,
    loudness: float,
    add_random_pauses: bool,
    narration_mode: str = STRUCTURED_NARRATION,
):
    """Generate natural or structured narration with the shared pipeline."""

    if reference_file is None:
        return None, "Please upload a reference voice file (.wav/.mp3/.m4a etc)."

    try:
        natural = narration_mode == NATURAL_NARRATION
        if narration_mode not in {NATURAL_NARRATION, STRUCTURED_NARRATION}:
            return None, f"ERROR: Unsupported narration mode: {narration_mode}"

        result = PIPELINE.render(
            script_text,
            reference_file,
            language=language,
            mode=narration_mode,
            speed=speed,
            output_dir=OUT,
            bgm=bgm_file,
            target_lufs=None if natural else loudness,
            add_random_pauses=False if natural else add_random_pauses,
            prepare_reference=True,
        )
        description = (
            "Natural narration: single-pass, original text, no automatic pauses or punctuation enrichment."
            if natural
            else "Structured narration: segmented synthesis with configurable pauses and loudness normalization."
        )
        logs = [description, *result.logs, f"Reference: {Path(reference_file).name}"]
        if bgm_file:
            logs.append(f"BGM: {Path(bgm_file).name}")
        return str(result.output_path), "\n".join(logs)
    except Exception as exc:
        return None, f"ERROR: {exc}"


EXAMPLE_HI = """अपनी आँखें बंद करें…
धीरे से एक गहरी साँस लें…
और धीरे-धीरे बाहर छोड़ें…

कंधों को ढीला छोड़ दें…
जबड़ा नरम…  माथा शांत…

हर साँस के साथ…  शांति भीतर तक उतर रही है…
[PAUSE=2]
आप सुरक्षित हैं…  शांत हैं…  स्थिर हैं…
"""


with gr.Blocks(title="Voice Studio (XTTS v2)") as demo:
    gr.Markdown("### 🎙️ Voice Studio — XTTS v2 (Local)")
    with gr.Row():
        script = gr.Textbox(label="Script (Hindi/English)", value=EXAMPLE_HI, lines=14)
        ref = gr.Audio(label="Reference Voice (any audio; 6–12s clean is best)", type="filepath")
    with gr.Row():
        bgm = gr.Audio(label="Optional BGM (loops softly)", type="filepath")
        lang = gr.Dropdown(choices=["hi", "en"], value="hi", label="Language")
    with gr.Row():
        speed = gr.Slider(0.5, 2.0, value=0.94, step=0.01, label="Voice Speed (atempo)")
        loud = gr.Slider(-22, -12, value=-16, step=0.5, label="Target Loudness (LUFS)")
        rand_pause = gr.Checkbox(value=True, label="Add natural pause jitter")
    narration_mode = gr.Radio(
        choices=[
            ("Natural narration", NATURAL_NARRATION),
            ("Structured narration (current)", STRUCTURED_NARRATION),
        ],
        value=STRUCTURED_NARRATION,
        label="Narration mode",
        info="Compare one-pass original-text synthesis with segmented pause-aware synthesis.",
    )
    go = gr.Button("Generate")

    out_audio = gr.Audio(label="Result", type="filepath")
    out_logs = gr.Textbox(label="Logs", lines=12)

    go.click(
        fn=generate_audio,
        inputs=[script, ref, lang, speed, bgm, loud, rand_pause, narration_mode],
        outputs=[out_audio, out_logs],
    )

    gr.Markdown(
        "💡 Tips: Use a clean human reference (no music), write short lines with commas/ellipses, "
        "and keep blank lines where you want longer pauses."
    )


demo.queue(max_size=1)

if __name__ == "__main__":
    demo.launch(share=False, server_name="127.0.0.1", server_port=7865)
