#!/usr/bin/env python3
"""Tests for PR-5 optional TIER_2 saliency adapter contract (stdlib-only)."""
from __future__ import annotations

import copy
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared" / "cli"))
import ainie_layout_diff as ald  # noqa: E402
import ainie_saliency_adapter as asa  # noqa: E402

BEFORE_FIXTURE = REPO / "tests" / "fixtures" / "layout_diff_synthetic_before.json"


class _MockPlugin:
    backend_id = "mock-dvsal"
    model_id = "dvsal-mock-v0"
    dataset_domain = "synthetic_b2b_dashboard"

    def predict(self, screenshot_path: pathlib.Path, out_dir: pathlib.Path, *, assets_root: pathlib.Path) -> dict:
        out_dir.mkdir(parents=True, exist_ok=True)
        out_file = out_dir / "saliency.png"
        out_file.write_bytes(b"\x89PNG\r\n\x1a\nMOCK")
        rel = out_file.relative_to(assets_root).as_posix()
        return asa.build_saliency_ref(
            model_id=self.model_id,
            dataset_domain=self.dataset_domain,
            benchmark_auc=0.79,
            artifact_path=rel,
            assets_root=assets_root,
        )


class TestSaliencyAdapter(unittest.TestCase):
    def test_imports_without_torch_or_numpy(self):
        code = (
            "import sys; sys.modules['torch']=None; sys.modules['numpy']=None; "
            f"sys.path.insert(0, {str(REPO / 'shared' / 'cli')!r}); "
            "import ainie_saliency_adapter as a; "
            "assert a.run_saliency_adapter('none')['status'] == 'NOT_RUN'"
        )
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=10)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_default_none_backend_returns_not_run(self):
        res = asa.run_saliency_adapter("none")
        self.assertEqual(res["status"], "NOT_RUN")
        self.assertEqual(res["tier"], "TIER_2_MODEL_SALIENCY")
        self.assertIsNone(res["saliency_ref"])

    def test_unknown_backend_raises_value_error(self):
        with self.assertRaises(ValueError):
            asa.run_saliency_adapter("dvsal-missing")

    def test_mock_plugin_emits_schema_valid_snapshot_ref(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            shot = root / "before.png"
            shot.write_bytes(b"\x89PNG\r\n\x1a\nSHOT")
            res = asa.run_saliency_adapter(
                "mock-dvsal",
                screenshot_path=shot,
                out_dir=root / "sal",
                assets_root=root,
                registry={"mock-dvsal": _MockPlugin},
            )
            self.assertEqual(res["status"], "OK")
            snap = json.loads(BEFORE_FIXTURE.read_text(encoding="utf-8"))
            snap["saliency_ref"] = res["saliency_ref"]
            self.assertEqual(ald.validate_snapshot(snap, "snap-sal"), [])

    def test_rejects_spoofed_tier_bad_auc_and_unsafe_paths(self):
        base = {
            "tier": "TIER_2_MODEL_SALIENCY",
            "model_id": "m",
            "dataset_domain": "d",
            "benchmark_auc": 0.8,
            "artifact_path": "sal/map.png",
        }
        self.assertEqual(asa.validate_saliency_ref(base), [])

        bad_cases = [
            {"tier": "TIER_1A_ZERO_CONTRACT"},
            {"tier": "REAL_EYE_TRACKING"},
            {"model_id": "   "},
            {"dataset_domain": ""},
            {"benchmark_auc": True},
            {"benchmark_auc": float("nan")},
            {"benchmark_auc": float("inf")},
            {"benchmark_auc": 1.2},
            {"benchmark_auc": -0.1},
            {"artifact_path": "data:image/png;base64,AAA"},
            {"artifact_path": "../escape.png"},
            {"artifact_path": "/abs/path.png"},
            {"artifact_path": "sal\\win.png"},
            {"artifact_path": "sal/map.png?token=1"},
            {"artifact_path": "sal/evil.html"},
            {"artifact_path": "sal/evil.svg"},
            {"artifact_path": "sal/noext"},
            {"artifact_path": "./sal/map.png"},
            {"artifact_path": "sal/./map.png"},
            {"artifact_path": "sal/map.png/"},
            {"artifact_path": "sal//map.png"},
            {"artifact_path": "sal/map.png:stream"},
            {"artifact_path": "sal/map\x01.png"},
            {"artifact_path": "sal/map\x7f.png"},
            {"extra": 1},
        ]
        for patch in bad_cases:
            with self.subTest(patch=patch):
                cand = copy.deepcopy(base)
                cand.update(patch)
                self.assertTrue(asa.validate_saliency_ref(cand), f"should reject {cand}")

        # Omitted benchmark_auc is valid
        no_auc = {k: v for k, v in base.items() if k != "benchmark_auc"}
        self.assertEqual(asa.validate_saliency_ref(no_auc), [])

    def test_rejects_symlink_spoofed_magic_and_bad_assets_root(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            real = root / "real.png"
            real.write_bytes(b"\x89PNG\r\n\x1a\n")
            os.symlink(real, root / "link.png")
            self.assertTrue(asa.validate_safe_artifact_path("link.png", assets_root=root))

            fake_png = root / "fake.png"
            fake_png.write_bytes(b"<script>alert(1)</script>")
            self.assertTrue(asa.validate_safe_artifact_path("fake.png", assets_root=root))

            sym_root = root / "sym_root"
            os.symlink(root, sym_root)
            self.assertTrue(asa.validate_safe_artifact_path("real.png", assets_root=sym_root))
            self.assertTrue(asa.validate_safe_artifact_path("real.png", assets_root=real))

    def test_cli_subcommands_and_nan_rejection(self):
        cli = [sys.executable, str(REPO / "shared" / "cli" / "ainie_saliency_adapter.py")]
        r_list = subprocess.run(cli + ["list-backends"], capture_output=True, text=True, timeout=10)
        self.assertEqual(r_list.returncode, 0)
        self.assertEqual(json.loads(r_list.stdout)["backends"], ["none"])

        r_none = subprocess.run(cli + ["run", "--backend", "none"], capture_output=True, text=True, timeout=10)
        self.assertEqual(r_none.returncode, 0)
        self.assertEqual(json.loads(r_none.stdout)["status"], "NOT_RUN")

        r_bogus = subprocess.run(cli + ["run", "--backend", "bogus"], capture_output=True, text=True, timeout=10)
        self.assertEqual(r_bogus.returncode, 1)
        self.assertEqual(json.loads(r_bogus.stderr)["verdict"], "ERROR")

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            (root / "map.png").write_bytes(b"\x89PNG\r\n\x1a\nOK")
            ok_ref = root / "ok.json"
            ok_ref.write_text(json.dumps({
                "tier": "TIER_2_MODEL_SALIENCY",
                "model_id": "m",
                "dataset_domain": "d",
                "benchmark_auc": 0.78,
                "artifact_path": "map.png",
            }), encoding="utf-8")
            r_ok = subprocess.run(
                cli + ["validate-ref", "--input", str(ok_ref), "--assets-root", str(root)],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
            self.assertEqual(json.loads(r_ok.stdout)["verdict"], "PASS")

            nan_ref = root / "nan.json"
            nan_ref.write_text(
                '{"tier":"TIER_2_MODEL_SALIENCY","model_id":"m","dataset_domain":"d","benchmark_auc":NaN,"artifact_path":"map.png"}',
                encoding="utf-8",
            )
            r_nan = subprocess.run(cli + ["validate-ref", "--input", str(nan_ref)], capture_output=True, text=True, timeout=10)
            self.assertEqual(r_nan.returncode, 1)
            self.assertEqual(json.loads(r_nan.stderr)["verdict"], "ERROR")

            r_dir = subprocess.run(cli + ["validate-ref", "--input", str(root)], capture_output=True, text=True, timeout=10)
            self.assertEqual(r_dir.returncode, 1)
            self.assertEqual(json.loads(r_dir.stderr)["verdict"], "ERROR")


if __name__ == "__main__":
    unittest.main(verbosity=2)
