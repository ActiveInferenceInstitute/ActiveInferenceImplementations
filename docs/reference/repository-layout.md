# Repository layout

This repository is a small, self-contained teaching project: two Jupyter
notebooks, one Generalized Notation Notation (GNN) specification, and the code,
gates, and tests that keep the notebook's model declarations honest. There is no
Julia package to install; `Project.toml` is the notebook environment.

## Top level

| Path | Kind | Purpose |
| --- | --- | --- |
| [`README.md`](../../README.md) | source | Overview, prerequisites, getting started, verification. |
| [`run.sh`](../../run.sh) | gate | The single entry point for every gate arm; CI calls the same arms. `./run.sh --list` prints them. |
| [`Project.toml`](../../Project.toml) | environment | Julia notebook environment with RxInfer 6, Distributions, Plots and Random. The bound is `1.13 <= Julia < 2.0`. The workflow uses Julia 1.13. |
| [`uv.toml`](../../uv.toml) | tooling | Pins `uv` 0.13.7 for the GNN runtime and the notebook runtime. |
| [`CONTRIBUTING.md`](../../CONTRIBUTING.md) | source | Contribution guidelines. |
| [`CITATION.cff`](../../CITATION.cff) | metadata | Citation File Format record. |
| [`LICENSE`](../../LICENSE) | legal | CC BY 4.0. |
| [`AGENTS.md`](../../AGENTS.md) | source | Agent guidance and declared task commands. |
| [`TO-DO.md`](../../TO-DO.md) | source | Review log and open items. |
| [`REVIEW_LOG_2026-08-02.md`](../../REVIEW_LOG_2026-08-02.md) | source | Record of the 2026-08-02 documentation review. |
| [`docs/`](../README.md) | source | This documentation tree; the hub is [`README.md`](../README.md) and the flat list is [`documentation-index.md`](../documentation-index.md). |

## Folders

| Path | Purpose |
| --- | --- |
| [`RxInfer.jl/`](../../RxInfer.jl/README.md) | The two teaching notebooks and their folder guide. |
| [`specs/`](../../specs/README.md) | `normal_vmp.gnn.md`, the single source of truth for the mean-field VMP model, and `gnn-pin.json`, the pin record (`gnn-importer-pin/v1`) with its parser digests. |
| [`src/`](../../src/README.md) | `spec_reader.jl`, the dependency-free Julia reader of the GNN document. |
| [`scripts/`](../../scripts/README.md) | `validate_gnn_spec.py` (conformance gate), `gnn_parser_probe.py` (the only module that imports the upstream parser), `check_docs_links.py` (documentation arm), and `measure_gates.py` (generates [`gate-timings.md`](../operations/gate-timings.md)). |
| [`test/`](../../test/README.md) | `static_tests.jl` (fast arm, no RxInfer) and `runtests.jl` (full suite, includes the static gates). |
| [`.github/`](../../.github/GNN.md) | CI workflow, Dependabot configuration, and the [`GNN.md`](../../.github/GNN.md) pointer to the pin and the conformance job. |
| `_build/` | Local gate output, gitignored: the provisioned GNN runtime, the notebook runtime, executed notebooks, and the GNN validation receipt. |
| `.aii/` | InstituteOS sidecar: curated institutional metadata (`aii-sidecar/v1`). See [`.aii/README.md`](../../.aii/README.md). |

## How the pieces fit

1. [`specs/normal_vmp.gnn.md`](../../specs/normal_vmp.gnn.md) declares the model's
   priors, data statistics, observation count, iteration count, seed, equations,
   and ontology annotations. It is the source of truth; the notebook does not
   hard-code those numbers.
2. [`src/spec_reader.jl`](../../src/spec_reader.jl) reads the declarations without
   any Julia package dependency. The notebook and the test suite include it.
3. [`scripts/validate_gnn_spec.py`](../../scripts/validate_gnn_spec.py) compares the
   Julia reader, its own regular-expression reader, and the pinned upstream GNN
   parser. See [`gnn-conformance.md`](../verification/gnn-conformance.md).
4. [`test/static_tests.jl`](../../test/static_tests.jl) checks declarations, exact
   integer parsing and refusals, seeded data, and retired notebook API tokens
   without loading RxInfer. The Python validator checks canonical-document
   signposts. [`test/runtests.jl`](../../test/runtests.jl) includes the static
   checks and adds independent recovered-posterior checks; neither Julia suite
   executes the notebooks or compares their retained outputs.
5. [`RxInfer.jl/01_message_passing.ipynb`](../../RxInfer.jl/01_message_passing.ipynb)
   runs the model; [`RxInfer.jl/00_intro.ipynb`](../../RxInfer.jl/00_intro.ipynb)
   teaches the Beta-Bernoulli foundation and points at its canonical GNN document
   in `ActInf_RxInfer` instead of declaring a second copy.
6. [`run.sh`](../../run.sh) runs each gate from the same command CI uses, and
   [`scripts/measure_gates.py`](../../scripts/measure_gates.py) records the measured
   wall time and test count of each arm in [`gate-timings.md`](../operations/gate-timings.md).

## Source versus generated

The [manuscript](../manuscript/README.md) includes generated sample and iteration tables, five illustrations and a hash manifest. See the [scripts guide](../../scripts/README.md) for generation and validation commands. Rendered publications go under the ignored output directory.

The notebooks retain rendered cell outputs. Headless execution writes separate copies under the build directory. The [gate timing report](../operations/gate-timings.md) comes from the measurement script and records results at the revision named in the report.
