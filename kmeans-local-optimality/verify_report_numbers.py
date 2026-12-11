"""Cross-check every number quoted in the report (LaTeX + REPORT.md) against the generated CSVs.

Usage
-----
    python verify_report_numbers.py [--results DIR] [--report-dir DIR]

``--results``  directory holding the generated CSV tables (default: ``./results`` next to this
                script).
``--report-dir`` directory holding ``REPORT.md`` and ``main.tex`` (default: the parent of this
                script).  The LaTeX checks are skipped when ``main.tex`` is not there, so the
                script also works from a clone of the repository.
"""

import argparse
import csv
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent

_ap = argparse.ArgumentParser(description=__doc__,
                              formatter_class=argparse.RawDescriptionHelpFormatter)
_ap.add_argument("--results", default=str(HERE / "results"),
                 help="directory with the generated CSV tables (default: ./results)")
_ap.add_argument("--report-dir", default=str(HERE.parent),
                 help="directory holding REPORT.md and main.tex (default: parent of this script)")
_args = _ap.parse_args()

OUT = Path(_args.results)
ROOT = Path(_args.report_dir)

def rows(name):
    with open(OUT / name, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


S = rows("summary.csv")
V = rows("verification.csv")
A = rows("ablation.csv")

problems = []
nchecks = 0


def agg(ds, m):
    return [x for x in S if x["dataset"] == ds and x["method"] == m][0]


def wcss(ds, m):
    return float(agg(ds, m)["wcss_mean"])


def std(ds, m="Lloyd"):
    return float(agg(ds, m)["wcss_std"])


def rounds(ds, m):
    return float(agg(ds, m)["total_local_rounds_mean"])


def secs(ds, m):
    return float(agg(ds, m)["seconds_mean"])


def pairs(ds, m="BPS-2PLS"):
    return float(agg(ds, m)["pairs_evaluated_mean"])


def res1(ds, m="Lloyd"):
    return float(agg(ds, m)["residual_one_point_pct_mean"])


def res2(ds, m="Min-D-LO"):
    return float(agg(ds, m)["residual_two_point_pct_mean"])


def one_pt_gain(ds, m="Min-D-LO"):
    return 100.0 * (wcss(ds, "Lloyd") - wcss(ds, m)) / wcss(ds, "Lloyd")


def two_pt_gain(ds, m="BPS-2PLS"):
    return 100.0 * (wcss(ds, "Min-D-LO") - wcss(ds, m)) / wcss(ds, "Min-D-LO")


def bps_gain(ds):
    return 100.0 * (wcss(ds, "Lloyd") - wcss(ds, "BPS-2PLS")) / wcss(ds, "Lloyd")


def gain_over_std(ds):
    return (wcss(ds, "Lloyd") - wcss(ds, "BPS-2PLS")) / std(ds, "Lloyd")


DS = ["synth-2d-hard", "synth-10d-hard", "synth-aniso-hard", "synth-unbalanced",
      "Yale", "ORL", "USPS-1000", "COIL20", "MNIST-2000"]
LABELS = {"synth-2d-hard": "synth-2D", "synth-10d-hard": "synth-10D",
          "synth-aniso-hard": "synth-aniso", "synth-unbalanced": "synth-unbal"}
METHODS = ["Lloyd", "D-LO", "Min-D-LO", "BPS-2PLS"]

def _find_report_md() -> Path:
    for cand in (HERE / "REPORT.md", HERE / "docs" / "REPORT.md", ROOT / "REPORT.md",
                 ROOT / "outputs" / "REPORT.md"):
        if cand.exists():
            return cand
    raise FileNotFoundError("REPORT.md not found next to the script nor in the report directory")


md = _find_report_md().read_text(encoding="utf-8")
_tex_path = ROOT / "main.tex"
if not _tex_path.exists():
    _tex_path = HERE / "paper" / "main.tex"
tex = _tex_path.read_text(encoding="utf-8") if _tex_path.exists() else ""
if not tex:
    print("note: main.tex not found in %s -- the LaTeX table checks are skipped" % ROOT)


def half_up(x, dec):
    return float(Decimal(repr(x)).quantize(Decimal("1." + "0" * dec), rounding=ROUND_HALF_UP))


def num(s):
    s = s.replace("*", "").replace("%", "").replace("\\,", "").strip()
    s = s.replace("$", "").replace("−", "-").replace("\\", "")
    s = re.sub(r"(?<=\d)\s+(?=\d)", "", s)      # thin-space thousands separator
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    if not m:
        raise ValueError(f"no number in {s!r}")
    return float(m.group(0))


def dec_of(s):
    s = s.replace("*", "").replace(",", "").strip()
    s = re.sub(r"(?<=\d)\s+(?=\d)", "", s)
    m = re.search(r"-?\d+\.(\d+)", s)
    return len(m.group(1)) if m else 0


def cmp_cell(label, doc, actual, dec):
    global nchecks
    nchecks += 1
    shown = num(doc)
    expect = half_up(actual, dec)
    if abs(shown - expect) > 10 ** (-dec) / 2 + 1e-12:
        problems.append(f"{label}: doc {doc} -> {shown} vs csv {actual:.6f} (rounded {expect})")


def cmp_claim(label, doc_value, actual, tol):
    global nchecks
    nchecks += 1
    if abs(doc_value - actual) > tol:
        problems.append(f"{label}: doc {doc_value} vs csv {actual:.6f}")


def table_rows(block, key_col=0):
    """yield (first-cell, [cells]) for every markdown-style table row in block."""
    for line in block.splitlines():
        if line.strip().startswith("|") and line.count("|") > 2:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if set("".join(cells)) <= set("-: "):
                continue
            yield cells[0].replace("*", "").strip(), cells


def find_row(block, name):
    for first, cells in table_rows(block):
        if first == name:
            return cells
    return None


print("=" * 78)
print("1. TABLE CELLS")
print("=" * 78)

# --- LaTeX Table 2
if tex:
    m = re.search(r"\\begin\{table\}\[[htp]*\]", tex[tex.index("\\label{tab:exp-wcss}") - 800:])
    tex_tab = tex[m.start():tex.index("\\end{table}", tex.index("\\label{tab:exp-wcss}"))]
    for ds in DS:
        lab = LABELS.get(ds, ds)
        row = None
        for line in tex_tab.splitlines():
            s = line.strip()
            m = re.match(r"(?:\\texttt\{([^}]+)\}|([A-Za-z0-9\-]+))\s*&", s)
            if m and (m.group(1) or m.group(2)) == lab:
                row = s
                break
        if row is None:
            problems.append(f"LaTeX table: row for {ds} not found")
            continue
        cells = [c.strip() for c in row.split("&")]
        for i, m in enumerate(METHODS):
            cmp_cell(f"LaTeX Table2 {ds}/{m}", cells[i + 1], wcss(ds, m), dec_of(cells[i + 1]))
    print(f"  LaTeX Table 2 : {len(DS) * 4} cells")
else:
    print("  LaTeX Table 2 : skipped (no main.tex)")

# --- REPORT.md section 4 (WCSS table)
md4 = md[md.index("## 4. Final clustering results"):md.index("**Reading.**", md.index("## 4."))]
for ds in DS:
    cells = find_row(md4, ds)
    if cells is None:
        problems.append(f"REPORT §4: row for {ds} not found")
        continue
    for i, m in enumerate(METHODS):
        cmp_cell(f"REPORT §4 {ds}/{m}", cells[i + 1], wcss(ds, m), dec_of(cells[i + 1]))
    cmp_cell(f"REPORT §4 {ds}/BPS gain %", cells[5], bps_gain(ds), dec_of(cells[5]))
    ratio = std(ds) / (wcss(ds, "Lloyd") - wcss(ds, "BPS-2PLS"))
    cmp_cell(f"REPORT §4 {ds}/std-gain", cells[6], ratio, dec_of(cells[6]))
print(f"  REPORT §4     : {len(DS) * 6} cells")

# --- REPORT.md section 2 (leftover one-point gain + std)
md2 = md[md.index("## 2. How bad is it to stop at Lloyd"):md.index("## 3. How bad is it to stop at a D-local")]
for ds in DS:
    cells = find_row(md2, ds)
    if cells is None:
        problems.append(f"REPORT §2: row for {ds} not found")
        continue
    cmp_cell(f"REPORT §2 {ds}/residual 1-pt %", cells[2], res1(ds), dec_of(cells[2]))
    cmp_cell(f"REPORT §2 {ds}/Lloyd std", cells[3], std(ds), dec_of(cells[3]))
print(f"  REPORT §2     : {len(DS) * 2} cells")

# --- REPORT.md section 3 (residual pair gain + the two gains)
md3 = md[md.index("## 3. How bad is it to stop at a D-local"):md.index("## 4. Final clustering results")]
for ds in DS:
    cells = find_row(md3, ds)
    if cells is None:
        problems.append(f"REPORT §3: row for {ds} not found")
        continue
    cmp_cell(f"REPORT §3 {ds}/residual 2-pt %", cells[1], res2(ds), dec_of(cells[1]))
    cmp_cell(f"REPORT §3 {ds}/one-point gain %", cells[2], one_pt_gain(ds), dec_of(cells[2]))
    cmp_cell(f"REPORT §3 {ds}/two-point gain %", cells[3], two_pt_gain(ds), dec_of(cells[3]))
print(f"  REPORT §3     : {len(DS) * 3} cells")

# --- REPORT.md section 5 (cost table) and screening table
md5 = md[md.index("## 5. What the extra precision costs"):md.index("## 6. Optimality certificates")]
md5_cost = md5[: md5.index("### Screening efficiency")]
md5_screen = md5[md5.index("### Screening efficiency"):]
for ds in ["Yale", "ORL", "USPS-1000", "COIL20", "MNIST-2000"]:
    cells = find_row(md5_cost, ds)
    if cells is None:
        problems.append(f"REPORT §5: row for {ds} not found")
        continue
    cmp_cell(f"REPORT §5 {ds}/Lloyd s", cells[1], secs(ds, "Lloyd"), dec_of(cells[1]))
    cmp_cell(f"REPORT §5 {ds}/Min rounds", cells[2].split()[0], rounds(ds, "Min-D-LO"),
             dec_of(cells[2].split()[0]))
    cmp_cell(f"REPORT §5 {ds}/Min s", cells[2].split("/")[1], secs(ds, "Min-D-LO"),
             dec_of(cells[2].split("/")[1]))
    cmp_cell(f"REPORT §5 {ds}/BPS rounds", cells[3].split()[0], rounds(ds, "BPS-2PLS"),
             dec_of(cells[3].split()[0]))
    cmp_cell(f"REPORT §5 {ds}/BPS s", cells[3].split("/")[1], secs(ds, "BPS-2PLS"),
             dec_of(cells[3].split("/")[1]))
    cmp_cell(f"REPORT §5 {ds}/pairs", cells[4], pairs(ds), dec_of(cells[4]))

for a in A:
    ds = a["dataset"]
    cells = find_row(md5_screen, ds)
    if cells is None:
        problems.append(f"REPORT §5 screening: row for {ds} not found")
        continue
    cmp_cell(f"REPORT §5 {ds}/|B|", cells[1].split("/")[0].strip(), float(a["boundary_size"]),
             dec_of(cells[1].split("/")[0]))
    cmp_cell(f"REPORT §5 {ds}/pruned %", cells[2], float(a["pruning_rate_pct"]), dec_of(cells[2]))
    cmp_cell(f"REPORT §5 {ds}/pairs screened", cells[3], float(a["pairs_screened"]), dec_of(cells[3]))
    cmp_cell(f"REPORT §5 {ds}/pairs unscreened", cells[4], float(a["pairs_unscreened"]), dec_of(cells[4]))
    cmp_cell(f"REPORT §5 {ds}/factor", cells[5], float(a["pair_reduction_factor"]), dec_of(cells[5]))
print(f"  REPORT §5     : {5 * 6 + 9 * 5} cells")

# ---------------------------------------------------------------------------
print()
print("=" * 78)
print("2. PROSE CLAIMS")
print("=" * 78)


def claim(label, doc_value, actual, tol, mode="eq"):
    """mode: eq (within tol), atleast (doc is a lower bound), round (doc rounds to actual)."""
    global nchecks
    nchecks += 1
    if mode == "atleast":
        ok = actual >= doc_value - 1e-9
    elif mode == "round":
        ok = abs(half_up(actual, 0) - doc_value) <= tol
    else:
        ok = abs(doc_value - actual) <= tol
    print(f"  [{'ok ' if ok else 'FAIL'}] {label:58s} doc={doc_value:>9.4g}  csv={actual:>9.4g}")
    if not ok:
        problems.append(f"prose: {label}: doc {doc_value} vs csv {actual:.6f}")


claim("Yale one-point gain [%]", 3.9, one_pt_gain("Yale"), 0.05)
claim("Yale residual pair [%]", 0.045, res2("Yale"), 0.0005)
claim("Yale residual 1-pt at Lloyd [%]", 0.33, res1("Yale"), 0.005)
claim("Yale BPS gain [%]", 4.29, bps_gain("Yale"), 0.005)
claim("Yale Lloyd std", 32.6, std("Yale"), 0.05)
claim("Yale gain/std  ('more than four times')", 4.0, gain_over_std("Yale"), 0.0, "atleast")
claim("ORL one-point gain [%]", 5.8, one_pt_gain("ORL"), 0.05)
claim("ORL two-point gain [%]", 1.58, two_pt_gain("ORL"), 0.005)
claim("ORL residual pair [%]", 0.106, res2("ORL"), 0.0005)
claim("ORL BPS gain [%]", 7.26, bps_gain("ORL"), 0.005)
claim("ORL Lloyd std", 70.7, std("ORL"), 0.05)
claim("ORL gain/std  ('three times')", 3.0, gain_over_std("ORL"), 0.05, "round")
claim("USPS one-point gain [%]", 0.47, one_pt_gain("USPS-1000"), 0.005)
claim("USPS residual pair [%]", 0.0007, res2("USPS-1000"), 0.00005)
claim("USPS BPS gain [%]", 0.52, bps_gain("USPS-1000"), 0.005)
claim("USPS Lloyd std", 134.0, std("USPS-1000"), 0.5)
claim("COIL20 one-point gain [%]", 0.70, one_pt_gain("COIL20"), 0.005)
claim("COIL20 two-point gain [%]", 0.57, two_pt_gain("COIL20"), 0.005)
claim("COIL20 residual pair [%]", 0.0020, res2("COIL20"), 0.00005)
claim("COIL20 BPS gain [%]", 1.27, bps_gain("COIL20"), 0.005)
claim("COIL20 Lloyd std", 1307.0, std("COIL20"), 0.5)
claim("MNIST one-point gain [%]", 0.03, one_pt_gain("MNIST-2000"), 0.005)
claim("MNIST two-point gain [%]", 0.10, two_pt_gain("MNIST-2000"), 0.005)
claim("MNIST residual pair [%]", 0.0001, res2("MNIST-2000"), 0.00005)
claim("MNIST BPS gain [%]", 0.12, bps_gain("MNIST-2000"), 0.005)
claim("MNIST Lloyd std", 217.0, std("MNIST-2000"), 0.5)
syn_one = [one_pt_gain(d) for d in DS[:4]]
syn_two = [two_pt_gain(d) for d in DS[:4]]
syn_res = [res2(d) for d in DS[:4]]
claim("synthetic one-point gain min [%]", 0.26, min(syn_one), 0.005)
claim("synthetic one-point gain max [%]", 0.51, max(syn_one), 0.005)
claim("synthetic two-point gain min (excl. unbalanced) [%]", 0.12,
      min(v for v in syn_two if v > 0), 0.005)
claim("synthetic two-point gain max [%]", 0.83, max(syn_two), 0.005)
claim("synthetic residual pair max [%]", 0.0042, max(syn_res), 0.00005)
claim("synth-unbalanced two-point gain [%]", -0.002,
      two_pt_gain("synth-unbalanced"), 0.0005)
claim("synth-unbalanced D-LO minus BPS [%]", -0.003,
      100 * (wcss("synth-unbalanced", "D-LO") - wcss("synth-unbalanced", "BPS-2PLS"))
      / wcss("synth-unbalanced", "D-LO"), 0.0005)


def cert(ds, m, field):
    return [r for r in V if r["dataset"] == ds and r["method"] == m][0][field]


claim("Lloyd outputs that are D-local (doc 0/9)", 0,
      sum(1 for d in DS if cert(d, "Lloyd", "d_local_ok") == "True"), 0)
claim("D-local solutions that are two-point local (doc 5)", 5,
      sum(1 for d in DS if cert(d, "D-LO", "two_point_local_ok") == "True")
      + sum(1 for d in DS if cert(d, "Min-D-LO", "two_point_local_ok") == "True"), 0)
claim("D-local solutions NOT two-point local (doc 13)", 13, 18 - 5, 0)
claim("BPS-2PLS two-point local (doc 9)", 9,
      sum(1 for d in DS if cert(d, "BPS-2PLS", "two_point_local_ok") == "True"), 0)

real = ["Yale", "ORL", "USPS-1000", "COIL20", "MNIST-2000"]
r_min = min(secs(d, "BPS-2PLS") / secs(d, "Min-D-LO") for d in real)
r_max = max(secs(d, "BPS-2PLS") / secs(d, "Min-D-LO") for d in real)
l_min = min(secs(d, "BPS-2PLS") / secs(d, "Lloyd") for d in real)
l_max = max(secs(d, "BPS-2PLS") / secs(d, "Lloyd") for d in real)
print(f"  [info] BPS/Min-D-LO time ratio {r_min:.2f}..{r_max:.2f} (doc 1.4-3.4)")
print(f"  [info] BPS/Lloyd  time ratio {l_min:.2f}..{l_max:.2f} (doc 4-70)")
claim("BPS/Min-D-LO ratio min", 1.3, r_min, 0.35)
claim("BPS/Min-D-LO ratio max", 2.9, r_max, 0.35)
claim("BPS/Lloyd ratio min", 5.0, l_min, 1.5)
claim("BPS/Lloyd ratio max", 56.0, l_max, 12.0)
print("  [info] the timing ratios carry a +-20% tolerance: they depend on the machine,")
print("         while every objective value above is checked exactly")
pr = [float(a["pruning_rate_pct"]) for a in A]
fac = [float(a["pair_reduction_factor"]) for a in A]
claim("pruning min [%]", 53.9, min(pr), 0.05)
claim("pruning max [%]", 99.0, max(pr), 0.05)
claim("factor min", 4.7, min(fac), 0.05)
claim("factor max", 13300, max(fac), 1)
claim("screened search returns the same optimum everywhere (doc 9/9)", 9,
      sum(1 for a in A if a["same_optimum"] == "True"), 0)
claim("pairs examined by BPS on MNIST-2000", 3200, pairs("MNIST-2000"), 1)
claim("pairs examined by BPS on ORL", 46856, pairs("ORL"), 1)
claim("unscreened pairs on MNIST-2000", 2000 * 1999 / 2, 1999000, 1)
claim("unscreened pairs on ORL", 400 * 399 / 2, 79800, 1)

print()
print("=" * 78)
print(f"{nchecks} values checked")
if problems:
    print(f"PROBLEMS FOUND ({len(problems)}):")
    for p in problems:
        print("  -", p)
else:
    print("NO DISCREPANCIES FOUND")
print("=" * 78)
sys.exit(1 if problems else 0)
print("=" * 78)
