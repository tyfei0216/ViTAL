"""Generate ESMC sequence features for FASTA inputs and store them as a pickle.

Usage:
    python scripts/esmc_feature.py \
        --fasta data/Viruses.fasta \
        --save data/Viruses.esmc.pkl \
        --model esmc_600m \
        --device 0

The script reads sequences from a FASTA file, skips entries longer than the
configured length threshold, encodes each remaining sequence with ESMC, and
serializes the resulting feature list to the output path.
"""

import argparse
import os
from pathlib import Path
import pickle
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

os.environ["TOKENIZERS_PARALLELISM"] = "true"

import torch
from esm.models.esmc import ESMC
from esm.sdk.api import ESMProtein
from tqdm import tqdm

import ioutils


def ParseArgs() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="esmc_feature.py",
        description="Extract ESMC embeddings from protein sequences in a FASTA file.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        epilog="Example: python scripts/esmc_feature.py -f data/Viruses.fasta -s data/Viruses.esmc.pkl",
    )
    parser.add_argument(
        "-m",
        "--model",
        type=str,
        default="esmc_600m",
        help="ESMC model name to load.",
    )
    parser.add_argument(
        "-f",
        "--fasta",
        type=str,
        required=True,
        help="Path to the input FASTA file.",
    )
    parser.add_argument(
        "-s",
        "--save",
        type=str,
        required=True,
        help="Path to the output pickle file.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=1509,
        help="Random seed used before encoding each sequence.",
    )
    parser.add_argument(
        "--lengthThres",
        type=int,
        default=1498,
        help="Skip sequences whose length exceeds this threshold.",
    )
    parser.add_argument(
        "-d",
        "--device",
        type=int,
        default=0,
        help="CUDA device index used for inference.",
    )
    args = parser.parse_args()
    return args


def main() -> None:
    args = ParseArgs()
    if not torch.cuda.is_available():
        raise RuntimeError("ESMC feature extraction requires a CUDA-capable GPU")
    if args.model == "esmc_600m":
        model = ESMC.from_pretrained("esmc_600m")
    else:
        raise NotImplementedError(f"Unsupported ESMC model: {args.model}")

    device = torch.device(f"cuda:{args.device}")
    print(f"running on {device}")
    model = model.to(device)

    seqss = list(ioutils.readFasta(args.fasta))

    allres = []
    failed = 0
    with torch.no_grad():
        for seq in tqdm(seqss):
            if len(seq[1]) > args.lengthThres:
                continue
            try:
                torch.manual_seed(args.seed)
                protein = ESMProtein(sequence=seq[1])
                res = model.encode(protein)
                allres.append(
                    {
                        "randomseed": args.seed,
                        "model": args.model,
                        "id": seq[0],
                        "ori_seq": seq[1],
                        "seq_t": res.sequence.cpu().numpy(),
                    }
                )
            except Exception as exc:
                failed += 1
                print(f"Skipping {seq[0]!r}: {exc}", file=sys.stderr)

    print(f"Encoded {len(allres)} of {len(seqss)} sequences; {failed} failed")
    output_path = Path(args.save)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("wb") as f:
        pickle.dump(allres, f)


if __name__ == "__main__":
    main()
