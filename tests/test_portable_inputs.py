import json
import os
from pathlib import Path
import pickle
import sys
import tempfile
import unittest

import pandas as pd


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

import ioutils
import testUtils


class ConfigPathTests(unittest.TestCase):
    def test_all_config_paths_resolve_from_project_root(self):
        config = {
            "train": {"logger_path": "logs/base_learning", "seed": 1013},
            "dataset": {
                key: [f"data/{key}/records.pkl"]
                for key in ("pos", "neg", "test", "list", "train_list", "val_list")
            },
            "active_learning": {
                "checkpoint": "train/base_learning/last.ckpt",
                "checkpoint_additional": "",
            },
            "model": {
                "type": "esmc",
                "retrain_classification": "models/retrain.ckpt",
            },
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config_path = root / "config.json"
            config_path.write_text(json.dumps(config), encoding="utf-8")
            other_directory = root / "notebooks"
            other_directory.mkdir()
            previous_directory = Path.cwd()
            try:
                os.chdir(other_directory)
                loaded = ioutils.loadConfig(config_path, project_root=root)
            finally:
                os.chdir(previous_directory)

            self.assertEqual(loaded["train"]["logger_path"], str(root / "logs/base_learning"))
            for key, values in config["dataset"].items():
                self.assertEqual(loaded["dataset"][key], [str(root / values[0])])
            self.assertEqual(
                loaded["active_learning"]["checkpoint"],
                str(root / "train/base_learning/last.ckpt"),
            )
            self.assertEqual(loaded["active_learning"]["checkpoint_additional"], "")
            self.assertEqual(
                loaded["model"]["retrain_classification"], str(root / "models/retrain.ckpt")
            )
            self.assertEqual(loaded["train"]["seed"], 1013)
            self.assertEqual(loaded["model"]["type"], "esmc")

    def test_user_absolute_paths_and_empty_optional_paths_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            checkpoint = root / "custom" / "selected.ckpt"
            config = {
                "dataset": {"pos": [str(root / "custom" / "positive.pkl")]},
                "active_learning": {"checkpoint": str(checkpoint)},
                "model": {"retrain_classification": ""},
            }
            config_path = root / "config.json"
            config_path.write_text(json.dumps(config), encoding="utf-8")
            self.assertEqual(ioutils.loadConfig(config_path), config)

    def test_shipped_config_resolves_independently_of_working_directory(self):
        previous_directory = Path.cwd()
        try:
            os.chdir(REPO_ROOT / "scripts")
            config = ioutils.loadConfig(REPO_ROOT / "train/base_learning/config.json")
        finally:
            os.chdir(previous_directory)
        self.assertEqual(
            config["dataset"]["pos"], [str(REPO_ROOT / "data/base_learning/positive.pkl")]
        )


class StructureTrackTests(unittest.TestCase):
    def test_legacy_key_is_converted(self):
        track = [1, 2, 3]
        sample = {"id": "legacy", "strcture_t": track}
        self.assertIs(ioutils.normalizeStructureTrack(sample), sample)
        self.assertIs(sample["structure_t"], track)
        self.assertNotIn("strcture_t", sample)

    def test_canonical_value_wins_and_normalization_is_idempotent(self):
        track = [1, 2, 3]
        sample = {"structure_t": track, "strcture_t": [9, 9, 9]}
        ioutils.normalizeStructureTrack(sample)
        ioutils.normalizeStructureTrack(sample)
        self.assertEqual(set(sample), {"structure_t"})
        self.assertIs(sample["structure_t"], track)

    def test_records_without_structure_are_unchanged(self):
        sample = {"id": "sequence_only", "seq_t": [0, 1, 2]}
        original = sample.copy()
        ioutils.normalizeStructureTrack(sample)
        self.assertEqual(sample, original)

    def test_pickle_loader_preserves_canonical_track_and_sets_origin(self):
        records = [
            {"id": "legacy", "strcture_t": [1, 2]},
            {"id": "both", "structure_t": [3, 4], "strcture_t": [9, 9]},
            {"id": "sequence_only", "seq_t": [0, 1]},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "records.pkl"
            with path.open("wb") as handle:
                pickle.dump(records, handle)
            loaded = ioutils.loadPickle(path)
        self.assertEqual(loaded[0]["structure_t"], [1, 2])
        self.assertEqual(loaded[1]["structure_t"], [3, 4])
        self.assertTrue(all("strcture_t" not in sample for sample in loaded))
        self.assertTrue(all(sample["origin"] == "records.pkl" for sample in loaded))
        self.assertEqual(loaded[2]["seq_t"], [0, 1])


class PredictionExportTests(unittest.TestCase):
    def test_truncated_prediction_csv_preserves_matching_ids(self):
        records = [{"id": "seq-a"}, {"id": "seq-b"}, {"id": "seq-c"}]
        eval_records = records[:2]
        predictions = pd.DataFrame({"prediction": [0.9, 0.1]})

        exported, has_ids = testUtils.addPredictionIds(predictions, eval_records)
        csv = exported.to_csv(index=has_ids)

        self.assertTrue(has_ids)
        self.assertEqual(csv.splitlines()[0], "id,prediction")
        self.assertEqual(exported.index.tolist(), ["seq-a", "seq-b"])
        self.assertEqual(exported["prediction"].tolist(), [0.9, 0.1])

    def test_prediction_csv_without_input_ids_has_no_index_column(self):
        predictions = pd.DataFrame({"prediction": [0.9, 0.1]})

        exported, has_ids = testUtils.addPredictionIds(predictions, [{}, {}])

        self.assertFalse(has_ids)
        self.assertEqual(exported.to_csv(index=has_ids).splitlines()[0], "prediction")

    def test_prediction_id_count_mismatch_is_rejected(self):
        predictions = pd.DataFrame({"prediction": [0.9]})

        with self.assertRaisesRegex(ValueError, "predictions=1, IDs=2"):
            testUtils.addPredictionIds(predictions, [{"id": "seq-a"}, {"id": "seq-b"}])


if __name__ == "__main__":
    unittest.main()
