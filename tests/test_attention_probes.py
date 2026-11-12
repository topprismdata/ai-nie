#!/usr/bin/env python3
"""Static integrity tests for the attention runtime probes.

The probes themselves must be exercised in a browser (see the run record in
research/literature_audit/AUDIT_SUMMARY.md §10: 9/9 probes × 5 configs PASS).
This suite guards the properties that can be checked without a browser and that
have each already broken once in practice:

  * the probe source parses as a single expression (a lost `};` once made it invalid)
  * every MUST gate's runtime_probe id has an implementation (no orphan declarations)
  * regexes survive the template-literal escaping round trip (a `\\d` → `d` slip
    silently disabled the focus-rule parser)
  * no bare backticks inside the template literal
"""
from __future__ import annotations
import json, pathlib, re, subprocess, sys, unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "shared/cli"))
import ainie_attn_gate as gate

PROBE_FILE = REPO / "tests/attention_probes_src.js"


def probe_source() -> str:
    """Read the emitted probe string through node so escaping is resolved exactly
    as the browser will see it."""
    code = (
        f"import {{ATTENTION_PROBES_SRC as S}} from '{PROBE_FILE}';"
        "process.stdout.write(S);"
    )
    r = subprocess.run(["node", "--input-type=module", "-e", code],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"probe module failed to load: {r.stderr[:400]}")
    return r.stdout


class TestProbeSourceIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = probe_source()

    def test_source_parses_as_expression(self):
        code = (
            f"import {{ATTENTION_PROBES_SRC as S}} from '{PROBE_FILE}';"
            "new Function('return (' + S.trim() + ');');"
            "console.log('OK');"
        )
        r = subprocess.run(["node", "--input-type=module", "-e", code],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[:400])
        self.assertIn("OK", r.stdout)

    def test_every_must_gate_probe_is_implemented(self):
        for g in gate.MUST_GATES:
            pid = g["runtime_probe"]
            self.assertIn(f'"{pid}"', self.src,
                          f"MUST gate {g['gate_id']} declares probe {pid} with no implementation")

    def test_no_orphan_probe_implementations(self):
        implemented = set(re.findall(r'pr\("(attn\.[a-z_]+)"', self.src))
        declared = {g["runtime_probe"] for g in gate.MUST_GATES}
        self.assertEqual(implemented - declared, set(),
                         "probes implemented but not declared by any MUST gate")

    def test_regex_escapes_survive_template_literal(self):
        """A `\\d` written with too few backslashes becomes a literal `d` in the page,
        silently breaking the parser instead of raising."""
        self.assertIn(r"/([\d.]+)px/", self.src, "digit class lost its backslash")
        self.assertIn(r"\b(solid|dashed", self.src, "word boundary lost its backslash")
        self.assertNotIn("/([d.]+)px/", self.src, "unescaped digit class present")

    def test_no_bare_backtick_inside_template(self):
        raw = PROBE_FILE.read_text()
        body = raw.split("export const ATTENTION_PROBES_SRC = `", 1)[1].rsplit("`;", 1)[0]
        self.assertNotIn("`", body, "bare backtick inside template literal terminates it early")

    def test_contrast_thresholds_match_wcag_constants(self):
        """Probe thresholds must equal the gate's independent WCAG constants."""
        self.assertIn("large ? 3 : 4.5", self.src)
        self.assertEqual(gate.WCAG["text_normal"], 4.5)
        self.assertEqual(gate.WCAG["text_large"], 3.0)

    def test_contract_resolution_has_runtime_handle_fallback(self):
        """SPEC_CONFIG is module-scoped in generated prototypes, not a window global."""
        self.assertIn("window.MAPDASH && window.MAPDASH._cfg", self.src)

    def test_focus_probe_checks_declared_rule_not_only_computed(self):
        """:focus-visible does not match under programmatic focus; the probe must also
        read the declared rule, and must parse var()-bearing shorthands."""
        self.assertIn(":focus-visible", self.src)
        self.assertIn("shorthand_parsed", self.src)

    def test_conclusion_probe_distinguishes_kpi_pattern(self):
        self.assertIn("kpi_primary", self.src)
        self.assertIn("verdict_sentence", self.src)


class TestTemplateCrossCheck(unittest.TestCase):
    """container_exists must match real declarations, not bare substrings."""

    def setUp(self):
        self.tmp = pathlib.Path(self.enterContext(__import__("tempfile").TemporaryDirectory())) / "t.html"

    def test_id_declaration_matched(self):
        self.tmp.write_text('<div id="decision-card">x</div>')
        self.assertIs(gate.container_exists(self.tmp, "#decision-card"), True)

    def test_substring_only_not_matched(self):
        self.tmp.write_text('<script>var note = "decision-card is the main area";</script>')
        self.assertIs(gate.container_exists(self.tmp, "#decision-card"), False)

    def test_class_declaration_matched(self):
        self.tmp.write_text('<div class="kpi-val num">46.0</div>')
        self.assertIs(gate.container_exists(self.tmp, ".kpi-val"), True)

    def test_missing_template_returns_none(self):
        self.assertIsNone(gate.container_exists(None, "#x"))
        self.assertIsNone(gate.container_exists(self.tmp.parent / "nope.html", "#x"))

    def test_viewport_fixed_detection(self):
        self.tmp.write_text("<style>html,body{height:100%;overflow:hidden}</style>")
        self.assertTrue(gate.probe_template(self.tmp)["viewport_fixed_workbench"])
        self.tmp.write_text("<style>body{margin:0}</style><div>long page</div>")
        self.assertFalse(gate.probe_template(self.tmp)["viewport_fixed_workbench"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
