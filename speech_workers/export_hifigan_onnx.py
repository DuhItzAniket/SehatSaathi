"""Export the Indic-TTS HiFi-GAN generators to ONNX for faster CPU vocoding.

  .venv-tts/Scripts/python.exe speech_workers/export_hifigan_onnx.py [hi kn ta te en]

Writes data/models/indic-tts/<lang>/hifigan/generator.onnx (weight norm already removed),
then checks the ONNX output against PyTorch on a random mel and prints the speed of both.
The worker uses the ONNX file when it exists (SEHAT_TTS_VOCODER=torch forces PyTorch).
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("USE_TF", "0")
os.environ.setdefault("TRANSFORMERS_NO_TF", "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MODELS = Path(os.environ.get("SEHAT_TTS_MODELS", str(ROOT / "data" / "models" / "indic-tts")))


def export(lang: str) -> dict:
    import logging

    import onnxruntime as ort
    import torch
    from TTS.utils.synthesizer import Synthesizer

    logging.getLogger("TTS").setLevel(logging.ERROR)
    d = MODELS / lang / "hifigan"
    fp = MODELS / lang / "fastpitch"
    syn = Synthesizer(tts_checkpoint=str(fp / "model_slim.pth"), tts_config_path=str(fp / "config.json"),
                      vocoder_checkpoint=str(d / "generator_slim.pth"), vocoder_config=str(d / "config.json"),
                      use_cuda=False)
    gen = syn.vocoder_model.model_g.eval()
    pad = int(getattr(gen, "inference_padding", 0))
    out = d / "generator.onnx"
    dummy = torch.randn(1, 80, 120)
    with torch.inference_mode():
        torch.onnx.export(gen, (dummy,), str(out), input_names=["mel"], output_names=["wav"],
                          dynamic_axes={"mel": {2: "frames"}, "wav": {2: "samples"}}, opset_version=17,
                          do_constant_folding=True, dynamo=False)
    (d / "generator.onnx.json").write_text(json.dumps({"inference_padding": pad}), encoding="utf-8")

    so = ort.SessionOptions()
    so.intra_op_num_threads = 8
    so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    sess = ort.InferenceSession(str(out), so, providers=["CPUExecutionProvider"])
    mel = np.random.randn(1, 80, 500).astype(np.float32) * 0.5 - 2
    torch.set_num_threads(8)
    with torch.inference_mode():
        ref = gen(torch.from_numpy(mel)).numpy()
        t0 = time.perf_counter()
        gen(torch.from_numpy(mel))
        t_torch = time.perf_counter() - t0
    onnx_out = sess.run(None, {"mel": mel})[0]
    t0 = time.perf_counter()
    sess.run(None, {"mel": mel})
    t_onnx = time.perf_counter() - t0
    err = float(np.max(np.abs(ref - onnx_out)))
    audio_s = ref.shape[-1] / syn.output_sample_rate
    return {"language": lang, "max_abs_diff": err, "audio_s": round(audio_s, 2),
            "torch_s": round(t_torch, 3), "onnx_s": round(t_onnx, 3), "padding": pad}


if __name__ == "__main__":
    langs = sys.argv[1:] or ["hi", "kn", "ta", "te"]
    for lang in langs:
        print(json.dumps(export(lang)), flush=True)
