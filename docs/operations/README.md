# Verification and gate operations

Use [the notebook guide](../guides/notebooks.md) for teaching order and local
execution. Run the checks below from the repository root. [`run.sh`](../../run.sh)
defines the arms and `./run.sh --list` prints their current names.

| What you want to verify | Command | Evidence produced |
| --- | --- | --- |
| Documentation paths and the gate timing table | `./run.sh docs` | Relative links, anchors and the timing table pass checks. The [paper audit](../manuscript/README.md) checks the trajectory, numerical reference and figure hashes. |
| Source syntax | `./run.sh lint` | Julia and Python parse, JSON inputs load, and the shell launcher passes its syntax check. |
| Model declarations and notebook source safeguards | `./run.sh test-fast` | Static Julia checks cover the spec reader, seeded data, and notebook API guard. This is the arm selected by `./run.sh` with no arguments. |
| Native mean-field inference | `./run.sh test` | The full Julia test suite runs the static checks and verifies numerical recovery with RxInfer. |
| The pinned GNN parser and model declaration | `./run.sh gnn` | The upstream parser and the two local readers agree. See the [GNN guide](../verification/gnn-conformance.md) for runtime selection and exit codes. |
| A headless execution of both notebooks | `./run.sh notebooks` | Executed notebooks are written under `_build/executed/`. The committed notebooks are preserved. |
| The education bundle's declarations | `./run.sh contract` | The canonical checker from a sibling Courses checkout or `EDUCATION_ROOT` validates the bundle. A missing checker exits 2. |

`./run.sh setup` prepares the Julia project and registers the named notebook
kernel. `./run.sh gate` runs each measured arm as a separate process and reports
any failures. The [workflow](../../.github/workflows/ci.yml) records which jobs
are configured to run the arms.

A declaration check establishes agreement about the source model. The native
inference and notebook execution arms each provide a separate runtime result.
The [gate timings](gate-timings.md) report the measuring host and per-arm
results, and the [baseline](gate-baseline.md) preserves the earlier comparison.

[Documentation home](../README.md)
