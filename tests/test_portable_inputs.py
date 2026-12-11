import ast
import json
import os
from pathlib import Path
import pickle
import re
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage, to_tree
from scipy.spatial.distance import squareform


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
            config["dataset"]["pos"],
            [
                str(REPO_ROOT / f"data/base_learning/{name}.pkl")
                for name in ("Archaea", "Bacteria", "Eukaryota", "Viruses")
            ],
        )

    def test_active_learning_config_resolves_released_dataset_layout(self):
        config = ioutils.loadConfig(REPO_ROOT / "train/active_learning/config.json")
        expected_rounds = [
            str(REPO_ROOT / f"data/active_learning/R{round_number}.pkl")
            for round_number in range(1, 6)
        ]

        self.assertEqual(config["dataset"]["train_list"], expected_rounds)
        self.assertEqual(config["dataset"]["val_list"], expected_rounds)
        self.assertEqual(
            config["dataset"]["test"],
            [str(REPO_ROOT / "data/active_learning/active_learning.pkl")],
        )
        self.assertEqual(
            config["active_learning"]["checkpoint"],
            str(REPO_ROOT / "train/base_learning/base_learning.pth"),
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


class TreeNewickTests(unittest.TestCase):
    def test_tree_notebook_preserves_itol_branch_lengths(self):
        tree_nb = json.loads((REPO_ROOT / "notebooks" / "tree.ipynb").read_text(encoding="utf-8"))
        namespace = {"np": np, "to_tree": to_tree}
        exec("".join(tree_nb["cells"][6]["source"]), namespace)
        linkage_to_newick = namespace["linkage_to_newick"]

        # Exact ultrametric matrix: d(A, B) = 0.2, d(A, C) = d(B, C) = 0.8
        dist = np.array(
            [
                [0.0, 0.2, 0.8],
                [0.2, 0.0, 0.8],
                [0.8, 0.8, 0.0],
            ],
            dtype=float,
        )
        Z = linkage(squareform(dist, checks=False), method="average")
        nwk = linkage_to_newick(Z, ["A", "B", "C"], branch_lengths=True)

        # The iTOL display uses half the parent merge distance for each outgoing edge.
        self.assertTrue(nwk.endswith(";"))
        match_c = re.search(r"C:([0-9.]+)", nwk)
        match_a = re.search(r"A:([0-9.]+)", nwk)
        match_b = re.search(r"B:([0-9.]+)", nwk)
        match_internal = re.search(r"\):([0-9.]+)", nwk)
        self.assertIsNotNone(match_c)
        self.assertIsNotNone(match_a)
        self.assertIsNotNone(match_b)
        self.assertIsNotNone(match_internal)
        self.assertAlmostEqual(float(match_a.group(1)), 0.1, places=6)
        self.assertAlmostEqual(float(match_b.group(1)), 0.1, places=6)
        self.assertAlmostEqual(float(match_internal.group(1)), 0.4, places=6)
        self.assertAlmostEqual(float(match_c.group(1)), 0.4, places=6)

        export_cell_src = "".join(tree_nb["cells"][8]["source"])
        self.assertIn("linkage(squareform(paird, checks=False), method=\"average\")", export_cell_src)


class ReleaseHygieneTests(unittest.TestCase):
    def test_notebooks_are_valid_portable_and_clean(self):
        forbidden = re.compile(r"(/home/|/tmp/ipykernel|ionChannel|\bnextstrain\b)")
        for nb_path in sorted((REPO_ROOT / "notebooks").glob("*.ipynb")):
            nb = json.loads(nb_path.read_text(encoding="utf-8"))
            for idx, cell in enumerate(nb["cells"]):
                src = "".join(cell.get("source", []))
                outs = cell.get("outputs", [])
                if cell["cell_type"] == "code":
                    if src.strip() == "":
                        self.assertEqual(outs, [], f"{nb_path.name} cell {idx} is empty with stale outputs")
                    py_lines = [ln for ln in src.splitlines() if not ln.lstrip().startswith(("!", "%"))]
                    compile("\n".join(py_lines), f"{nb_path.name}:cell{idx}", "exec")
                self.assertIsNone(
                    forbidden.search(src),
                    f"{nb_path.name} cell {idx} source contains non-portable reference",
                )
                for out in outs:
                    self.assertNotEqual(
                        out.get("output_type"),
                        "error",
                        f"{nb_path.name} cell {idx} contains error output",
                    )
                    text = "".join(out.get("text", []))
                    if "data" in out:
                        text += "".join(out["data"].get("text/plain", []))
                    self.assertIsNone(
                        forbidden.search(text),
                        f"{nb_path.name} cell {idx} output contains non-portable reference",
                    )

    def test_model_and_callback_regressions(self):
        models_src = (REPO_ROOT / "src" / "models.py").read_text(encoding="utf-8")
        models_tree = ast.parse(models_src)
        method_names = {
            node.name for node in ast.walk(models_tree) if isinstance(node, ast.FunctionDef)
        }
        self.assertIn("on_train_epoch_end", method_names)
        self.assertNotIn("on_training_epoch_end", method_names)
        self.assertNotIn("self.self.", models_src)
        self.assertNotIn("import esm\n", models_src)

        callbacks_src = (REPO_ROOT / "src" / "callbacks.py").read_text(encoding="utf-8")
        self.assertNotIn("torch.Any", callbacks_src)

    def test_checkpoint_loader_regressions(self):
        train_utils_src = (REPO_ROOT / "src" / "trainUtils.py").read_text(encoding="utf-8")
        self.assertIn('"seed": configs["dataset"].get("seed", 1509)', train_utils_src)
        self.assertIn("def _torch_load(", train_utils_src)

    def test_prediction_export_regressions(self):
        test_src = (REPO_ROOT / "scripts" / "test.py").read_text(encoding="utf-8")
        self.assertIn("eval_records = testdata[: args.num]", test_src)
        self.assertIn("index=has_ids", test_src)

    def test_embedding_export_regressions(self):
        embed_src = (REPO_ROOT / "scripts" / "get_embed.py").read_text(encoding="utf-8")
        self.assertIn("np.concatenate([np.atleast_2d(e) for e in embed3], axis=0)", embed_src)
        self.assertIn("-p train/base_learning", embed_src)


if __name__ == "__main__":
    unittest.main()
