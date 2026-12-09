"""

Extract embeddings for a single checkpoint and a single input dataset.

Example:
    python scripts/get_embed.py -p train/base_learning -i example.pkl -c example.ckpt
"""

import argparse
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import torch
from torch.utils.data import DataLoader

import testUtils
import trainUtils
import VirusDataset
import ioutils


def parse_args():
    parser = argparse.ArgumentParser(
        prog="get_embed.py",
        description="Extract embeddings from a single checkpoint and input pickle.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "-p",
        "--path",
        type=str,
        required=True,
        help="Experiment directory containing config.json and checkpoint.",
    )
    parser.add_argument(
        "-i",
        "--input",
        required=True,
        help="Path to input pickle dataset (produced by feature extraction).",
    )
    parser.add_argument(
        "-c",
        "--checkpoint",
        required=True,
        help="Path to the checkpoint file. The experiment directory supplies config.json.",
    )
    parser.add_argument(
        "-d",
        "--device",
        type=int,
        default=0,
        help="CUDA device id to use (e.g., 0).",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Optional output CSV file path. If omitted, a name is derived from the checkpoint and input.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    ckpt_path = args.checkpoint
    p = args.path or "."
    config_path = os.path.join(p, "config.json")
    if not os.path.exists(config_path):
        raise FileNotFoundError(
            f"config.json not found in the experiment directory: {config_path}"
        )

    configs = ioutils.loadConfig(config_path)

    pretrain_model = trainUtils.loadPretrainModel(configs)
    # buildModel accepts an optional checkpoint path and will load weights
    model = trainUtils.buildModel(configs, pretrain_model, ckpt_path)

    device = torch.device(
        f"cuda:{args.device}" if torch.cuda.is_available() else "cpu"
    )
    model.to(device)
    model.eval()

    test = trainUtils.loadPickle(args.input)
    test_set = VirusDataset.ESM3MultiTrackDatasetTEST(test, tracks=["seq_t"])
    dl = DataLoader(test_set, batch_size=1, shuffle=False)

    # prefer using model.esm_model when available
    esm_model = getattr(model, "esm_model", model)
    embed3, _ = testUtils.getEmbeddings(esm_model, dl, device, 500000, "esmc", "mean")
    if embed3:
        matrix = np.concatenate([np.atleast_2d(e) for e in embed3], axis=0)
    else:
        matrix = np.empty((0, 0))

    if args.output is not None:
        out_path = args.output
    else:
        ckpt_base = os.path.basename(ckpt_path)
        ckpt_base = ckpt_base[: ckpt_base.rfind(".")] if "." in ckpt_base else ckpt_base
        inp_base = os.path.basename(args.input)
        inp_base = inp_base[: inp_base.rfind(".")] if "." in inp_base else inp_base
        out_path = os.path.join(p, f"{ckpt_base}_{inp_base}.csv")

    print("saving embeddings to", out_path)
    np.savetxt(out_path, matrix, delimiter=",")


if __name__ == "__main__":
    main()
