# InstituteOS integration — ActiveInferenceImplementations

## Identity

| Field | Value |
| --- | --- |
| Repository | `ActiveInferenceInstitute/ActiveInferenceImplementations` |
| Affiliation | `institute` |
| Category | `education` |
| Status | `active` |
| Maturity | `wip` |
| Steward | Active Inference Institute |
| Default branch | `main` |
| Current release | — |
| License | `CC-BY-4.0` |
| Citation | Active Inference Institute — ActiveInferenceImplementations. |

## Federation

| Setting | Value |
| --- | --- |
| Dashboard mode | `repos` |
| Analytics | `true` |
| Dashboard | `true` |
| Sync policy | `pull` |
| Registries | — |
| Tags | education, rxinfer, probabilistic-inference, jupyter |

## Ecosystem relations

| Repository | Relation | Note |
| --- | --- | --- |
| `ActiveInferenceInstitute/InstituteOS` | `referenced-by` | Federated via the InstituteOS .aii manifest. |
| `ActiveInferenceInstitute/Active_Inference_Ontology` | `references` | Uses Active Inference Ontology terms. |
| `ActiveInferenceInstitute/Generalized_Notation_Notation` | `references` | Uses Generalized Notation Notation (GNN) for model specifications. |

## Key artifacts

| Path | Kind | Description |
| --- | --- | --- |
| `README.md` | `doc` | Repository overview. |
| `LICENSE` | `doc` | License. |
| `CITATION.cff` | `citation` | Machine-readable citation metadata. |
| `Project.toml` | `code` | Julia project configuration. |
| `RxInfer.jl` | `notebook` | Educational RxInfer.jl notebooks (the repository's primary content). |
| `specs` | `doc` | GNN model specification and the pinned upstream revision. |
| `test` | `test` | Julia test suite for the declared model and the recovered posterior. |
| `src` | `code` | Source tree. |
| `AGENTS.md` | `doc` | Agent guidance. |
| `docs/README.md` | `doc` | Documentation index for the repository. |
| `docs/reference/repository-layout.md` | `doc` | Map of the tracked tree and how the pieces fit together. |
| `docs/guides/notebooks.md` | `doc` | Notebook teaching order, run instructions, and output behaviour. |
| `docs/verification/gnn-conformance.md` | `doc` | The GNN pin, the three readers, digest checks, and the conformance gate. |

## Portable tasks

| Task | Command | Working directory | Description |
| --- | --- | --- | --- |
| `inventory` | `git ls-files` | `.` | List tracked files. |
| `test` | `julia --project=. test/runtests.jl` | `.` | Run the Julia test suite. |

## Validation

```bash
python -m aii_platform.aii_sidecar.validate <repo> --completeness
python -m aii_platform.aii_sidecar docs <repo> --overwrite
python -m aii_platform.aii_sidecar.run <repo> --list
```

The sidecar is valid when `validate` prints `OK` and reports no missing artifact,
manifest, link, or declared-doc path. Completeness is a curation target, not a
runtime requirement.

## Data boundary

This sidecar carries metadata only. It does not grant execution permission, does not
replace the repository's own documentation, and must not be used to move private
content into a public repository. Task execution is limited to trusted checkouts.
