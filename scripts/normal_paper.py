"""Stage the archived lesson or verify its rendered PDF and web figures."""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
from html.parser import HTMLParser
from urllib.parse import unquote

from normal_figures import DATA, PAGES, PAPER, ROOT, digest, evidence, manifest
from normal_reference import (
    CHECK_DIGITS,
    INTERVALS,
    RADIUS,
    REFINED_RADIUS,
    checked_reference,
    rate_parts,
)

OUTPUT = ROOT / "output"


def calculate():
    p, data, rows = evidence()
    reference, drift = checked_reference(p, data)
    mu, variance = rows[0][1:3]
    plug, extra = rate_parts(data, mu, variance, p["w_prior_rate"])
    return {
        "settings": p,
        "integration": {
            "radius": RADIUS,
            "intervals": INTERVALS,
            "refined_radius": REFINED_RADIUS,
            "refined_intervals": 2 * INTERVALS,
            "tolerance_exponent": -CHECK_DIGITS,
            "maximum_absolute_change": drift,
        },
        "sample_mean": statistics.fmean(data),
        "sample_precision": 1 / statistics.variance(data),
        "iterations": [
            dict(zip(["step", "mean", "variance", "precision", "free_energy"], row)) for row in rows
        ],
        "step_two": {
            "plugin_rate": plug,
            "extra_rate": extra,
            "plugin_precision": (p["w_prior_shape"] + len(data) / 2) / plug,
            "relative_excess_percent": 100 * extra / plug,
        },
        "numerical_reference": reference._asdict(),
        "relative_variance_shortfall_percent": 100 * (1 - rows[-1][2] / reference.variance),
    }


def summary_rows(record):
    first, last = record["iterations"][0], record["iterations"][-1]
    ref = record["numerical_reference"]
    return [
        ("quantity", "value"),
        ("sample_mean", record["sample_mean"]),
        ("first_free_energy", first["free_energy"]),
        ("last_free_energy", last["free_energy"]),
        ("absolute_mean_difference", abs(last["mean"] - ref["mean"])),
        *((f"fit_{key}", last[key]) for key in ref),
        *((f"reference_{key}", value) for key, value in ref.items()),
    ]


def stage():
    import yaml

    paper = yaml.safe_load((PAPER / "config.yaml").read_text())["paper"]
    if paper["cover"]["image"] != "figures/cover.png" or paper["frontmatter"] != [
        f"front_{name}.md" for name in PAGES[1:]
    ]:
        raise ValueError("Opening page order does not match the Normal exercise")
    entries = []
    (OUTPUT / "figures").mkdir(parents=True, exist_ok=True)
    (OUTPUT / "data").mkdir(parents=True, exist_ok=True)
    for name in PAGES:
        image = DATA / f"{name}.png"
        if name == "cover":
            alt = paper["cover"]["alt"]
        else:
            source = (PAPER / f"front_{name}.md").read_text()
            (alt,) = re.findall(rf"!\[([^\]]+)\]\(figures/{name}\.png\){{#fig:{name}}}", source)
        (OUTPUT / "figures" / image.name).write_bytes(image.read_bytes())
        entries.append(
            {
                "label": f"fig:{name}",
                "filename": image.name,
                "alt_text": alt,
                "generated_by": "scripts/normal_figures.py",
                "png_sha256": digest(image),
                "manifest_sha256": digest(DATA / "SHA256SUMS"),
            }
        )
    registry = {"schema_version": "normal_figures_v1", "figures": entries}
    record = calculate()
    # CSV retains the full printed precision for comparison with the text.
    with (OUTPUT / "data/summary.csv").open("w", newline="") as f:
        csv.writer(f).writerows(summary_rows(record))
    for filename, payload in (("figures/figure_registry.json", registry), ("data/normal.json", record)):
        (OUTPUT / filename).write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n")


class Web(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            image = dict(attrs)
            if not image.get("alt", "").strip():
                raise ValueError("Missing alternative text")
            self.images.append((OUTPUT / "web" / unquote(image["src"])).read_bytes())


def resolve_dynamic_fonts(html):
    """Keep optional glyph modules beside the web edition when MathJax loads them."""
    path = '"assets/mathjax-4.0.0/newcm/chtml/dynamic"'
    old = f"dynamicPrefix: {path}"
    new = f"dynamicPrefix: new URL({path}, document.baseURI).href"
    if html.count(old) + html.count(new) != 1:
        raise ValueError("Expected one local MathJax dynamic font setting")
    return html.replace(old, new)


def web_fonts(*, write):
    root = OUTPUT / "web"
    if not (root / "index.html").is_file():
        raise ValueError("Render the web edition before checking font paths")
    for page in root.glob("*.html"):
        original = page.read_text(encoding="utf-8")
        updated = resolve_dynamic_fonts(original)
        if original != updated:
            if not write:
                raise ValueError(f"Unresolved dynamic fonts in {page.name}")
            page.write_text(updated, encoding="utf-8")


def verify():
    web_fonts(write=False)
    from PIL import Image
    from pypdf import PdfReader

    summary = json.loads((OUTPUT / "reports/validation_report.json").read_text())["summary"]
    if not summary["all_passed"] or summary["figure_issues_count"]:
        raise ValueError("Template validation failed")
    record = calculate()
    if json.loads((OUTPUT / "data/normal.json").read_text()) != record:
        raise ValueError("Stale numerical record")
    with (OUTPUT / "data/summary.csv").open(newline="") as f:
        if list(csv.reader(f)) != [[str(k), str(v)] for k, v in summary_rows(record)]:
            raise ValueError("Stale comparison table")
    web = Web()
    web.feed((OUTPUT / "web/index.html").read_text())
    (file,) = (OUTPUT / "pdf").glob("*_combined.pdf")
    pages = PdfReader(file, strict=True).pages
    if len(web.images) != len(PAGES) or len(pages) < len(PAGES) + 2:
        raise ValueError("Incomplete paper")
    for i, name in enumerate(PAGES):
        original = DATA / f"{name}.png"
        (image,) = pages[i].images
        with Image.open(original) as ref:
            if (
                original.read_bytes() != web.images[i]
                or image.image.size != ref.size
                or image.image.convert("RGB").tobytes() != ref.convert("RGB").tobytes()
            ):
                raise ValueError(f"Wrong artwork for {name}")
        print(f"Verified PDF page {i + 1} and HTML image {i + 1} against {original.name}")
    if "Contents" not in pages[5].extract_text() or "Abstract" not in pages[6].extract_text():
        raise ValueError("Expected contents and abstract immediately after the five images")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("stage", "fonts", "verify"))
    task = parser.parse_args().task
    if (DATA / "SHA256SUMS").read_text() != manifest():
        raise SystemExit("Run ./run.sh docs and review changed inputs first")
    if task == "stage":
        stage()
    elif task == "fonts":
        web_fonts(write=True)
    else:
        verify()
