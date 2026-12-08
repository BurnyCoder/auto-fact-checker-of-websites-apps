"""README assets regenerated from results/: examples, plain-words comparisons, run matrix and summary images.

Usage: runs inside `uv run python -m eval.report` (no command of its own). Every number it writes is read
from results/ (per-claim JSONL, power.json) or the summary dict eval.report builds from them; nothing is typed by hand.
Local context: four markdown blocks (readme_design, readme_better_worse, readme_examples, run_matrix) and three
figures (outcome_map.png, summary_social.png, poster.png). Examples are picked by a fixed rule printed next to
them (first item by id per gold label), so they are not cherry-picked.
Global context: README.md follows the project's README format: results in plain words and in expert terms, side-by-side
outputs of the method, baseline, control and ablation against the gold label, and one image each for an X/Twitter
post and a conference poster that summarise the paper.
Sources:
  X/Twitter single image: 16:9, 1600 x 900 px, at most 5 MB. These figures come from third-party guides; X itself
    publishes only an aspect-ratio range. https://buffer.com/free-tools/image-resizer/x ,
    https://influencermarketinghub.com/twitter-image-size/
  NeurIPS 2026 main-conference poster: 140 cm (W) x 90 cm (H), landscape. https://neurips.cc/Conferences/2026/PosterInstructions
  Matplotlib: imread/imshow for embedding figures, https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.imread.html ;
    ListedColormap, https://matplotlib.org/stable/api/_as_gen/matplotlib.colors.ListedColormap.html
"""

from __future__ import annotations

import json
import re
import textwrap
from collections import Counter
from urllib.parse import urlsplit

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import FancyBboxPatch, Patch

from eval import metrics as m
from eval.report import FIG, GRID, MUTED, RESULTS, ROOT, SERIES, TEXT, _style, heuristic_checkworthy, load, pct, pts
from factcheck.models import LABELS

# The app's verdict colours (extension/content.css highlight rules), so figures match what users see on screen.
LABEL_COLORS = {"Supported": "#2e9d4f", "Refuted": "#d93025", "Not Enough Evidence": "#80868b",
                "Conflicting Evidence/Cherrypicking": "#f0a400"}
NAME = {"Supported": "Supported", "Refuted": "Refuted", "Not Enough Evidence": "NEE",
        "Conflicting Evidence/Cherrypicking": "Conflicting"}
REPO = "https://github.com/BurnyCoder/auto-fact-checker-of-websites-apps"
EXPLORER = "https://burnycoder.github.io/auto-fact-checker-of-websites-apps/"
ARMS = ("closed_book", "web_blocked", "web_default")             # control, ablation, method (product)


# ---------------------------------------------------------------------------------------------- small helpers
def num(item_id: str) -> int:
    """Numeric part of an id such as 'dev-12' or '35988' (as strings, 'dev-10' would sort before 'dev-2')."""
    return int(re.sub(r"\D", "", str(item_id)) or 0)


def first_per_label(rows: list[dict], label_key: str = "gold", id_key: str = "id") -> list[dict]:
    """The fixed example rule: for each label (in LABELS order), the row with the lowest numeric id."""
    groups = [[r for r in rows if r[label_key] == lab] for lab in LABELS]
    return [min(g, key=lambda r: num(r[id_key])) for g in groups if g]


def direction(ci: list[float]) -> str:
    """Plain-words verdict on a difference from its 95 % CI: it must exclude 0 to count as better or worse."""
    lo, hi = ci
    return "better" if lo > 0 else "worse" if hi < 0 else "no detectable difference"


def cut(text, n: int = 200) -> str:
    """One line, at most n characters (plus '…'), safe inside a markdown table cell."""
    t = " ".join(str(text or "").split())
    t = t if len(t) <= n else t[: n - 1].rstrip() + "…"
    return t.replace("|", "\\|").replace("<", "&lt;")


def majority_label(rows: list[dict]) -> str:
    return Counter(r["gold"] for r in rows).most_common(1)[0][0]


def verdict_cell(pred: str | None, conf: float | None, gold: str) -> str:
    """'Refuted (82 %) ✓': label, stated confidence if any, and whether it matches the gold label."""
    if not pred:
        return "no verdict ✗"
    c = f" ({100 * conf:.0f} %)" if conf is not None else ""
    return f"{NAME.get(pred, pred)}{c} {'✓' if pred == gold else '✗'}"


def yes_no(flag: bool, gold: bool | None = None) -> str:
    return ("yes" if flag else "no") + ("" if gold is None else (" ✓" if flag == gold else " ✗"))


def domain(url: str) -> str:
    host = urlsplit(url).hostname or url
    return host.removeprefix("www.")


