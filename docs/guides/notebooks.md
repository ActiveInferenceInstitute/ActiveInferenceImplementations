# Notebooks

The teaching material is two self-contained Jupyter notebooks in
[`../RxInfer.jl/`](../../RxInfer.jl/README.md), executed top to bottom against the
repository's committed [`../Project.toml`](../../Project.toml).

## Teaching order

| Notebook | Topic | Model source |
| --- | --- | --- |
| [`00_intro.ipynb`](../../RxInfer.jl/00_intro.ipynb) | Infer the bias of a coin with a Beta–Bernoulli model in RxInfer.jl, rebuild the posterior by hand from individual messages, and scale the dataset. | Links to the canonical `specs/coin_flip.gnn.md` in [ActInf_RxInfer](https://github.com/ActiveInferenceInstitute/ActInf_RxInfer); no second copy is declared here. |
| [`01_message_passing.ipynb`](../../RxInfer.jl/01_message_passing.ipynb) | Mean-field variational message passing (VMP) for the mean and precision of a Normal model. | Reads priors, data statistics, observation count, iteration count, and seed from [`../specs/normal_vmp.gnn.md`](../../specs/normal_vmp.gnn.md) through [`../src/spec_reader.jl`](../../src/spec_reader.jl). |

The notebooks use the current RxInfer 6 API (`infer`, `MeanField`,
`@initialization`, `@call_message_update_rule`, `free_energy`), not the retired
reactive interface. [`../test/static_tests.jl`](../../test/static_tests.jl) guards
retired API tokens; the Python validator checks canonical-document signposts.
[`../test/runtests.jl`](../../test/runtests.jl) runs independent inference recovery.
These checks do not execute the notebooks or compare their retained posteriors;
headless notebook execution is a separate arm.

## Trace the parameters before opening Jupyter

For the coin exercise, locate the prior and observation count in the
[standalone coin specification](https://github.com/ActiveInferenceInstitute/ActInf_RxInfer/blob/4ee4551fbd7eef515169c7fe7c1f01292270d172/specs/coin_flip.gnn.md).
Use the successes and failures from your notebook run to form the two shape
parameters of the updated Beta distribution. Compare its mean with the
notebook's message-passing result. The number of successes comes from the
observations in that run.

For the Normal exercise, read the model's two priors and the data generation
parameters in [`normal_vmp.gnn.md`](../../specs/normal_vmp.gnn.md). Predict the
data variance from the declared precision. From the repository root, use the
same reader as the notebook to check your reading:

```sh
julia --startup-file=no -e '
include("src/spec_reader.jl")
p = spec_parameters()
println((prior_mean = p.m_prior_mean, prior_variance = p.m_prior_variance,
         data_mean = p.data_mean, data_variance = inv(p.data_precision),
         observations = p.n_observations, iterations = p.vmp_iterations))
'
```

The command reads the declared parameters without loading RxInfer. Once the
project dependencies are installed, `./run.sh test-fast` checks the reader
and the notebook sources. After running the Normal notebook, compare the
posterior mean with the **sample**
mean and posterior precision with the **sample** precision. The declared
data-generation values describe the sampling distribution. The separate
`./run.sh test` arm checks numerical recovery by the native VMP model.

## Run them

From the repository root:

```sh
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

Run `./run.sh notebooks` for headless execution with `nbconvert --execute`.
The [CI workflow](../../.github/workflows/ci.yml) selects this command on Julia
1.13. The arm writes executed notebooks under `_build/executed/`.
`./run.sh test-fast` checks the notebook sources without starting a kernel.
See [verification and gate operations](../operations/README.md) for the scope
of each check.

### Headless Python requirements

`./run.sh setup` installs Python 3.12 packages into `_build/notebook-runtime`
using only wheels and requiring SHA-256 hashes for `nbconvert` and every
dependency. `./run.sh notebooks` will not use an incomplete or stale
installation, or fall back to a system Python.

[`specs/notebook-runtime-requirements.txt`](../../specs/notebook-runtime-requirements.txt)
pins `nbconvert==7.18.0` and its transitive dependencies. Setup takes only
hash-verified wheels and provisions IJulia 1.34.4 in `_build/ijulia`, separate
from the notebook project. The registered kernel uses that environment for
IJulia and `--project=@.` for notebook packages. Rerun setup after moving the
checkout. Interactive Jupyter is independent of the Python environment.

To prepare the lock separately, resolve the existing direct pin against the
[official PyPI Simple index](https://pypi.org/simple/) using the repository's
uv version. Generate a candidate outside the tracked requirements file:

```sh
printf '%s\n' 'nbconvert==7.18.0' |
  uv pip compile --python-version 3.12 --universal --generate-hashes \
    --only-binary :all: --default-index https://pypi.org/simple \
    --output-file notebook-runtime-resolved.txt -
```

Review the exact versions, markers, and wheel hashes against each pinned
release's PyPI record (`https://pypi.org/pypi/<project>/<version>/json`,
`urls[].digests.sha256`). Include compatible wheels for Linux CI and macOS.
Keep the existing `nbconvert` version and SHA-256 allowlist; if the candidate
requires an artifact outside it, stop. Put the reviewed dependency pins and
hashes in `specs/notebook-runtime-requirements.txt` before running setup.

## Outputs and git

The source notebooks keep their cell outputs in Git. Running and saving a
notebook in Jupyter updates the tracked `.ipynb` file. For a headless run, open
the executed notebooks under `_build/executed/` to see the new results.
`./run.sh notebooks` writes these copies and leaves the tracked notebooks
unchanged.

## Environment notes

These were observed running the gates on macOS and are recorded in the
[`../README.md`](../../README.md) as well:

- If GR (the default `Plots.jl` backend) cannot load `libssl.3.dylib`, export
  `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/opt/openssl@3/lib:/usr/lib` before
  starting Jupyter. `./run.sh notebooks` exports it automatically when
  `/opt/homebrew/opt/openssl@3/lib` exists.
- The [project’s Julia bound](../../Project.toml) is `julia = "1.13"`
  (`1.13 <= Julia < 2.0`). Julia 1.10 through 1.12 fall outside this range.
  Use Julia 1.13 with RxInfer 6 to match the notebook refresh and workflow.
