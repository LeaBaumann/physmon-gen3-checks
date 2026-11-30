"""Compare two physmon outputs histogram by histogram.

Usage:
    python3 -I scripts/compare_physmon_runs.py <old> <new> <outdir> [--gallery REPORT ...]

<old>, <new>: a physmon output directory or the base URL of a herald view
(e.g. https://acts-herald.app.cern.ch/view/acts-project/acts/<artifact id>/).
Both must contain histcmp_results.csv and the html/ reports (both runs are
compared against the same references, here the Gen1 CI references).

Writes to <outdir>:
- comparison.txt: per report the number of failed histograms in old and new,
  and how many switched from failed to passed ("fixed") or the other way ("broke");
- comparison.json: the same with the histogram names;
- for every report given with --gallery (report title as in histcmp_results.csv):
  the plots of all histograms that failed in <old> and pass in <new>, copied to
  plots/<report>/{old,new}/<name>.svg, and gallery.md with them side by side.
"""

import argparse
import csv
import io
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

ART = re.compile(r'<article class="box plot" id="plot-\d+">(.*?)</article>', re.S)


def reader(base):
    if base.startswith("http"):
        base = base.rstrip("/") + "/"

        def get(rel):
            try:
                return urllib.request.urlopen(base + rel).read()
            except urllib.error.HTTPError:
                return None

    else:

        def get(rel):
            p = Path(base) / rel
            return p.read_bytes() if p.exists() else None

    return get


def items(html):
    out = {}
    for body in ART.findall(html):
        status = re.search(r"status-badge status-(\w+)", body).group(1)
        name = re.search(r'<h2><a href="#plot-\d+">(.*?)</a></h2>', body).group(1)
        out[name] = (status, re.findall(r'data-src="([^"]+)"', body))
    return out


def slug(title):
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


ap = argparse.ArgumentParser()
ap.add_argument("old")
ap.add_argument("new")
ap.add_argument("outdir", type=Path)
ap.add_argument("--gallery", nargs="*", default=[])
args = ap.parse_args()
old, new = reader(args.old), reader(args.new)
args.outdir.mkdir(parents=True, exist_ok=True)

rows = list(csv.reader(io.StringIO(new("histcmp_results.csv").decode())))
result, lines = [], []
lines.append(f"{'old':>5} {'new':>5} {'of':>5} {'fixed':>6} {'broke':>6}  report")
gallery = ["# Histograms that failed before and pass now\n"]
for row in rows:
    title, rel = row[0], row[1]
    o_html, n_html = old(rel), new(rel)
    if o_html is None or n_html is None:
        lines.append(f"{'-':>5} {'-':>5} {'-':>5} {'-':>6} {'-':>6}  {title} (report missing in "
                     f"{'old' if o_html is None else 'new'})")
        result.append(dict(title=title, report=rel, missing="old" if o_html is None else "new"))
        continue
    o, n = items(o_html.decode()), items(n_html.decode())
    fixed = [k for k in n if k in o and o[k][0] == "failure" and n[k][0] == "success"]
    broke = [k for k in n if k in o and o[k][0] == "success" and n[k][0] == "failure"]
    of = sum(v[0] == "failure" for v in o.values())
    nf = sum(v[0] == "failure" for v in n.values())
    lines.append(f"{of:5d} {nf:5d} {len(n):5d} {len(fixed):6d} {len(broke):6d}  {title}")
    result.append(dict(title=title, report=rel, histograms=len(n), old_failed=of,
                       new_failed=nf, fixed=fixed, broke=broke))
    if title in args.gallery and fixed:
        d = Path("plots") / slug(title)
        gallery.append(f"## {title}\n\n{len(fixed)} of {of} failed histograms pass now.\n")
        gallery.append("| histogram | before (old) | now (new) |\n|---|---|---|")
        relDir = rel.rsplit("/", 1)[0]
        for k in fixed:
            cells = []
            for tag, get, info in (("old", old, o[k]), ("new", new, n[k])):
                img = info[1][0]
                data = get(f"{relDir}/{img}")
                target = args.outdir / d / tag / Path(img).name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                cells.append(f'<img src="{d / tag / Path(img).name}" width="420">')
            gallery.append(f"| `{k}` | {cells[0]} | {cells[1]} |")
        gallery.append("")

(args.outdir / "comparison.txt").write_text("\n".join(lines) + "\n")
(args.outdir / "comparison.json").write_text(json.dumps(result, indent=1) + "\n")
if args.gallery:
    (args.outdir / "gallery.md").write_text("\n".join(gallery) + "\n")
print("\n".join(lines))