def iso(ddmmyyyy: str | None) -> str:
    """AVeriTeC claim dates are d-m-yyyy (not zero-padded, e.g. 9-9-2020); README shows zero-padded ISO dates, which sort."""
    d = (ddmmyyyy or "").split("-")
    return f"{d[2]}-{int(d[1]):02d}-{int(d[0]):02d}" if len(d) == 3 else "date unknown"


def preds(rows: list[dict], arm: str) -> list[str]:
    return [r["arms"][arm]["pred"] or "NONE" for r in rows]


# ---------------------------------------------------------------------------------------------- headline numbers
def headlines(summary: dict) -> list[tuple[bool, str]]:
    """(is_positive, sentence) pairs shared by the X/Twitter image and the poster, so both say the same thing."""
    c, h3, h4 = summary["confirmatory"], summary["h3"], summary["h4"]
    h1, h2 = c["H1"]["accuracy_diff"], c["H2"]["accuracy_diff"]
    d3 = h3["diff"]["accuracy_diff"]
    best = max(h4["baseline_all_positive_f1"], h4["baseline_heuristic_f1"])
    prod = c["arms"]["web_default"]["per_class"]
    return [
        (direction(h1["ci95"]) == "better",
         (f"Web tools beat memory: {pts(h1['diff'])} accuracy points (95 % CI {pts(h1['ci95'][0])} to {pts(h1['ci95'][1])}), "
         "with fact-check sites blocked")),
        (d3["lower_one_sided_95"] > -0.03,
         (f"Reading the claim through Windows OCR costs no detectable accuracy: {pts(d3['diff'])} points "
         f"(one-sided lower bound {pts(d3['lower_one_sided_95'])}; margin −3)")),
        (h4["f1_ci95"][0] > best,
         f"The claim extractor finds check-worthy sentences: F1 {h4['f1']:.2f} vs {best:.2f} for the best simple baseline"),
        (direction(h2["ci95"]) == "better",
         # the verdict word comes from the CI (direction()), so the sentence cannot claim "little" or "no" effect
         (f"Allowing existing fact-check sites: {direction(h2['ci95'])}, {pts(h2['diff'])} points "
          f"(95 % CI {pts(h2['ci95'][0])} to {pts(h2['ci95'][1])}; n = {c['H2']['n_paired']})")),
        (False, (f"Rare labels stay hard: product F1 {prod['Not Enough Evidence']['f1']:.2f} on 'Not Enough Evidence' and "
                f"{prod['Conflicting Evidence/Cherrypicking']['f1']:.2f} on 'Conflicting'")),
    ]


# ---------------------------------------------------------------------------------------------- markdown blocks
def block_design(power: dict) -> str:
    mdes = sorted(v["mde_at_n_web_80pct_power"] for v in power["comparisons"].values())
    return (f"The evaluation ran under a $10 API-equivalent cap, which limited the web-search comparisons to {power['n_web']} "
            f"claims (minimum detectable effect {100 * mdes[0]:.1f}–{100 * mdes[-1]:.1f} accuracy points at 80 % power, sized "
            f"from a {power['pilot_n']}-claim pilot), so small effects show up as \"inconclusive\", not as \"no effect\".\n")


