"""Extract an AI4Bharat Indic-TTS checkpoint zip and point its config at local files.

Usage: python -I -X utf8 speech_workers/prepare_indic_tts.py <zip> <models_root>

The official configs reference ``models/v1/<lang>/fastpitch/speakers.pth``; Coqui
resolves that relative to the current directory, so we rewrite it to an absolute
path. The original config is kept as ``config.orig.json``.
"""

from __future__ import annotations

import json
import shutil
import sys
import zipfile
from pathlib import Path


def extract(zip_path: Path, root: Path) -> list[str]:
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
        for name in names:
            if name.startswith(("/", "\\")) or ".." in Path(name).parts or ":" in name:
                raise ValueError(f"unsafe member name in {zip_path.name}")
        zf.extractall(root)
    return sorted({n.split("/")[0] for n in names if "/" in n})


def fix_config(lang_dir: Path) -> None:
    cfg_path = lang_dir / "fastpitch" / "config.json"
    orig = lang_dir / "fastpitch" / "config.orig.json"
    if not orig.exists():
        shutil.copyfile(cfg_path, orig)
    cfg = json.loads(orig.read_text(encoding="utf-8"))
    speakers = (lang_dir / "fastpitch" / "speakers.pth").resolve().as_posix()
    if "speakers_file" in cfg:
        cfg["speakers_file"] = speakers
    cfg.setdefault("model_args", {})["speakers_file"] = speakers
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def slim_checkpoints(lang_dir: Path) -> None:
    """Write inference-only weights (no optimizer, no discriminator).

    The release checkpoints are ~1.6 GB per language because they include the
    optimizer state and the HiFi-GAN discriminators. Inference needs ~280 MB.
    """
    import torch  # imported lazily so extraction works without torch

    fp_src = lang_dir / "fastpitch" / "best_model.pth"
    fp_dst = lang_dir / "fastpitch" / "model_slim.pth"
    if not fp_dst.exists():
        state = torch.load(fp_src, map_location="cpu", weights_only=False)
        torch.save({"model": state["model"]}, fp_dst)
        del state
    voc_src = lang_dir / "hifigan" / "best_model.pth"
    voc_dst = lang_dir / "hifigan" / "generator_slim.pth"
    if not voc_dst.exists():
        state = torch.load(voc_src, map_location="cpu", weights_only=False)
        gen = {k[len("model_g."):]: v for k, v in state["model"].items() if k.startswith("model_g.")}
        # "model_disc" makes Coqui's GAN loader take the generator-only path.
        torch.save({"model": gen, "model_disc": None}, voc_dst)
        del state


def main() -> None:
    zip_path, root = Path(sys.argv[1]), Path(sys.argv[2])
    for lang in extract(zip_path, root):
        fix_config(root / lang)
        slim_checkpoints(root / lang)
        print(f"prepared {lang}")


if __name__ == "__main__":
    main()
