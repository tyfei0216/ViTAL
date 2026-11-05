import json
from pathlib import Path
import pickle
import re

import pandas as pd

re1 = re.compile(r"[-*\s]")
re2 = re.compile(r"[-* Xx.\s]")
re3 = re.compile(r"^[ACDEFGHIKLMNPQRSTVWYacdefghiklmnpqrstvwyXx -*.]*$")
re4 = re.compile(r"[^ACDEFGHIKLMNPQRSTVWYacdefghiklmnpqrstvwy]")


def loadConfig(path, project_root=None):
    """Load a config, resolving its file paths relative to the repository root.

    Explicit absolute paths are also accepted in user-supplied configurations.
    Empty optional checkpoint paths remain empty.
    """
    root = (
        Path(project_root).resolve()
        if project_root is not None
        else Path(__file__).resolve().parents[1]
    )
    with open(path, encoding="utf-8") as handle:
        configs = json.load(handle)

    def resolve(value):
        if not value:
            return value
        value = Path(value).expanduser()
        return str(value if value.is_absolute() else root / value)

    train = configs.get("train", {})
    if "logger_path" in train:
        train["logger_path"] = resolve(train["logger_path"])

    dataset = configs.get("dataset", {})
    for key in ("pos", "neg", "test", "list", "train_list", "val_list"):
        if key in dataset:
            dataset[key] = [resolve(value) for value in dataset[key]]

    active_learning = configs.get("active_learning", {})
    for key in ("checkpoint", "checkpoint_additional"):
        if key in active_learning:
            active_learning[key] = resolve(active_learning[key])

    model = configs.get("model", {})
    if "retrain_classification" in model:
        model["retrain_classification"] = resolve(model["retrain_classification"])

    return configs


def normalizeStructureTrack(sample):
    """Normalize an old structure-track key in place, preserving canonical data."""
    legacy_key = "strcture_t"
    if legacy_key in sample:
        legacy_track = sample.pop(legacy_key)
        sample.setdefault("structure_t", legacy_track)
    return sample


def loadPickle(path):
    """Load dataset records and normalize their structure-track field names."""
    with open(path, "rb") as handle:
        data = pickle.load(handle)
    for sample in data:
        sample["origin"] = Path(path).name
        normalizeStructureTrack(sample)
    return data


def parseline(line, remove="all"):
    try:
        if isinstance(line, bytes):
            line = line.decode("utf-8").strip()
    except:
        return None
    if line.startswith(">"):
        return line
    if remove == "all":
        line = re4.sub("", line)
    elif remove == "whitespaces":
        line = re1.sub("", line)
    elif remove == "none":
        pass
    else:
        raise NotImplementedError
    return line


# inspired by esm.data.readfasta
def readFasta(path, to_upper=True, remove="whitespaces", truclength=1500, checkseq=re3):

    if checkseq is not None:
        assert isinstance(checkseq, re.Pattern)

    with open(path, "rb") as f:
        line = None
        seq = []
        for t in f:
            t = parseline(t, remove=remove)
            if t is None:
                line = None
                continue

            if line is None:
                if t.startswith(">"):
                    line = t[1:]
                continue

            if t.startswith(">"):
                s = "".join(seq)
                seq = []
                if len(s) > 0:
                    if to_upper:
                        s = s.upper()
                    if truclength is not None:
                        s = s[:truclength]
                    yield line, s
                line = t[1:]
                continue

            if checkseq is not None:
                if not checkseq.match(t):
                    line = None
                    seq = []
                    continue

            seq.append(t)

        s = "".join(seq)
        seq = []
        if len(s) > 0:
            if to_upper:
                s = s.upper()
            if truclength is not None:
                s = s[:truclength]
            yield line, s


def readNCBICsv(
    path, to_upper=True, remove="whitespaces", truclength=1500, checkseq=re3
):
    if checkseq is not None:
        assert isinstance(checkseq, re.Pattern)

    entries = []
    df = pd.read_csv(path, header=0)
    for i, r in df.iterrows():
        if len(str(r["translation"])) > 5:
            s = parseline(str(r["translation"]), remove=remove)
            if checkseq is not None:
                if not checkseq.match(s):
                    continue
            if to_upper:
                s = s.upper()
            if truclength is not None:
                s = s[:truclength]
            if "definition" in df.columns:
                defination = r["definition"]
            else:
                defination = ""
            entries.append(((r["protein_id"], defination, r["organism"]), s))

    return entries