def block_better_worse(summary: dict, rows: list[dict]) -> str:
    """Where the method is better, worse or indistinguishable, with the wording decided by each 95 % CI."""
    c, h3, h4 = summary["confirmatory"], summary["h3"], summary["h4"]
    arms = c["arms"]
    prod, abl = arms["web_default"], arms["web_blocked"]
    gold = [r["gold"] for r in rows]
    maj = majority_label(rows)
    base = c["baseline_majority_accuracy"]
    lo, hi = prod["accuracy_ci95"]
    vs_ctl = m.paired_bootstrap(m.accuracy, gold, preds(rows, "web_default"), preds(rows, "closed_book"))
    h1, h2 = c["H1"], c["H2"]
    lines = [
        (f"* **Method vs the always-\"{maj}\" baseline:** accuracy {pct(prod['accuracy'])} vs {pct(base)} → "
        f"**{direction([lo - base, hi - base])}** (the method's 95 % CI is {pct(lo)} to {pct(hi)}). Macro-F1 "
        f"{pct(prod['macro_f1'])} vs {pct(m.macro_f1(gold, [maj] * len(gold)))}: the baseline never predicts three of the four labels."),
        (f"* **Method vs the closed-book control** (descriptive, not a preregistered test): {pts(vs_ctl['diff'])} accuracy "
        f"points (95 % CI {pts(vs_ctl['ci95'][0])} to {pts(vs_ctl['ci95'][1])}) → **{direction(vs_ctl['ci95'])}**. The "
        f"preregistered retrieval test H1 (fact-check sites blocked − closed-book): {pts(h1['accuracy_diff']['diff'])} points → "
        f"**{direction(h1['accuracy_diff']['ci95'])}**."),
        (f"* **Method vs the ablation with fact-check sites blocked (H2):** accuracy {pts(h2['accuracy_diff']['diff'])} points "
        f"(95 % CI {pts(h2['accuracy_diff']['ci95'][0])} to {pts(h2['accuracy_diff']['ci95'][1])}) → "
        f"**{direction(h2['accuracy_diff']['ci95'])}** at n = {h2['n_paired']}; macro-F1 {pts(h2['macro_f1_diff']['diff'])} points "
        f"(95 % CI {pts(h2['macro_f1_diff']['ci95'][0])} to {pts(h2['macro_f1_diff']['ci95'][1])}) → "
        f"**{direction(h2['macro_f1_diff']['ci95'])}**."),
    ]
    pc_p, pc_b = prod["per_class"], abl["per_class"]
    per = "; ".join(f"{NAME[lab]} {pc_p[lab]['f1']:.2f} vs {pc_b[lab]['f1']:.2f} "
                    f"({'higher' if pc_p[lab]['f1'] > pc_b[lab]['f1'] else 'lower' if pc_p[lab]['f1'] < pc_b[lab]['f1'] else 'equal'})"
                    for lab in LABELS)
    rare = [lab for lab in LABELS if pc_p[lab]["support"] < 0.1 * prod["n"]]
    lines.append(f"* **Per label, method vs ablation (F1, not tested):** {per}. The rare labels "
                 f"({', '.join(NAME[lab] for lab in rare)}) have {min(pc_p[lab]['support'] for lab in rare)} claims each in the sample.")
    best_rare = {lab: max(arms[a]["per_class"][lab]["f1"] for a in ARMS) for lab in rare}
    common_min = min(pc_p[lab]["f1"] for lab in LABELS if lab not in rare)
    lines.append("* **Weak spot of every system: the rare labels.** Best F1 of any of the three systems: "
                 + ", ".join(f"{NAME[lab]} {v:.2f}" for lab, v in best_rare.items())
                 + f"; the method reaches {common_min:.2f} or more on the common labels.")
    d3 = h3["diff"]["accuracy_diff"]
    cells = h3["by_cell"]
    worst, best_cell = min(cells, key=lambda k: cells[k]["accuracy"]), max(cells, key=lambda k: cells[k]["accuracy"])
    ni = ("above the −3-point margin, so non-inferior" if d3["lower_one_sided_95"] > -0.03
          else "not above the −3-point margin, so non-inferiority is not shown")
    lines.append(f"* **Screen path vs exact text (H3):** OCR − exact {pts(d3['diff'])} points (95 % CI {pts(d3['ci95'][0])} to "
                 f"{pts(d3['ci95'][1])}) → **{direction(d3['ci95'])}**; the one-sided lower bound {pts(d3['lower_one_sided_95'])} is "
                 f"{ni}. By layout and font size (descriptive): lowest accuracy {pct(cells[worst]['accuracy'])} in {worst} "
                 f"(mean CER {pct(cells[worst]['cer_mean'], 2)}), highest {pct(cells[best_cell]['accuracy'])} in {best_cell}.")
    bases = {"number/quantity heuristic": h4["baseline_heuristic_f1"], "all positive": h4["baseline_all_positive_f1"],
             "stratified random": h4["baseline_random_f1_mean"]}
    top = max(bases.values())
    lean = ("it flags more sentences than the annotators did rather than missing them" if h4["recall"] > h4["precision"]
            else "it misses check-worthy sentences more often than it over-flags")
    lines.append(f"* **Claim extractor vs simple baselines (H4):** F1 {h4['f1']:.3f} (95 % CI {h4['f1_ci95'][0]:.3f}–"
                 f"{h4['f1_ci95'][1]:.3f}) vs " + ", ".join(f"{k} {v:.3f}" for k, v in bases.items())
                 + f" → **{direction([h4['f1_ci95'][0] - top, h4['f1_ci95'][1] - top])}** than every baseline. Precision "
                 f"{h4['precision']:.3f}, recall {h4['recall']:.3f}: {lean}.")
    gap = prod["mean_confidence"] - prod["accuracy"]
    half = next((s["accuracy"] for s in prod["selective"] if s["coverage"] == 0.5), None)
    lines.append(f"* **Confidence (method):** stated {pct(prod['mean_confidence'])} on average vs {pct(prod['accuracy'])} correct → "
                 f"{'over' if gap > 0 else 'under'}confident by {abs(100 * gap):.1f} points; the 50 % most confident verdicts were "
                 f"right {pct(half)} of the time.")
    return "\n".join(lines) + "\n"


