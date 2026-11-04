"""Train the ion-channel model from a saved experiment directory.

Usage:
    python scripts/train.py \
        --path train/base_learning \
        --devices 0 \
        --strategy auto

The script reads ``config.json`` from the experiment directory, loads the
pretrained backbone, builds the finetuning model and dataset, and launches
training with PyTorch Lightning.
"""

import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import trainUtils


def parseArgs() -> argparse.Namespace:
    """Parse command line arguments.

    Returns an argparse.Namespace with keys: path, devices, strategy, name, checkpoint.
    """

    parser = argparse.ArgumentParser(
        prog="train.py",
        description="Train the ion-channel model from a configured experiment directory.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        epilog="Example: python scripts/train.py -p train/base_learning -d 0",
    )
    parser.add_argument(
        "-p",
        "--path",
        type=str,
        required=True,
        help="Path to the experiment directory containing config.json.",
    )
    parser.add_argument(
        "-d",
        "--devices",
        type=int,
        nargs="+",
        default=[0],
        help="CUDA device ids used for training.",
    )
    parser.add_argument(
        "-s",
        "--strategy",
        type=str,
        default="auto",
        help="PyTorch Lightning strategy name.",
    )
    parser.add_argument(
        "-n",
        "--name",
        type=str,
        default=None,
        help="Optional run name passed to the trainer.",
    )
    parser.add_argument(
        "-c",
        "--checkpoint",
        type=str,
        default=None,
        help="Optional checkpoint path to resume from.",
    )
    args = parser.parse_args()
    return args


def run() -> None:
    """Execute the full training pipeline.

    Steps:
    - Read `config.json` from the experiment directory
    - Load a pretrained backbone
    - Build the fine-tuning model and dataset
    - Construct the trainer and run `trainer.fit`
    """

    args = parseArgs()
    path = args.path
    with open(os.path.join(path, "config.json"), "r") as f:
        configs = json.load(f)
    json_formatted_str = json.dumps(configs, indent=2)
    print("fetch config from ", os.path.join(path, "config.json"))
    print("--------")
    print("config: ")
    print(json_formatted_str)
    print("--------")
    print("using devices ", args.devices)
    print("using strategy ", args.strategy)
    print("--------")

    # Load pretrained backbone specified in configs. This typically returns
    # a model or weight container used to initialize the downstream model.
    print("load pretrain model")
    pretrain_model = trainUtils.loadPretrainModel(configs)
    # Build the finetuning model (wraps backbone and task-specific heads).
    print("build finetune model")

    model = trainUtils.buildModel(configs, pretrain_model, args.checkpoint)

    # Construct the training dataset described by the config JSON.
    print("load dataset")
    ds = trainUtils.loadDataset(configs)

    # Build the PyTorch Lightning trainer with configured callbacks/loggers.
    print("build trainer")
    trainer = trainUtils.buildTrainer(configs, args)

    # Launch training. If a checkpoint is provided, resume from it.
    print("start training")

    if args.checkpoint is not None:
        model.strict_loading = False
        trainer.fit(model, ds, ckpt_path=args.checkpoint)
    else:
        trainer.fit(model, ds)
    # torch.save(model.state_dict(), path + "parms.pt")


if __name__ == "__main__":
    run()
