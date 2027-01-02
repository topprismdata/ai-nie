# S2: UI Base Spec v2.0.0 Enterprise 2B Tokens Implementation Plan

**Goal:** Add B2B enterprise structural tokens (`shell`, `density_modes`, `data_table`, `elevation`, `states`) to `shared/ui/ui_base_spec.json` (`v1.2.0` -> `v2.0.0`) aligned with L0 `AINIE-ONT-B2B-V1` width budgets and verified against WCAG 2.2 AA contrast thresholds.

**Files:**
- Modify: `shared/ui/ui_base_spec.json`
- Create: `tests/test_ui_base_spec_v2.py`

**Verification:**
- `python3 tests/test_ui_base_spec_v2.py` (RED before, GREEN after).
- Full regression across all 20 suites: `for t in tests/test_*.py; do python3 "$t"; done`.