def block_examples(summary: dict, rows: list[dict], h4_rows: list[dict]) -> str:
    """Concrete inputs and outputs for each system against the gold label, chosen by the fixed rule above."""
    maj = majority_label(rows)
    picked = first_per_label(rows)
    out = [(f"Selection rule (fixed in code, not hand-picked): the first claim by AVeriTeC dev id for each gold label in the "
           f"{len(rows)}-claim sample. **Gold** is the professional fact-checkers' label, ✓/✗ marks whether a system matched it, "
           "and the number in brackets is the system's stated confidence."), "",
           (f"| Claim (id, claim date) | Gold | Baseline: always \"{NAME[maj]}\" | Control: closed-book | "
           "Ablation: fact-check sites blocked | **Method: product** |"), "|---|---|---|---|---|---|"]
    for r in picked:
        cells = [verdict_cell(maj, None, r["gold"])] + [verdict_cell(r["arms"][a]["pred"], r["arms"][a]["confidence"], r["gold"])
                                                        for a in ARMS]
        out.append(f"| \"{cut(r['claim'], 140)}\" ({r['id']}, {iso(r['date'])}) | {NAME[r['gold']]} | " + " | ".join(cells) + " |")
    out += ["", f"What the method answered (excerpts cut at 200 characters; every verdict in full in the [explorer]({EXPLORER})):", ""]
    for r in picked:
        v = r["arms"]["web_default"]
        bits = [f"*explanation:* {cut(v['explanation'])}"]
        if v.get("correction"):
            bits.append(f"*correction:* {cut(v['correction'])}")
        src = next((s["url"] for s in v["sources"] if s.get("url")), None)
        if src:
            bits.append(f"*first source:* {domain(src)}")
        out.append(f"* **{r['id']}** · " + " · ".join(bits))
    # H3: the lowest-accuracy layout/font cell, first claim there that OCR misread at all
    cells = summary["h3"]["by_cell"]
    worst = min(cells, key=lambda k: cells[k]["accuracy"])
    lay, px = worst.rsplit("-", 1)
    ocr, clean = load("h3", "h3_ocr"), {x["item_id"]: x for x in load("h3", "h3_clean")}
    cand = sorted((x for x in ocr if x["layout"] == lay and f"{x['font_px']}px" == px and x["cer"] > 0 and x["item_id"] in clean),
                  key=lambda x: num(x["item_id"]))
    if cand:
        x, y = cand[0], clean[cand[0]["item_id"]]
        out += ["", "<details><summary>Screen path (H3): one claim as exact text and as read back by Windows OCR</summary>", "",
                (f"Selection rule: the first claim by id with at least one OCR error in the lowest-accuracy cell ({worst}). "
                f"{x['item_id']}, gold label **{NAME[x['gold']]}**."), "",
                "| Arm | Text the pipeline received | Claim it extracted | Verdict |", "|---|---|---|---|",
                (f"| Control: exact text | {cut(y['ocr_text'], 300)} | {cut(y.get('chosen_claim'), 200)} | "
                f"{verdict_cell(y.get('pred'), y.get('confidence'), y['gold'])} |"),
                (f"| **Method: rendered → Windows OCR** (CER {pct(x['cer'], 2)}) | {cut(x['ocr_text'], 300)} | "
                f"{cut(x.get('chosen_claim'), 200)} | {verdict_cell(x.get('pred'), x.get('confidence'), x['gold'])} |"), "", "</details>"]
    # H4: first two gold-positive and first two gold-negative CheckThat! sentences
    h4s = sorted(h4_rows, key=lambda r: num(r["item_id"]))
    pick = [r for r in h4s if r["gold"]][:2] + [r for r in h4s if not r["gold"]][:2]
    out += ["", "<details><summary>Claim extraction (H4): check-worthy or not, on CheckThat! 2024 test sentences</summary>", "",
            ("Selection rule: the first two sentences by id that the CheckThat! annotators marked check-worthy and the first two "
            "they marked not check-worthy."), "",
            "| Sentence (id) | Gold: check-worthy? | Baseline: number/quantity heuristic | **Method: extractor** | Claim the extractor wrote |",
            "|---|---|---|---|---|"]
    for r in pick:
        out.append(f"| \"{cut(r.get('text'), 160)}\" ({r['item_id']}) | {yes_no(r['gold'])} | "
                   f"{yes_no(heuristic_checkworthy(r.get('text', '')), r['gold'])} | {yes_no(r['pred'], r['gold'])} | "
                   f"{cut(r['claims'][0], 160) if r['claims'] else '–'} |")
    out += ["", "</details>"]
    return "\n".join(out) + "\n"


