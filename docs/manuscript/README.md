# Executable lessons in probabilistic inference with RxInfer

**Daniel Ari Friedman**

Active Inference Institute

Follow the [coin lesson](../../RxInfer.jl/00_intro.ipynb) with the [Normal lesson](../../RxInfer.jl/01_message_passing.ipynb). Use the [worked exercise](../guides/precision-update.md) to predict what happens when an update drops mean uncertainty.

| Page | Question | Evidence |
| --- | --- | --- |
| [1 · Cover](figures/cover.png) | How does the fitted width change? | Ten mean densities scaled to equal peak height, with initial and final standard deviations. |
| [2 · Model](front_model.md) | Which parameters do observations share? | [GNN priors and likelihood](../../specs/normal_vmp.gnn.md). |
| [3 · Draw](front_sample.md) | How does this synthetic sample differ from its generator? | [100 observations](figures/sample.csv) in draw order. |
| [4 · Variance](front_variance.md) | What changes the second precision update? | The first two rows of the [iteration record](figures/iterations.csv). |
| [5 · Trajectory](front_trajectory.md) | Where do the fitted means settle? | The same [ten iterations](figures/iterations.csv), including free energy. |

Read the [abstract](00_abstract.md), [introduction](01_introduction.md), [derivation](02_methods.md), [comparison](03_results.md) and [limitations](04_reproducibility.md). The [bibliography](references.bib) identifies the baseline notebooks and model. The [configuration](config.yaml) orders the graphics and selects PDF and HTML.

## Verify or refresh the experiment

From the repository root, `./run.sh docs` uses only standard Python to check the recorded update order, two numerical integrations and [input and image hashes](figures/SHA256SUMS). `./run.sh test` independently checks the Julia updates on a fresh run. `./run.sh notebooks` executes both worksheets separately under `_build/executed/`. See [gate operations](../operations/README.md).

For an intentional refresh, first prepare the [Julia environment](../../README.md) with `./run.sh setup` and the renderer below. The first command reruns the suite and collects a fresh trajectory from the same Julia recovery model. The second overwrites the five illustrations and hashes. Review the diff against [versions and source digest](figures/source.txt), the printed reference moments, labels and the numerical claims in the article. Julia package resolution, fonts and rasterizer versions can affect bytes.

```bash
julia --project=. scripts/capture_normal.jl
"$renderer_checkout/.venv/bin/python" scripts/normal_figures.py --write
./run.sh docs
python3 -m unittest discover -s test -p 'test_normal_reference.py'
```

## Render the archived edition

Begin in a clean checkout with Git, uv, Node.js and npm, Pandoc, pandoc-crossref, XeLaTeX, BibTeX, latexmk and the [template dependencies](https://github.com/docxology/template/blob/87704feae0a4490ef7dad9c931d268e8c30273c2/docs/guides/startup-and-setup.md). Use a separate Git checkout so the notebook environment and its interpreter symlinks stay outside the source snapshot. The template requires a Git index for provenance. The [renderer](https://github.com/docxology/template/tree/87704feae0a4490ef7dad9c931d268e8c30273c2) reads the clean checkout through a working project symlink. The staging command places the verified graphics in `output/figures/` and recalculates `output/data/normal.json` and `output/data/summary.csv`.

```bash
project=ActiveInferenceImplementations
source_root="$(pwd -P)"
revision="$(git rev-parse HEAD)"
renderer_checkout="$(mktemp -d)/template"
git clone --filter=blob:none --no-checkout https://github.com/docxology/template.git "$renderer_checkout"
git -C "$renderer_checkout" sparse-checkout set infrastructure scripts projects
git -C "$renderer_checkout" checkout --detach 87704feae0a4490ef7dad9c931d268e8c30273c2
cd "$renderer_checkout"
uv sync --locked
npm ci --ignore-scripts --no-audit --no-fund
mkdir -p projects/working
source_checkout="$renderer_checkout/projects/working/$project"
git clone --no-checkout --no-hardlinks "$source_root" "$source_checkout"
git -C "$source_checkout" checkout --detach "$revision"
uv run --no-sync python "$source_checkout/scripts/normal_paper.py" stage
uv run --no-sync python scripts/pipeline/stage_03_render.py --project "working/$project"
uv run --no-sync python "$source_checkout/scripts/normal_paper.py" fonts
uv run --no-sync python scripts/pipeline/stage_04_validate.py --project "working/$project"
uv run --no-sync python "$source_checkout/scripts/normal_paper.py" verify
cd "$source_root"
```

In the separate checkout at `$source_checkout`, inspect `output/pdf/ActiveInferenceImplementations_combined.pdf`, `output/web/index.html` and `output/reports/`. The verifier checks the validation verdict, numerical record, decoded pixels on pages 1–5 and corresponding web assets. Check the text layout and captions visually before sharing.

[Documentation hub](../README.md)

## Reading the equations offline

Before validation, the `fonts` step resolves optional symbols such as
calligraphic letters relative to the HTML page. The final check rejects
unresolved paths.

The renderer installs local math assets beneath its project directory. Stage
the committed revision inside the template checkout as shown above. A
symbolic link to a source directory outside that checkout fails the asset
path check. Keep the full `output/web/` directory together. Serve it on the loopback
interface to load the locally bundled MathJax scripts and fonts, then open
[the local edition](http://127.0.0.1:8000/) in a browser.

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$source_checkout/output/web"
```

The PDF and HTML use the same numbered displays. To cite a particular
formula, use the stable `eq:` identifier on its Markdown display. The
printed number can change when a section moves.
