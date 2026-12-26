# GNN conformance gate

The mean-field VMP Normal model in
[`../specs/normal_vmp.gnn.md`](../../specs/normal_vmp.gnn.md) is declared in
[Generalized Notation Notation](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation)
(GNN). It is the single source of truth for the notebook, the Julia test suite,
and the validation gate. This page explains how the gate proves that the
document and its readers agree.

## The pin

[`../specs/gnn-pin.json`](../../specs/gnn-pin.json) is the canonical pin record,
schema `gnn-importer-pin/v1`. It records the
repository, tag `v6.0.0`, commit `fe5f9cc0d717e71e3855e0029843da4cc98ef3d4`,
GNN language version, recording date, and the SHA-256 digests of six parser
files. The validator reads these exact filenames; it does not enumerate the
directory. Bumping the pin is a deliberate paired change: update the commit and
the parser digests together, then re-run the gate. The isolated parser runtime
installs those exact helper dependencies from
[`specs/gnn-runtime-requirements.txt`](../../specs/gnn-runtime-requirements.txt)
under `--require-hashes`; the parser distribution itself is installed with
`--no-deps`.

[`../.github/GNN.md`](../../.github/GNN.md) is the short pointer: it names the pin
file, the revision, the job, and what the job parses. This page is the long form.

## Three independent readers

The gate compares the same declared scalars read three ways:

1. the **pinned upstream parser**, run in a subprocess through
   [`../scripts/gnn_parser_probe.py`](../../scripts/gnn_parser_probe.py), the only
   module that imports the upstream `gnn` package;
2. the **regular-expression reader** inside
   [`../scripts/validate_gnn_spec.py`](../../scripts/validate_gnn_spec.py);
3. the **dependency-free Julia reader** in
   [`../src/spec_reader.jl`](../../src/spec_reader.jl), also included by the notebook
   and the test suite.

Agreement covers the settings consumed by the reader. It does not execute the
notebooks or establish posterior or retained-output parity.

## Verified source and digest checks

The validator accepts either a GNN git checkout or an installed pinned runtime:

- `--gnn-root` or `GNN_ROOT` — materializes the pinned commit with
  `git archive` and verifies every recorded parser digest. The live working tree
  is never imported.
- `--gnn-runtime` or `GNN_RUNTIME_PYTHON` — an interpreter whose `gnn` package is
  installed at the pinned revision; the distribution version and installed parser
  file digests are verified.

A sole explicit `--gnn-root` or `--gnn-runtime` wins over inherited source
selectors; specifying both is an argparse usage error. With neither explicit
selector, `GNN_RUNTIME_PYTHON` precedes `GNN_ROOT`. Invalid explicit sources
never fall back. `--python` or `GNN_PYTHON` selects a checkout's interpreter.

The Julia reader is selected with `--julia` or `JULIA_BIN`. Observation count,
iteration count, and seed are parsed from authored tokens exactly: integer
decimal/exponent spellings are accepted; fractions, nonfinite values, and
out-of-`Int` values are rejected with field/path/token diagnostics.

Git archives and extracted pinned source live only for the validator's owned
workspace; caller-owned trees remain intact on success and failure.

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Pass: the document conforms and the readers agree. |
| `1` | Recognized authored/configuration or conformance failure, with a failure receipt. |
| `2` | The pinned runtime, pinned checkout, or requested Julia reader is unavailable. The check was **not run**, never a pass. |

In JSON mode, stdout is one whole receipt object matching the saved receipt,
without human success prose. Pre-probe failures retain null unavailable parser
metadata. Genuine unavailability writes no new validation receipt: use a fresh
destination rather than trusting an old file. Ordinary argparse usage errors
also normally exit `2`, but are invocation errors, not validation receipts.
Unexpected programming/protocol failures remain visible.

## Run it locally

`./run.sh gnn` is the arm configured in the CI workflow. The validator starts
a separate pinned parser runtime, which needs Python 3.12 through 3.14 and
GNN's installed dependencies even when the source comes from a local Git
checkout. A local checkout must contain the pinned commit. The branch checked
out in that repository can be any branch.

The gate also needs Julia for the independent reader. CI provisions Python
3.12 and Julia 1.13. The arm selects a parser runtime in this order:

1. `$GNN_RUNTIME_PYTHON` — an interpreter whose `gnn` package is installed at the
   pinned revision;
2. `$GNN_ROOT` with `${GNN_PYTHON:-python3}` — a GNN checkout, archived at the
   pinned commit and digest-verified;
3. no override — a runtime provisioned from the pin into
   `_build/gnn-runtime` with `uv` (network access on the first run, cached
   afterwards by the parser commit and the SHA-256 digest of the runtime
   requirements file).

```sh
./run.sh gnn

# Equivalently, with an existing pinned runtime:
GNN_RUNTIME_PYTHON=/path/to/venv/bin/python ./run.sh gnn

# Or with a local GNN checkout:
GNN_ROOT=/path/to/Generalized_Notation_Notation \
GNN_PYTHON=/path/to/parser-runtime/bin/python \
  ./run.sh gnn
```

The validator also requires the pin's `language_version` to equal the language
version the pinned parser reports for the document (`language-version-mismatch`),
and the arm finishes with the validator's offline unit tests
(`test/test_validate_gnn_spec.py`, standard library, no network). The underlying
validator invocation is
`python3 scripts/validate_gnn_spec.py --gnn-runtime <python> --julia julia --json`
(or `--gnn-root <dir> --python <python>`).

## How CI runs it

The job key is `gate`; its display name is
`gates (julia 1.13, python 3.12)`, and both live in
[`../.github/workflows/ci.yml`](../../.github/workflows/ci.yml). The workflow does
not use the `ActiveInferenceInstitute/.github` composite action; it pins
`astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951` with uv `0.13.7`
and relies on [`../uv.toml`](../../uv.toml) (`required-version = ">=0.13.7,<0.15"`).
Notebook execution uses the pinned `nbconvert==7.18.0`
([`specs/notebook-runtime-requirements.txt`](../../specs/notebook-runtime-requirements.txt))
and IJulia `1.34.4`. It then calls
`./run.sh gnn`, which provisions a Python 3.12 runtime from the pin, runs the
validator, and asserts the installed `gnn` version equals the pin's tag without
the leading `v`. The validator already enforces that version equality, so the
workspace does not repeat the check in a second step. The measured arm wall time
is in [`gate-timings.md`](../operations/gate-timings.md).

## Scope

The gate covers the declared model name, variables and dimensions, connection
graph, declared scalars, mean-field equations, ontology annotations, and the
pinned semantic validator and consistency checker. It also checks that the
notebooks keep pointing at their canonical GNN documents. The Beta–Bernoulli
coin model used by `00_intro.ipynb` is not declared here; its canonical document
is `specs/coin_flip.gnn.md` in [ActInf_RxInfer](https://github.com/ActiveInferenceInstitute/ActInf_RxInfer).

The Normal notebook executes the model through RxInfer and consumes the
declared parameters directly. The [notebook guide](../guides/notebooks.md)
explains how to run that implementation. The
[operations guide](../operations/README.md) distinguishes the parser,
native inference, and headless notebook results.