def block_run_matrix(summary: dict) -> str:
    """Every evaluation run, how runs differ, and their n (read from results). No model was trained or fine-tuned."""
    from eval.datasets import EXTRA_FACT_CHECKERS, fact_check_domains

    n_pub = len(fact_check_domains() | EXTRA_FACT_CHECKERS)
    p, c, h3, h4 = summary["pilot"]["arms"], summary["confirmatory"]["arms"], summary["h3"]["arms"], summary["h4"]
    arms3 = (f"`closed_book` (sandbox only) · `web_blocked` (web tools, {n_pub} fact-check publishers + fact-check URL paths "
             "blocked) · `web_default` (product: only dataset mirrors blocked)")
    rows = [
        "| # | Run | Data (split) | n | Conditions compared | Model and tools | Type | Report |", "|---|---|---|---|---|---|---|---|",
        ("| 0 | Development and debugging | AVeriTeC train, CheckThat! dev, synthetic text, live pages (never the test data) | "
        "– | – | Haiku 5.5 | development | "
        "[exp-00](reports/exp-00-development.md) |"),
        (f"| 1 | Pilot (sizes the study) | AVeriTeC train | {p['closed_book']['n']} claims × 3 | {arms3} | Haiku 5.5 agent; WebSearch ≤ 2, "
        "WebFetch ≤ 3, fetch_file, offline bash sandbox | exploratory | [exp-01](reports/exp-01-pilot.md) |"),
        (f"| 2 | H1/H2: retrieval vs memory; value of fact-check sites | AVeriTeC dev, label-stratified sample | "
        f"{c['web_default']['n']} claims × 3 | same 3 arms | same | confirmatory | [exp-02](reports/exp-02-h1-h2-retrieval.md) |"),
        (f"| 3 | H3: OCR capture channel | AVeriTeC dev (all) | {h3['h3_ocr']['n']} claims × 2 | `h3_clean` (exact text) vs "
        "`h3_ocr` (rendered in 2 layouts × 3 font sizes → Windows OCR); both extract, then verify closed-book | Haiku 5.5; "
        "Windows.Media.Ocr | confirmatory | [exp-03](reports/exp-03-h3-ocr.md) |"),
        (f"| 4 | H4: check-worthiness | CLEF CheckThat! 2024 Task 1 English test | {h4['n']} sentences | product extractor vs "
        "number/quantity heuristic, all-positive, stratified random | Haiku 5.5, no tools (zero-shot) | confirmatory | "
        "[exp-04](reports/exp-04-h4-checkworthiness.md) |"),
        (f"| 5 | E2: run-to-run variance | AVeriTeC dev sample | {summary['e2']['n']} claims × 3 runs | `closed_book` repeated | "
        "Haiku 5.5; sandbox | exploratory | [exp-05](reports/exp-05-e2-variance.md) |"),
        (f"| 6 | E3: correction faithfulness | the product's Refuted/Conflicting verdicts from row 2 | {summary['e3']['n']} "
        "corrections | correction vs the fact-checkers' justification | Haiku 5.5 judge, no tools | exploratory | "
        "[exp-06](reports/exp-06-e3-corrections.md) |"),
    ]
    return "\n".join(rows) + "\n"


# ---------------------------------------------------------------------------------------------- figures
def fig_outcome_map(rows: list[dict], maj: str, name: str = "outcome_map") -> str:
    """Every sampled claim (column) × system (row), coloured by predicted label; × marks a mismatch with gold."""
    order = sorted(rows, key=lambda r: (LABELS.index(r["gold"]), num(r["id"])))
    systems = [("Gold (fact-checkers)", None), (f"Baseline: always \"{NAME[maj]}\"", "maj"), ("Control: closed-book", "closed_book"),
               ("Ablation: fact-check sites blocked", "web_blocked"), ("Method: product", "web_default")]
    code = {lab: i for i, lab in enumerate(LABELS)}
    none = len(LABELS)                                       # white: no verdict

    def label_of(r, key):
        return r["gold"] if key is None else maj if key == "maj" else r["arms"][key]["pred"]
    grid = np.array([[code.get(label_of(r, key), none) for r in order] for _, key in systems])
    fig, ax = plt.subplots(figsize=(12, 3.1), dpi=150)
    ax.imshow(grid, cmap=ListedColormap([LABEL_COLORS[lab] for lab in LABELS] + ["#ffffff"]), vmin=-0.5, vmax=none + 0.5,
              aspect="auto", interpolation="nearest")
    ys, xs = np.nonzero(grid[1:] != grid[0])
    ax.scatter(xs, ys + 1, marker="x", s=7, color=TEXT, linewidths=0.6)
    ax.axhline(0.5, color="white", linewidth=4)
    counts = [sum(r["gold"] == lab for r in order) for lab in LABELS]
    edges = np.cumsum(counts)
    for e in edges[:-1]:
        ax.axvline(e - 0.5, color="white", linewidth=2.5)
    ax.set_xticks([e - n / 2 - 0.5 for e, n in zip(edges, counts)],
                  [f"{NAME[lab]}\n(n = {n})" for lab, n in zip(LABELS, counts)], fontsize=8, color=TEXT)
    ax.set_xlabel("Claims, grouped by gold label", fontsize=8, color=MUTED)
    ax.set_yticks(range(len(systems)), [s for s, _ in systems], fontsize=8.5, color=TEXT)
    ax.tick_params(length=0)
    for i in range(1, len(systems)):
        ax.text(len(order) + 1, i, f"accuracy {np.mean(grid[i] == grid[0]):.1%}", va="center", fontsize=8, color=TEXT)
    ax.set_xlim(-0.5, len(order) - 0.5)
    ax.spines[:].set_visible(False)
    handles = [Patch(color=LABEL_COLORS[lab], label=NAME[lab]) for lab in LABELS]
    handles.append(plt.Line2D([], [], marker="x", linestyle="", color=TEXT, label="differs from gold"))
    ax.legend(handles=handles, ncol=5, fontsize=7.5, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.02))
    ax.set_title(f"All {len(order)} AVeriTeC dev claims of the confirmatory sample: predicted label per system", fontsize=10,
                 color=TEXT, loc="left", pad=22)
    fig.tight_layout()
    path = FIG / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    return path.name


