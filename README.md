# polyberg-core

The shared data contract for the Polyberg system. Pure Python, zero runtime
dependencies, exhaustively tested. The workbench (`polyberg`), the ledger
(`polyberg-polygraph`) and the source-scorer (`polyberg-prophet`) all import
from here so they speak one vocabulary and score with one engine.

## What's in it

**`polyberg_core.taxonomy`** — the enums all three apps agree on:

| Enum | Purpose |
|---|---|
| `OracleType` | `DATA` / `SUBJECTIVE` / `HYBRID` — the post-mortem's headline edge variable. |
| `ThesisBucket` | Coarse trade theme; fixes the registry's single-value `thesis_bucket`. |
| `Project` | Verbatim from Polygraph's `PROJECTS`. |
| `ExitReason` | **New.** Why a position closed — separates structural (forced-liquidity) from tactical losses. |
| `Assistant` / `Attribution` | Verbatim from Polygraph. |

`Project`, `Assistant` and `Attribution` are kept byte-for-byte in sync with
`polyberg-polygraph/ledger/enums.py`; `tests/test_taxonomy.py` fails loudly if
either side drifts.

**`polyberg_core.scoring`** — the primitives that make "one professional
project" true by scoring sources, decisions and assistants with the same math:

- `summarize_beta_binomial` — shrunk hit-rate + credible interval (lifted
  verbatim from Prophet; Prophet now re-exports it from here).
- `brier_score`, `brier_decomposition` (Murphy 1973: reliability / resolution /
  uncertainty), `calibration_curve`.

Calibration (reliability) and discrimination (resolution) are reported
separately and never collapsed into a single number — a deliberate constraint.

## Install (Option A: shared lib)

```bash
pip install -e .            # this package
pip install -e ../polyberg-core   # from a consuming repo's venv
```

## Test

```bash
pip install -e .[dev]
pytest
```

> No GUI, so no screenshots — this is a library, not an app.
