# GNN conformance

The job key is `gate`, its display name is
`gates (julia 1.13, python 3.12)`, and both are defined in
[`.github/workflows/ci.yml`](workflows/ci.yml). It calls `./run.sh gnn` among
the shared gate arms; the arm name is not a separate CI job.
Hosted GitHub Actions is currently unavailable for the organization, so the job
does not run; the evidence is a local `./run.sh gnn`.

It reads [`../specs/gnn-pin.json`](../specs/gnn-pin.json), the canonical pin
record with schema `gnn-importer-pin/v1`, which pins
`ActiveInferenceInstitute/Generalized_Notation_Notation` at `v6.0.0`
(`fe5f9cc0d717e71e3855e0029843da4cc98ef3d4`).

The arm installs that commit with `--no-deps` and its exact helper dependencies
from [`../specs/gnn-runtime-requirements.txt`](../specs/gnn-runtime-requirements.txt)
under `--require-hashes` into its own runtime (or uses
`$GNN_RUNTIME_PYTHON`, or a `$GNN_ROOT` checkout), verifies the recorded parser
digests, then runs
`python3 scripts/validate_gnn_spec.py --gnn-runtime <runtime> --julia julia --json`
against `specs/normal_vmp.gnn.md`. The
script parses `specs/normal_vmp.gnn.md` with the pinned parser, checks the model
name, variable dimensions, connections, scalars, equations, ontology
annotations, required sections, and static time specification, requires the
pinned semantic validator and consistency checker to accept the document,
compares the pinned parser, a regular-expression reader, and the
`src/spec_reader.jl` summary on the same declarations, confirms both notebooks
still name the document they use, and asserts the installed `gnn` version equals
the pin's tag without the leading `v`. It does not scan the rest of the
repository for `*.gnn.md`.

The workflow pins `astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951`
with `uv` 0.13.7, which [`../uv.toml`](../uv.toml) also requires. It does not use
the `ActiveInferenceInstitute/.github` composite action. Measured wall time is in
[`docs/operations/gate-timings.md`](../docs/operations/gate-timings.md).