def _accuracy_bars(ax, summary: dict, maj: str, fs: float) -> None:
    """Majority baseline, control, ablation and method accuracy with 95 % bootstrap CIs (shared by both summary images)."""
    c = summary["confirmatory"]
    names = [f"Always\n\"{NAME[maj]}\"", "Closed-book\n(no web)", "Web, fact-check\nsites blocked", "Product\n(default web)"]
    vals = [c["baseline_majority_accuracy"]] + [c["arms"][a]["accuracy"] for a in ARMS]
    cis = [None] + [c["arms"][a]["accuracy_ci95"] for a in ARMS]
    for i, (v, ci_) in enumerate(zip(vals, cis)):
        ax.bar(i, v, width=0.62, color="#b8b7b0" if i == 0 else SERIES[i - 1], edgecolor="white", linewidth=2)
        if ci_:
            ax.errorbar(i, v, yerr=[[v - ci_[0]], [ci_[1] - v]], color=TEXT, capsize=4, linewidth=1)
        ax.text(i, (ci_[1] if ci_ else v) + 0.02, f"{v:.0%}", ha="center", fontsize=fs, color=TEXT)
    ax.set_xticks(range(4), names, fontsize=fs * 0.85, color=TEXT)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Label accuracy", fontsize=fs * 0.9, color=MUTED)
    ax.set_title(f"{c['arms']['web_default']['n']} AVeriTeC dev claims (95 % CI)", fontsize=fs, color=TEXT, loc="left")
    _style(ax)
    ax.tick_params(labelsize=fs * 0.8)


def _pipeline(ax, fs: float) -> None:
    """Four boxes with arrows: capture → extract → verify with tools → verdict."""
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 10)
    ax.axis("off")
    steps = ["Screen text\nChrome extension or\nWindows OCR", "Extract claims\natomic, check-worthy\n(Haiku, no tools)",
             "Verify each claim\nHaiku agent: web search,\nfetch, sandboxed code", "Verdict\nlabel · confidence + why\nsources · correction"]
    for i, s in enumerate(steps):
        x = 1 + i * 25
        ax.add_patch(FancyBboxPatch((x, 0.6), 21, 8.8, boxstyle="round,pad=0.2,rounding_size=1.2",
                                    facecolor="#eef4fc" if i in (1, 2) else "#f2f1ee", edgecolor="#b8b7b0", linewidth=1))
        ax.text(x + 10.5, 5, s, ha="center", va="center", fontsize=fs, color=TEXT, linespacing=1.3)
        if i < 3:
            ax.annotate("", xy=(x + 24.6, 5), xytext=(x + 21.6, 5), arrowprops={"arrowstyle": "-|>", "color": MUTED, "lw": 1.2})


def _bullets(ax, items: list[tuple[bool | None, str]], fs: float, width: int, top: float = 0.98, gap: float = 0.4) -> None:
    """Green ✓ / red ✗ / plain • bullets, wrapped to `width` characters, stacked from `top` (axes fraction)."""
    ax.axis("off")
    line_h = fs * 1.45 / 72 / (ax.get_position().height * ax.figure.get_figheight())
    y = top
    for ok, text in items:
        mark, color = ("✓", LABEL_COLORS["Supported"]) if ok is True else ("✗", LABEL_COLORS["Refuted"]) if ok is False else ("•", MUTED)
        wrapped = textwrap.fill(text, width)
        ax.text(0.0, y, mark, transform=ax.transAxes, va="top", fontsize=fs, color=color, weight="bold")
        ax.text(0.045, y, wrapped, transform=ax.transAxes, va="top", fontsize=fs, color=TEXT, linespacing=1.3)
        y -= line_h * (wrapped.count("\n") + 1) * 1.05 + line_h * gap


