# Active Inference Implementations

[![License: CC BY 4.0](https://img.shields.io/badge/License-CC%20BY%204.0-blue)](LICENSE)
[![Made with Julia](https://img.shields.io/badge/Made%20with-Julia-9558B2)](https://julialang.org)

Educational notebooks exploring probabilistic inference and active inference
implementations, maintained by the [Active Inference Institute](https://www.activeinference.org).

This repository collects working computational implementations — currently a
set of [RxInfer.jl](https://docs.rxinfer.com/stable/) tutorials demonstrating
Bayesian inference on factor graphs by message passing. The notebooks are
intended as hands-on learning material: each one is self-contained, seeded for
reproducibility, and builds on the previous one.

## Contents

- [Repository contents](#repository-contents)
- [Canonical models elsewhere in the fleet](#canonical-models-elsewhere-in-the-fleet)
- [Prerequisites](#prerequisites)
- [Getting started](#getting-started)
- [Verification](#verification)
- [Documentation](docs/README.md)
- [Contributing](#contributing)
- [Citation](#citation)
- [License](#license)
- [InstituteOS sidecar](#instituteos-sidecar)

## Repository contents

| Notebook | Topic |
| --- | --- |
| [RxInfer.jl/00_intro.ipynb](RxInfer.jl/00_intro.ipynb) | Getting started with RxInfer.jl: inferring the bias of a coin with a Beta–Bernoulli model, building the same posterior by hand from individual messages, and scaling up the dataset |
| [RxInfer.jl/01_message_passing.ipynb](RxInfer.jl/01_message_passing.ipynb) | Exploring message-passing schemes: mean-field variational message passing (VMP) for the mean and the precision of a Normal model, read from its Generalized Notation Notation document |

| Path | Contents |
| --- | --- |
| [specs/normal_vmp.gnn.md](specs/normal_vmp.gnn.md) | Generalized Notation Notation (GNN) document declaring the mean-field VMP model: the single source of truth for the priors, the data statistics, the observation count, the iteration count, and the seed |
| [specs/gnn-pin.json](specs/gnn-pin.json) | The upstream GNN revision the document is validated against (tag, commit, and SHA-256 digests of the parser files) |
| [specs/gnn-runtime-requirements.txt](specs/gnn-runtime-requirements.txt) | Exact versions and hashes of the helper dependencies installed with the pinned parser |
| [specs/notebook-runtime-requirements.txt](specs/notebook-runtime-requirements.txt) | Hash-locked `nbconvert` and dependencies for headless execution |
| [src/spec_reader.jl](src/spec_reader.jl) | Dependency-free reader of the committed GNN document, used by the notebook, the test suite, and the validation gate |
| [scripts/validate_gnn_spec.py](scripts/validate_gnn_spec.py) | Validation gate: parses the document with the pinned GNN parser and compares the three readers of the declarations |
| [scripts/gnn_parser_probe.py](scripts/gnn_parser_probe.py) | The pinned-parser probe run in a subprocess by the validation gate |
| [test/runtests.jl](test/runtests.jl) | Test suite: declared scalars, data reproducibility, and the recovered posterior statistics |
| [Project.toml](Project.toml) | The notebook environment |
| [docs/README.md](docs/README.md) | Documentation index: repository layout, notebook guide, and the GNN conformance gate |

## Canonical models elsewhere in the fleet

`RxInfer.jl/00_intro.ipynb` uses the Beta-Bernoulli coin model. Its canonical
GNN document is
[`specs/coin_flip.gnn.md`](https://github.com/ActiveInferenceInstitute/ActInf_RxInfer/blob/main/specs/coin_flip.gnn.md)
in the [ActInf_RxInfer](https://github.com/ActiveInferenceInstitute/ActInf_RxInfer)
repository, which also implements that model as a Julia package. This repository
keeps the walkthrough and does not declare a second copy of that model; the
notebook links to the canonical document, and the file declaring the model is
validated there.

The [downstream adoption guide](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/fe5f9cc0d717e71e3855e0029843da4cc98ef3d4/docs/gnn/integration/downstream_adoption.md) is available at the same GNN v6.0.0 revision as the [parser pin](specs/gnn-pin.json).

## Prerequisites

- [Julia](https://julialang.org/downloads/) 1.13 — the notebooks were refreshed
  against RxInfer 6 and are executed on Julia 1.13 by the local gate. The `[compat]` bounds
  in `Project.toml` follow the notebook dependencies (RxInfer 6 supports Julia
  1.10 and newer).
- [Jupyter](https://jupyter.org/install) with the
  [IJulia](https://github.com/JuliaLang/IJulia.jl) kernel.
- The Julia packages in [Project.toml](Project.toml):
  [RxInfer.jl](https://docs.rxinfer.com/stable/), `Distributions`, `Random`,
  and `Plots`.

## Getting started

```sh
git clone https://github.com/ActiveInferenceInstitute/ActiveInferenceImplementations.git
cd ActiveInferenceImplementations
julia --project=. -e 'using Pkg; Pkg.instantiate()'
```

Provision the hash-locked Python runtime and the checkout-local IJulia 1.34.4
kernel with `./run.sh setup`. The `julia-1.13` kernelspec lives in
`_build/jupyter`, and `--project=@.` selects the committed `Project.toml`.
Run the following from this repository's root to use the kernel in JupyterLab:

```sh
./run.sh setup
JUPYTER_PATH="$PWD/_build/jupyter${JUPYTER_PATH:+:$JUPYTER_PATH}" jupyter lab
```

Open the notebooks under `RxInfer.jl/`. The headless `./run.sh notebooks` arm
selects this checkout's kernel automatically.

## Verification

[`run.sh`](run.sh) is the single gate entry point. Every arm is separately
runnable, and `.github/workflows/ci.yml` calls the same arms, so a local run and
CI cannot diverge. Hosted GitHub Actions is currently unavailable for the
organization, so the workflow does not run; the evidence for a change is a
local `./run.sh gate` (every arm, failures aggregated):

```sh
./run.sh setup        # Julia environment, notebook runtime, IJulia kernel
./run.sh lint         # Julia parse, Python compile, JSON validity, shell syntax
./run.sh test-fast    # static gates only; no RxInfer, no inference (default arm)
./run.sh test         # full suite, includes the static gates
./run.sh docs         # links, timing table and Normal evidence
./run.sh gnn          # GNN conformance against specs/gnn-pin.json
./run.sh contract     # Education bundle, using the canonical courses checker
./run.sh notebooks    # execute both notebooks into _build/executed
./run.sh gate         # every gate arm, failures aggregated
```

`./run.sh` with no argument runs `test-fast`. The measured wall time and test
count of each arm live in [`docs/operations/gate-timings.md`](docs/operations/gate-timings.md), which
`python3 scripts/measure_gates.py` generates and `./run.sh docs` checks.

The GNN validation needs a runtime with the pinned GNN distribution
(`GNN_RUNTIME_PYTHON`), a GNN git checkout (`GNN_ROOT` with `GNN_PYTHON`), or
network access so `./run.sh gnn` can provision one from the pin into
`_build/gnn-runtime`. Without a source it exits `2` and prints that the check was
not run; that is not a pass. The pin is recorded in
[`specs/gnn-pin.json`](specs/gnn-pin.json) (schema `gnn-importer-pin/v1`), and
bumping it is a deliberate change followed by a fresh validation run.

The Education contract arm uses the canonical checker in a sibling `courses`
checkout, or the checkout named by `EDUCATION_ROOT`. CI checks out the pinned
revision declared in `.github/workflows/ci.yml` under `_build/courses` and sets
that variable explicitly. The arm exits `2` if the checker is unavailable;
it does not silently skip validation. See [specs/README.md](specs/README.md)
for the bundle's source-backed objectives and prerequisite policy.

Two environment notes from running the gates on macOS:

- If GR (the default `Plots.jl` backend) cannot load `libssl.3.dylib`, export
  `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/opt/openssl@3/lib:/usr/lib` before
  starting Jupyter. `./run.sh notebooks` does this itself when the Homebrew
  OpenSSL directory exists, which is what makes the arm reproducible on macOS.
- Saving a notebook in Jupyter updates its tracked outputs. `./run.sh notebooks`
  writes executed copies to `_build/executed/` and preserves the tracked notebooks.

## Documentation

Use the [worked precision update](docs/guides/precision-update.md) to check the second message by hand. The [illustrated paper](docs/manuscript/README.md) compares the ten-step result with a numerical posterior reference and includes the data needed to redraw each figure.

[docs/README.md](docs/README.md) is the documentation hub, and
[docs/documentation-index.md](docs/documentation-index.md) is the flat index of
every long-lived page. The hub links:

- [docs/reference/repository-layout.md](docs/reference/repository-layout.md) — what every tracked
  file and folder is for, and how the pieces fit together.
- [docs/guides/notebooks.md](docs/guides/notebooks.md) — teaching order, how to run the
  notebooks, and where interactive and headless runs save their outputs.
- [docs/verification/gnn-conformance.md](docs/verification/gnn-conformance.md) — the GNN pin, the three
  readers, the digest checks, and the gate's exit codes.
- [docs/operations/gate-timings.md](docs/operations/gate-timings.md) — generated per-arm wall times and
  test counts.

Folder-level guides live next to the material they describe:
[RxInfer.jl/README.md](RxInfer.jl/README.md),
[specs/README.md](specs/README.md), [src/README.md](src/README.md),
[scripts/README.md](scripts/README.md), and [test/README.md](test/README.md).

## Contributing

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for
guidelines on notebook and documentation contributions.

## Citation

If you use or reference this repository in your work, please cite it via the
metadata in [CITATION.cff](CITATION.cff).

## License

This repository is licensed under the
[Creative Commons Attribution 4.0 International License (CC BY 4.0)](LICENSE).
See the [human-readable summary](https://creativecommons.org/licenses/by/4.0/)
and the [full legal code](https://creativecommons.org/licenses/by/4.0/legalcode).

## InstituteOS sidecar

This repository carries a committed [`.aii/`](.aii/README.md) sidecar with curated
InstituteOS metadata (`aii-sidecar/v1`): category, maturity, ecosystem relations,
key artifacts, provenance, and portable tasks. The
[sidecar integration guide](.aii/docs/INTEGRATION.md) explains how InstituteOS
reads the metadata. The sidecar does not affect the project's build or runtime.

## Active Inference Skills

See the [repository skill bundle](skills/README.md) for portable procedures, their source revisions, and installation instructions.