def fig_social(summary: dict, maj: str, name: str = "summary_social") -> str:
    """One 1600 x 900 image (16:9) that explains the whole paper in an X/Twitter post."""
    fig = plt.figure(figsize=(8, 4.5), dpi=200)
    fig.text(0.035, 0.94, "Fact-checking what you see", fontsize=19, weight="bold", color=TEXT, va="top")
    fig.text(0.035, 0.855, "A tool-using Claude Haiku 5.5 agent checks the claims on your screen, in Chrome and in any "
             "desktop app.", fontsize=8.5, color=MUTED, va="top")
    _pipeline(fig.add_axes([0.02, 0.62, 0.96, 0.2]), fs=6.6)
    _accuracy_bars(fig.add_axes([0.075, 0.16, 0.39, 0.38]), summary, maj, fs=7)
    fig.text(0.52, 0.575, "Preregistered evaluation", fontsize=8.5, weight="bold", color=TEXT)
    _bullets(fig.add_axes([0.52, 0.12, 0.46, 0.43]), headlines(summary), fs=7.2, width=60)
    fig.text(0.035, 0.022, f"Code, paper, per-claim data and interactive explorer: {REPO.removeprefix('https://')}",
             fontsize=7, color=MUTED)
    path = FIG / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    return path.name


def _panel(fig, rect: list[float], title: str, items: list[tuple[bool | None, str]], fs: float = 15, color: str = SERIES[0]) -> None:
    """A rounded poster panel with a coloured title and wrapped bullets."""
    ax = fig.add_axes(rect)
    ax.axis("off")
    ax.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.015", transform=ax.transAxes,
                                facecolor="#f7f6f3", edgecolor=GRID, linewidth=1.5, clip_on=False))
    ax.text(0.04, 0.975, title, transform=ax.transAxes, va="top", fontsize=fs * 1.4, weight="bold", color=color)
    title_h = fs * 1.4 * 2.0 / 72 / (rect[3] * fig.get_figheight())
    width = int(rect[2] * fig.get_figwidth() * 0.9 * 72 / (fs * 0.56))
    inner = fig.add_axes([rect[0] + 0.04 * rect[2], rect[1], rect[2] * 0.92, rect[3] * (0.975 - title_h)])
    _bullets(inner, items, fs=fs, width=width, top=1.0, gap=0.35)


def _image(fig, rect: list[float], path, caption: str | None = None, fs: float = 13) -> None:
    ax = fig.add_axes(rect)
    ax.imshow(plt.imread(path))
    ax.axis("off")
    if caption:
        ax.set_title(caption, fontsize=fs, color=MUTED, loc="left")


def fig_poster(summary: dict, maj: str, claim_span: str, name: str = "poster") -> str:
    """Conference poster (NeurIPS 2026 main-conference format, 140 x 90 cm landscape) summarising the whole paper."""
    c, h3, h4 = summary["confirmatory"], summary["h3"], summary["h4"]
    date = re.search(r'^date: "([^"]+)"', (ROOT / "reports" / "paper" / "paper.md").read_text(encoding="utf-8"), re.MULTILINE)
    fig = plt.figure(figsize=(28, 18), dpi=100)              # 14:9, the 140 x 90 cm aspect ratio
    head = fig.add_axes([0, 0.885, 1, 0.115])
    head.axis("off")
    head.add_patch(plt.Rectangle((0, 0), 1, 1, transform=head.transAxes, color="#1d3557"))
    head.text(0.015, 0.74, "Fact-Checking What You See", fontsize=46, weight="bold", color="white", va="center")
    head.text(0.015, 0.40, "A tool-using Claude Haiku 5.5 agent for browser and desktop text, with a preregistered evaluation of "
              "retrieval, leakage, OCR capture and check-worthiness", fontsize=21, color="#dfe7f2", va="center")
    head.text(0.015, 0.13, f"Libor \"Burny\" Burian · Hypercurious Lab · {date.group(1) if date else ''}", fontsize=18,
              color="#dfe7f2", va="center")
    head.text(0.985, 0.13, REPO.removeprefix("https://"), fontsize=16, color="#dfe7f2", va="center", ha="right")
    x = [0.012, 0.258, 0.504, 0.75]
    w = 0.238
    _panel(fig, [x[0], 0.635, w, 0.235], "Why", [
        (None, "People read factual claims in chat apps, PDFs and feeds, not only on web pages."),
        (None, "Browser fact-checkers exist (e.g. OpenErrata); none we found reads arbitrary desktop apps with an on-screen overlay."),
        (None, ("Questions: do web tools beat the model's memory once existing fact-checks are blocked? How much do fact-check "
               "sites add? Does reading pixels (OCR) cost accuracy? Does the extractor pick the right sentences?"))])
    _panel(fig, [x[0], 0.415, w, 0.2], "What is new", [
        (None, "Open-source app: Chrome extension + Windows OCR overlay, one verifier for both."),
        (None, "Verdicts with confidence and its reasoning, quote-checked sources and sourced corrections."),
        (None, "Preregistered evaluation with a leakage audit of what a live-web agent actually saw."),
        (None, "Every model call in a committed cost ledger.")])
    _image(fig, [x[0], 0.03, w, 0.36], ROOT / "docs" / "images" / "extension-demo.png",
           "Real product output: Chrome extension, real Haiku verdicts")
    _panel(fig, [x[1], 0.03, w, 0.84], "Method", [], fs=15)
    _image(fig, [x[1] + 0.006, 0.6, w - 0.012, 0.23], FIG / "architecture.png")
    power = json.loads((RESULTS / "power.json").read_text(encoding="utf-8"))
    mdes = sorted(v["mde_at_n_web_80pct_power"] for v in power["comparisons"].values())
    _bullets(fig.add_axes([x[1] + 0.01, 0.05, w - 0.02, 0.54]), [
        (None, "Extract: one tool-less Haiku call returns atomic, self-contained, check-worthy claims with exact spans."),
        (None, ("Verify: one isolated agent per claim with WebSearch (≤ 2), WebFetch (≤ 3), fetch_file and bash in an "
               "offline bubblewrap sandbox; the verdict is JSON-schema-enforced.")),
        (None, "Check: verdict rules + one repair pass; cited URLs must be in the agent's own tool results; quotes are re-fetched."),
        (None, (f"Data: AVeriTeC dev ({c['arms']['web_default']['n']}-claim stratified sample for the web arms, "
               f"{h3['arms']['h3_ocr']['n']} for OCR); CheckThat! 2024 Task 1 English test ({h4['n']} sentences).")),
        (None, "Arms: closed-book control · web with fact-check sites blocked (ablation) · default web (product)."),
        (None, (f"Preregistered (tag prereg-v1): McNemar, bootstrap CIs, non-inferiority margin 3 points, permutation "
               f"test, Holm. $10 cap → n = {power['n_web']}, MDE {100 * mdes[0]:.1f}–{100 * mdes[-1]:.1f} points."))],
        fs=15, width=46, gap=0.45)
    # results area, top to bottom: accuracy | check-worthiness, then calibration across both columns, then the outcome map
    _image(fig, [x[2], 0.715, w, 0.15], FIG / "confirmatory_accuracy.png", "H1/H2: accuracy by condition")
    _image(fig, [x[3], 0.715, w, 0.15], FIG / "h4_checkworthiness.png", "H4: check-worthiness F1 vs simple baselines")
    _image(fig, [x[2], 0.549, 2 * w + 0.008, 0.143], FIG / "confirmatory_calibration.png", "Calibration of stated confidence")
    _image(fig, [x[2], 0.33, 2 * w + 0.008, 0.215], FIG / "outcome_map.png")
    _panel(fig, [x[2], 0.03, w, 0.29], "Results", [(ok, t) for ok, t in headlines(summary)[:3]] + [
        (None, (f"Calibration: stated {pct(c['arms']['web_default']['mean_confidence'])} vs {pct(c['arms']['web_default']['accuracy'])} "
               f"correct; Fleiss' κ across 3 runs {summary['e2']['fleiss_kappa']:.2f}."))], fs=14, color=LABEL_COLORS["Supported"])
    audit = c["audit"]["web_blocked"]["factcheck_seen_rate"]
    _panel(fig, [x[3], 0.03, w, 0.29], "Negative results and limits", [(ok, t) for ok, t in headlines(summary)[3:]] + [
        (False, f"Leakage: fact-check titles/URLs reached the blocked arm for {pct(audit)} of claims via unblocked outlets."),
        (None, (f"The sampled AVeriTeC claims ({claim_span}) are far older than Haiku 5.5's training cutoff (June 2026, Anthropic "
               "models overview), so the model may already have seen their fact-checks; OCR was tested on clean renders, "
               "not real screens.")),
        (None, "Next: real screens, newer claims, larger samples for rare labels (code, data and explorer: see header).")],
        fs=14, color=LABEL_COLORS["Refuted"])
    path = FIG / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    return path.name


# ---------------------------------------------------------------------------------------------- entry point
def build(summary: dict, rows: list[dict], h4_rows: list[dict]) -> dict[str, str]:
    """Called by eval.report.main after summary and the explorer rows exist; returns the README blocks."""
    if not rows or not all(k in summary for k in ("pilot", "confirmatory", "h3", "h4", "e2", "e3")):
        return {}
    power = json.loads((RESULTS / "power.json").read_text(encoding="utf-8"))
    maj = majority_label(rows)
    fig_outcome_map(rows, maj)
    fig_social(summary, maj)
    dates = sorted(iso(r["date"]) for r in rows if r.get("date"))   # claim dates of the sample, ISO so they sort
    fig_poster(summary, maj, f"{dates[0]} to {dates[-1]}")     # embeds outcome_map.png, so it comes after it
    return {"readme_design": block_design(power), "readme_better_worse": block_better_worse(summary, rows),
            "readme_examples": block_examples(summary, rows, h4_rows), "run_matrix": block_run_matrix(summary)}
