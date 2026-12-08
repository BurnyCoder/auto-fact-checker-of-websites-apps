# auto-fact-checker-of-websites-apps

**Fact-check the claims you see, in Chrome and in any desktop app (Discord, Slack, PDFs, ...).**
A Chrome extension underlines claims inline on web pages; for everything else, Windows OCR reads the
screen and a click-through overlay boxes each claim. Every claim is checked by a
[Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview.md) agent running **Haiku 5.5** with web search, page fetch, an audited
file-download tool and a **sandboxed bash shell** (python/numpy/pandas/sympy, node, deno, gcc, … inside
bubblewrap in WSL2). Each verdict carries one of the four [AVeriTeC](https://arxiv.org/abs/2305.13117) labels, a **confidence score with the
reasoning for that confidence**, sources with quote checks, and, for false or cherry-picked claims, a
**sourced correction**.

![Animated demo: the Chrome extension checks the Wikipedia article "Great Wall of China"; claims get dotted underlines, three turn green as live Haiku verdicts arrive, and hovering one opens its verdict card](docs/images/extension-demo.gif)

*Real run, sped up 4×: `Alt+Shift+F` on the Wikipedia article "Great Wall of China". Every claim found gets a dotted
underline, the first three turn green as live Haiku verdicts arrive (no cache), and hovering one opens its card with the
label, confidence, the reasoning for that confidence, the explanation and quote-checked sources. Recorded 2026-12-08 with
`scripts/demo_extension.py --gif`.*

| Browser (extension, real Haiku verdicts on a live page) | Desktop (overlay on a rendered chat, real Haiku verdicts) |
|---|---|
| ![Chrome extension underlining verified claims](docs/images/extension-demo.png) | ![Overlay boxes with verdict tags](docs/images/overlay-demo.png) |

![Side panel with confidence reasoning, computations and sources](docs/images/panel-demo.png)

## At a glance

**Why:** misinformation reaches people wherever they read, not only on web pages. Existing tools
(e.g. [OpenErrata](https://github.com/ZeroPathAI/OpenErrata), [Loki](https://arxiv.org/abs/2410.01794)) cover the browser or a text box; none we found reads arbitrary desktop apps
with an on-screen overlay ([literature review](reports/literature-review.md)).

**Method in one line:** captured text → Haiku extracts atomic, self-contained, check-worthy claims (the
decomposition idea of [SAFE](https://arxiv.org/abs/2403.18802)) → one Haiku agent per claim gathers evidence with tools and returns a
schema-enforced verdict → our code checks the verdict rules, that cited URLs appeared in the agent's own
results, and that quotes really appear on the cited pages.

**What is new:** one verifier behind two capture paths (exact page text in Chrome, OCR of any desktop window); verdicts
with a stated confidence *and its reasoning*, quote-checked sources and sourced corrections; a preregistered evaluation
that measures what retrieval, existing fact-check sites and the OCR channel each contribute, with a leakage audit of what
the live-web agent actually saw; every model call recorded in a committed cost ledger.

**Main results** (preregistered; positive and negative; details in [Results](#results-preregistered-evaluation)):

<!-- GEN:readme_results -->
* **H1. Web tools (fact-check sites blocked) vs answering from memory:** +21.7 accuracy points (95 % CI +11.7 to +30.8; n = 120; Holm-adjusted p < 0.001) → **supported**.
* **H2. Allowing existing fact-check sites vs blocking them:** +1.7 accuracy points (95 % CI -5.8 to +9.2; n = 120; Holm-adjusted p = 0.412) → not supported (inconclusive at this sample size).
* **H3. Reading the claim through rendering + Windows OCR vs exact text:** +0.8 points (one-sided 95 % lower bound -2.0; margin −3; n = 500; mean OCR character error rate 1.09 %) → **non-inferior**.
* **H4. Finding check-worthy sentences (CheckThat! 2024):** F1 0.759 vs best simple baseline 0.424 (Holm-adjusted p < 0.001) → **supported**.
* **Confidence calibration (product setting):** mean stated confidence 78.5 % vs accuracy 71.7 %; Brier 0.157, ECE 0.104.
* **Run-to-run variance (E2):** Fleiss' κ = 0.68 across 3 runs; same label in all runs for 68.0 % of claims.
* **Corrections (E3):** of 87 corrections, the judge found 45 consistent with the professional fact-check, 33 partially, 3 contradicting, and 6 where the professional verdict says the claim was true.
<!-- /GEN:readme_results -->

**Features** ([full list](#features)): Chrome MV3 extension with inline underlines and hover cards; whole-screen or
drag-a-box OCR checks of any app; overlay and side panel; sandboxed code execution for the agent; hard budget cap.
**Technologies** ([full list](#technologies)): Python 3.13, Claude Agent SDK (Haiku 5.5), PySide6, FastAPI,
Windows.Media.Ocr, bubblewrap in WSL2, Chrome MV3, Playwright, pytest, uv.

## The paper in one picture

![The whole paper in one image for an X/Twitter post: pipeline, accuracy of baseline, control, ablation and method, and the positive and negative results](reports/figures/summary_social.png)

<details><summary>Poster version (NeurIPS 2026 main-conference format, 140 × 90 cm landscape; click to expand)</summary>

![Poster summarising the paper: motivation, novelty, method, architecture, results, negative results and limitations](reports/figures/poster.png)

</details>

Both images are generated from `results/` by `uv run python -m eval.report` (every number in them is computed, none typed).
Paper: [PDF](reports/paper/paper.pdf) · [interactive results explorer](https://burnycoder.github.io/auto-fact-checker-of-websites-apps/) (every claim, every verdict, filterable charts) ·
per-claim results on Hugging Face: [dataset](https://huggingface.co/datasets/BurnyCoder/fact-check-what-you-see-results)
in the [collection](https://huggingface.co/collections/BurnyCoder/fact-checking-what-you-see-6af6bc948adcba118612a856).

## In plain words, and for experts

**In plain words.** You read something on a screen: a news article, a chat message, a PDF. This app picks out the
sentences that state checkable facts and asks an AI model (Claude Haiku 5.5) to check each one the way a careful person
would: search the web, open the pages, download the data and do the arithmetic. Each claim is then marked true (green),
false (red), misleading (amber) or "not enough evidence" (grey), with how sure the AI is and why, the sources it used, and
for false claims a corrected version. We tested it on real claims that professional fact-checkers had already checked.
With web access it agreed with them clearly more often than when answering from memory. Reading the text off the screen
as pixels did not make it measurably worse. It picked out the sentences fact-checkers consider worth checking far better
than simple rules. Its weak spot is claims where the honest answer is "not enough evidence" or "true but misleading".

**For experts.** Two capture channels (an MV3 content script with exact DOM text; Windows.Media.Ocr over screenshots with
geometric line grouping) feed a zero-shot, tool-less extractor that returns atomic, decontextualised, check-worthy claims
with character spans. Each claim is verified by an isolated Claude Agent SDK session (Haiku 5.5; no user settings, memory
or connectors) with WebSearch/WebFetch caps enforced by PreToolUse hooks, an SSRF-safe download tool and a network-less
bubblewrap sandbox. The output is JSON-schema-constrained to an AVeriTeC label, a verbalised confidence with its rationale,
sources and an optional correction, then post-validated (rule checks with one repair pass, URL-in-trace provenance, live
quote re-fetch). The evaluation was preregistered (git tag `prereg-v1`):
* label accuracy on AVeriTeC dev against a closed-book control and a fact-check-blocked ablation (exact one-sided McNemar, Holm)
* paired-bootstrap non-inferiority for the OCR channel
* approximate-randomisation F1 against simple baselines on CheckThat! 2024 Task 1
* a leakage audit of tool outputs with a sensitivity re-analysis
* calibration (Brier, equal-mass ECE, selective accuracy)
* exploratory: run-to-run Fleiss' κ, and an LLM judge for the corrections

## Results (preregistered evaluation)

Benchmarks: [AVeriTeC](https://arxiv.org/abs/2305.13117) dev claims (real-world fact-checked claims, 4 labels) and [CLEF CheckThat! 2024](https://checkthat.gitlab.io/clef2024/task1) Task 1
(check-worthiness). Hypotheses, metrics, sample sizes and decision rules were frozen in
[`reports/preregistration.md`](reports/preregistration.md) (git tag `prereg-v1`) before any confirmatory run.
<!-- GEN:readme_design -->
The evaluation ran under a $10 API-equivalent cap, which limited the web-search comparisons to 120 claims (minimum detectable effect 13.5–17.5 accuracy points at 80 % power, sized from a 25-claim pilot), so small effects show up as "inconclusive", not as "no effect".
<!-- /GEN:readme_design -->

<!-- GEN:eval_table -->
| Role | System | Benchmark | Metric | Score |
|---|---|---|---|---|
| Baseline | Always 'Refuted' (majority class) | AVeriTeC dev sample (n = 120) | accuracy | 60.8 % |
| Baseline | Uniform random label | AVeriTeC dev sample | accuracy | 25.0 % (expected) |
| Control (no retrieval) | Closed-book (no web) | AVeriTeC dev sample | accuracy / macro-F1 | 48.3 % / 41.6 % |
| Ablation (no fact-check sites) | Web, fact-check sites blocked | AVeriTeC dev sample | accuracy / macro-F1 | 70.0 % / 53.0 % |
| **Method (product)** | Web, default (product) | AVeriTeC dev sample | accuracy / macro-F1 | 71.7 % / 50.9 % |
| Control (ideal capture) | Clean text → extract → closed-book verify | AVeriTeC dev (n = 500) | accuracy | 49.0 % |
| **Method (screen path)** | Rendered → OCR → extract → closed-book verify | AVeriTeC dev (n = 500) | accuracy | 49.8 % |
| **Method** | Product extractor | CheckThat! 2024 T1 EN test (n = 341) | F1 | 0.759 |
| Baseline | Number/quantity heuristic | CheckThat! 2024 T1 EN test | F1 | 0.424 |
| Baseline | All positive | CheckThat! 2024 T1 EN test | F1 | 0.410 |
| Control | Stratified random | CheckThat! 2024 T1 EN test | F1 | 0.256 |
<!-- /GEN:eval_table -->

### Where the method is better or worse, in plain words

Each verdict below follows from the 95 % confidence interval: **better** or **worse** only if the interval excludes zero,
otherwise **no detectable difference** at this sample size, which does not mean "no difference".

<!-- GEN:readme_better_worse -->
* **Method vs the always-"Refuted" baseline:** accuracy 71.7 % vs 60.8 % → **better** (the method's 95 % CI is 63.3 % to 79.2 %). Macro-F1 50.9 % vs 18.9 %: the baseline never predicts three of the four labels.
* **Method vs the closed-book control** (descriptive, not a preregistered test): +23.3 accuracy points (95 % CI +13.3 to +33.3) → **better**. The preregistered retrieval test H1 (fact-check sites blocked − closed-book): +21.7 points → **better**.
* **Method vs the ablation with fact-check sites blocked (H2):** accuracy +1.7 points (95 % CI -5.8 to +9.2) → **no detectable difference** at n = 120; macro-F1 -2.1 points (95 % CI -13.8 to +10.6) → **no detectable difference**.
* **Per label, method vs ablation (F1, not tested):** Supported 0.86 vs 0.79 (higher); Refuted 0.81 vs 0.80 (higher); NEE 0.15 vs 0.24 (lower); Conflicting 0.21 vs 0.30 (lower). The rare labels (NEE, Conflicting) have 9 claims each in the sample.
* **Weak spot of every system: the rare labels.** Best F1 of any of the three systems: NEE 0.24, Conflicting 0.36; the method reaches 0.81 or more on the common labels.
* **Screen path vs exact text (H3):** OCR − exact +0.8 points (95 % CI -2.4 to +4.0) → **no detectable difference**; the one-sided lower bound -2.0 is above the −3-point margin, so non-inferior. By layout and font size (descriptive): lowest accuracy 38.1 % in chat-13px (mean CER 1.33 %), highest 55.4 % in chat-18px.
* **Claim extractor vs simple baselines (H4):** F1 0.759 (95 % CI 0.689–0.820) vs number/quantity heuristic 0.424, all positive 0.410, stratified random 0.256 → **better** than every baseline. Precision 0.670, recall 0.875: it flags more sentences than the annotators did rather than missing them.
* **Confidence (method):** stated 78.5 % on average vs 71.7 % correct → overconfident by 6.8 points; the 50 % most confident verdicts were right 90.0 % of the time.
<!-- /GEN:readme_better_worse -->

The extractor rows measure the prompt that was evaluated (a capped claim list). After the evaluation the app switched
to exhaustive per-sentence extraction with no cap (2026-11-13,
[coverage measurement](reports/generated/extraction-coverage.md)); that version has not been run on these benchmarks.

### Figures

| Accuracy by condition (95 % bootstrap CIs; dashed line: majority class) | Check-worthiness F1 vs simple baselines |
|---|---|
| ![Accuracy by condition](reports/figures/confirmatory_accuracy.png) | ![Check-worthiness F1 of the extractor vs heuristic, all-positive and random baselines](reports/figures/h4_checkworthiness.png) |
| **Calibration: reliability diagram and selective accuracy** | **Confusion matrices (rows: gold label, columns: predicted)** |
| ![Reliability diagram and selective accuracy for the three conditions](reports/figures/confirmatory_calibration.png) | ![Confusion matrices of the closed-book, blocked and default conditions](reports/figures/confirmatory_confusion.png) |

![Every claim of the confirmatory sample as a column, coloured by the label each system predicted; crosses mark disagreement with the gold label](reports/figures/outcome_map.png)

*Outcome map: every one of the sampled claims (columns, grouped by gold label) for the baseline, control, ablation and
method (rows), coloured by the predicted label; × marks a mismatch with the professional fact-checkers' label. It shows all
claims, so nothing is cherry-picked. The closed-book control falls back on "Not Enough Evidence" (grey) far more often than
the web conditions; all systems struggle on the two rare labels on the right.*

### Concrete examples: inputs, outputs and the gold label

<!-- GEN:readme_examples -->
Selection rule (fixed in code, not hand-picked): the first claim by AVeriTeC dev id for each gold label in the 120-claim sample. **Gold** is the professional fact-checkers' label, ✓/✗ marks whether a system matched it, and the number in brackets is the system's stated confidence.

| Claim (id, claim date) | Gold | Baseline: always "Refuted" | Control: closed-book | Ablation: fact-check sites blocked | **Method: product** |
|---|---|---|---|---|---|
| "Speaker Robin Vos lost a Republican-held seat in the 2018 election for the first time." (dev-36, 2020-10-25) | Supported | Refuted ✗ | Refuted (80 %) ✗ | Refuted (80 %) ✗ | Refuted (60 %) ✗ |
| "Trump Administration claimed songwriter Billie Eilish Is Destroying Our Country In Leaked Documents" (dev-1, 2020-10-31) | Refuted | Refuted ✓ | NEE (70 %) ✗ | Refuted (85 %) ✓ | Refuted (82 %) ✓ |
| "Ivermectin is a treatment for coronavirus." (dev-26, 2020-10-26) | NEE | Refuted ✗ | Refuted (80 %) ✗ | Refuted (85 %) ✗ | Refuted (85 %) ✗ |
| "Donald Trump, when he thinks of climate change, he says hoax. Well, guess what? Speaking of hoaxes, remember what he said about these incre…" (dev-10, 2020-10-30) | Conflicting | Refuted ✗ | Conflicting (50 %) ✓ | Conflicting (60 %) ✓ | Conflicting (60 %) ✓ |

What the method answered (excerpts cut at 200 characters; every verdict in full in the [explorer](https://burnycoder.github.io/auto-fact-checker-of-websites-apps/)):

* **dev-36** · *explanation:* The claim attributes a 2018 loss of a Republican-held seat to Speaker Robin Vos. The evidence documents that the Republican-held 14th Assembly District seat flipped to Democrat Robyn Vining in 2018,… · *correction:* In the 2018 election, Democrat Robyn Vining won Wisconsin's Republican-held 14th Assembly District seat by about 140 votes; Speaker Robin Vos did not lose a seat in 2018. · *first source:* ballotpedia.org
* **dev-1** · *explanation:* The leaked 2020 Trump campaign vetting documents did include the phrase "destroying our country and everything we care about," but it was a quote of Billie Eilish's own August 2020 remark about Trump… · *correction:* Leaked documents from the Trump administration's COVID-19 ad campaign vetting (about a roughly $250 million campaign) quoted Billie Eilish's own statement that Trump is "destroying our country and ev… · *first source:* leadstories.com
* **dev-26** · *explanation:* As of October 2020, ivermectin had only shown antiviral activity against SARS-CoV-2 in laboratory (in vitro) studies, and the doses needed were thought to be potentially toxic in humans. No clinical… · *correction:* As of October 2020, ivermectin was being studied as a possible COVID-19 treatment: it had shown activity against SARS-CoV-2 in laboratory studies, but it was not an established or approved treatment… · *first source:* pmc.ncbi.nlm.nih.gov
* **dev-10** · *explanation:* The claim mixes a real but unconfirmed story with a distorted quote. Axios reported, citing sources, that Trump floated nuking hurricanes, and Trump denied saying it, so "he actually said" is not est… · *correction:* In August 2019 Axios reported, citing anonymous sources, that Trump had floated using nuclear bombs against Atlantic hurricanes; Trump denied saying it. In his July 4, 2019 "Salute to America" speech… · *first source:* axios.com

<details><summary>Screen path (H3): one claim as exact text and as read back by Windows OCR</summary>

Selection rule: the first claim by id with at least one OCR error in the lowest-accuracy cell (chat-13px). dev-7, gold label **Supported**.

| Arm | Text the pipeline received | Claim it extracted | Verdict |
|---|---|---|---|
| Control: exact text | Why should you pay more taxes than Donald Trump pays? And that’s a fact. $750. Remember what he said when that was raised a while ago, how he only pays … He said, ‘Because I’m smart. I know how to game the system.’ | Donald Trump said, "Because I'm smart. I know how to game the system," when asked about paying little in taxes. | NEE (50 %) ✗ |
| **Method: rendered → Windows OCR** (CER 3.27 %) | Why should you pay more taxes than Donald Trump pays? And that's a fact. 5750. Remember what he said when that was raised a while ago, how he only pays He said, 'Because I'm smart. I know how to game the system.' | Donald Trump said, 'Because I'm smart. I know how to game the system.' when asked about his low tax payments. | NEE (55 %) ✗ |

</details>

<details><summary>Claim extraction (H4): check-worthy or not, on CheckThat! 2024 test sentences</summary>

Selection rule: the first two sentences by id that the CheckThat! annotators marked check-worthy and the first two they marked not check-worthy.

| Sentence (id) | Gold: check-worthy? | Baseline: number/quantity heuristic | **Method: extractor** | Claim the extractor wrote |
|---|---|---|---|---|
| "They said they were just going to get inspectors in." (35988) | yes | no ✗ | no ✗ | – |
| "And from that point on, I've voted to -- I moved to bring those troops home." (35991) | yes | no ✗ | yes ✓ | The speaker moved to bring troops home at some point after the Iraq-related events described earlier. |
| "I sit on the Senate Armed Services Committee." (36029) | no | no ✓ | yes ✗ | The speaker sits on the Senate Armed Services Committee. |
| "We need to depend on all of our tools -- diplomatic, economic, working with our allies -- and not let the defense industry call the shots." (36043) | no | no ✓ | no ✓ | – |

</details>
<!-- /GEN:readme_examples -->

### Statistical details

<details><summary>All tables: conditions, hypothesis tests, per-label F1, calibration, leakage audit and sensitivity, OCR cells, check-worthiness, run-to-run variance, corrections, spend</summary>

**Conditions** (accuracy and macro-F1 with 95 % bootstrap CIs, cost and latency per claim):

<!-- GEN:confirmatory_arms -->
| Condition | n | Accuracy [95 % CI] | Macro-F1 [95 % CI] | 3-class acc. | Brier | ECE | $/claim | p50 latency |
|---|---|---|---|---|---|---|---|---|
| Closed-book (no web) | 120 | 48.3 % [39.2, 57.5] | 41.6 % [31.6, 50.8] | 50.0 % | 0.173 | 0.190 | $0.0007 | 8 s |
| Web, fact-check sites blocked | 120 | 70.0 % [61.7, 78.3] | 53.0 % [42.6, 63.2] | 71.7 % | 0.181 | 0.081 | $0.0200 | 20 s |
| Web, default (product) | 120 | 71.7 % [63.3, 79.2] | 50.9 % [42.1, 60.5] | 74.2 % | 0.157 | 0.104 | $0.0187 | 20 s |
<!-- /GEN:confirmatory_arms -->

**Hypothesis tests H1 and H2** (paired; one-sided exact McNemar; Holm-adjusted over H1, H2, H4):

<!-- GEN:h12_tests -->
| Hypothesis | Comparison | n | Accuracy diff (pts) [95 % CI] | Macro-F1 diff (pts) [95 % CI] | A-only / B-only | p (one-sided) | p (Holm) | Decision |
|---|---|---|---|---|---|---|---|---|
| H1 | web, fact-checks blocked − closed-book | 120 | +21.7 [+11.7, +30.8] | +11.4 [-0.4, +23.1] | 33 / 7 | < 0.001 | < 0.001 | **supported** |
| H2 | web default − web, fact-checks blocked | 120 | +1.7 [-5.8, +9.2] | -2.1 [-13.8, +10.6] | 11 / 9 | 0.412 | 0.412 | not supported (inconclusive at this sample size) |
<!-- /GEN:h12_tests -->

**Per-label F1:**

<!-- GEN:confirmatory_per_class -->
| Condition | F1 Supp. (n=29) | F1 Ref. (n=73) | F1 NEE (n=9) | F1 Confl. (n=9) |
|---|---|---|---|---|
| Closed-book (no web) | 0.54 | 0.64 | 0.12 | 0.36 |
| Web, fact-check sites blocked | 0.79 | 0.80 | 0.24 | 0.30 |
| Web, default (product) | 0.86 | 0.81 | 0.15 | 0.21 |
<!-- /GEN:confirmatory_per_class -->

**Calibration of the stated confidence:**

<!-- GEN:calibration -->
| Condition | Mean stated confidence | Accuracy | Brier | ECE (10 equal-mass bins) | Accuracy of the 50 % most confident |
|---|---|---|---|---|---|
| Closed-book (no web) | 62.2 % | 48.3 % | 0.173 | 0.190 | 80.0 % |
| Web, fact-check sites blocked | 75.6 % | 70.0 % | 0.181 | 0.081 | 86.7 % |
| Web, default (product) | 78.5 % | 71.7 % | 0.157 | 0.104 | 90.0 % |
<!-- /GEN:calibration -->

**Leakage audit** (share of claims whose tool *results* showed the benchmark, a fact-check title/URL, or a blocked domain):

<!-- GEN:audit -->
| Web arm | n | benchmark name seen | fact-check title/URL seen | blocked domain seen |
|---|---|---|---|---|
| Web, fact-check sites blocked | 120 | 0.0 % | 46.7 % | 0.8 % |
| Web, default (product) | 120 | 0.0 % | 64.2 % | (not blocked) |
<!-- /GEN:audit -->

<!-- GEN:sensitivity -->
Claims flagged by the leakage audit in either web arm: **82**. Re-running the paired tests without them:

| Hypothesis | n | Accuracy diff (pts) [95 % CI] | p (one-sided, uncorrected) |
|---|---|---|---|
| H1 | 38 | +10.5 [-5.3, +26.3] | 0.172 |
| H2 | 38 | +5.3 [-10.5, +21.1] | 0.363 |

*Exploratory (not preregistered):* H1 excluding only the 57 claims flagged in the blocked arm: n = 63, +19.0 pts [+6.3, +31.7], one-sided p = 0.004. The excluded claims are not a random subset (claims with published fact-checks are the better-known ones), so neither restricted estimate is an unbiased estimate for new claims.
<!-- /GEN:sensitivity -->

**H3, the OCR channel:**

<!-- GEN:h3_table -->
| Arm | n | Accuracy | Extraction failed | Mean CER | Mean WER |
|---|---|---|---|---|---|
| Clean text | 500 | 49.0 % | 0.4 % | 0.00 % | 0.00 % |
| Rendered → OCR | 500 | 49.8 % | 0.4 % | 1.09 % | 4.01 % |

Difference OCR − clean: **+0.8 pts** (95 % CI [-2.4, +4.0]); one-sided 95 % lower bound **-2.0 pts** vs the preregistered margin −3.0 → **non-inferior** (H3 supported). Discordant pairs: OCR-only right 37, clean-only right 33.

| OCR cell | n | Accuracy | Mean CER |
|---|---|---|---|
| chat-13px | 84 | 38.1 % | 1.33 % |
| chat-15px | 84 | 46.4 % | 0.41 % |
| chat-18px | 83 | 55.4 % | 0.44 % |
| article-13px | 83 | 53.0 % | 2.14 % |
| article-15px | 83 | 51.8 % | 1.45 % |
| article-18px | 83 | 54.2 % | 0.76 % |
<!-- /GEN:h3_table -->

**H4, check-worthiness:**

<!-- GEN:h4_table -->
| System | F1 (check-worthy) | Precision | Recall |
|---|---|---|---|
| Product extractor (Haiku, zero-shot) | 0.759 [0.689, 0.820] | 0.670 | 0.875 |
| Number/quantity-word heuristic | 0.424 | – | – |
| All positive | 0.410 | 0.258 | 1.000 |
| Stratified random (1,000 draws) | 0.256 [0.175, 0.340] | – | – |

Permutation test vs the best baseline (heuristic, F1 0.424): p < 0.001, Holm-adjusted p < 0.001 → **supported**. For reference, published fine-tuned systems reached F1 ≈ 0.75–0.80 on this test set (e.g. RoBERTa 0.753, [IAI 2024](https://arxiv.org/abs/2408.01118)).
<!-- /GEN:h4_table -->

**E2, run-to-run variance (exploratory):**

<!-- GEN:e2_table -->
Closed-book verifier run 3 times on the first 100 sampled claims: Fleiss' κ = **0.685**, identical label in all 3 runs for 68.0 % of claims, accuracy per run 51.0 %, 52.0 %, 50.0 % (SD 1.0 pts).
<!-- /GEN:e2_table -->

**E3, corrections judged against the professional fact-check (exploratory):**

<!-- GEN:e3_table -->
| Judge verdict | Count | Share |
|---|---|---|
| agrees | 45 | 51.7 % |
| partially | 33 | 37.9 % |
| gold_supports_claim | 6 | 6.9 % |
| disagrees | 3 | 3.4 % |

87 corrections judged (web default arm, predicted Refuted or Conflicting). Correction sources whose quote could be checked on the live page: 89, of which verified 60.7 %.
<!-- /GEN:e3_table -->

**Spend** (API-equivalent, from the committed [`budget_ledger.jsonl`](budget_ledger.jsonl)):

<!-- GEN:budget -->
| Phase | API-equivalent USD |
|---|---|
| app & demos | $2.18 |
| development & tests | $0.24 |
| evaluation | $6.15 |
| pilot | $1.11 |
| **total** | **$9.67** of $20.00 (the evaluation ran under the earlier $10.00 cap) |

3101 model calls; billed via subscription for $9.67.
<!-- /GEN:budget -->

</details>

In plainer words: see [`reports/summary.md`](reports/summary.md). Full reports: [retrieval vs memory](reports/exp-02-h1-h2-retrieval.md) ·
[OCR channel](reports/exp-03-h3-ocr.md) · [check-worthiness](reports/exp-04-h4-checkworthiness.md) ·
[variance](reports/exp-05-e2-variance.md) · [corrections](reports/exp-06-e3-corrections.md) · [paper](reports/paper/paper.pdf) ·
[interactive explorer](https://burnycoder.github.io/auto-fact-checker-of-websites-apps/) ·
per-claim results on Hugging Face: [dataset](https://huggingface.co/datasets/BurnyCoder/fact-check-what-you-see-results)
in the [collection](https://huggingface.co/collections/BurnyCoder/fact-checking-what-you-see-6af6bc948adcba118612a856).

## Methodology

* **Model.** Claude Haiku 5.5 (`claude-haiku-5-5`) through the Claude Agent SDK, used as-is for extraction, verification,
  the repair pass and the E3 judge. Nothing was trained or fine-tuned, so there are no loss or reward curves. The SDK
  exposes no temperature or seed ([configuration docs](https://code.claude.com/docs/en/agent-sdk/configuration.md)), so run-to-run variance is measured instead (E2).
* **Data.** [AVeriTeC](https://github.com/MichSchli/AVeriTeC) dev (real claims with four labels, licence CC-BY-NC-4.0) serves as the held-out test set. The web
  conditions use a label-stratified sample (seed and ids in [`results/samples/dev_web_sample.json`](results/samples/dev_web_sample.json)); the OCR test uses
  every dev claim. Check-worthiness uses the [CLEF CheckThat! 2024 Task 1](https://gitlab.com/checkthat_lab/clef2024-checkthat-lab) English test set (no licence is stated: the
  repository README defers to the task folders, which have none; checked 2026-12-08). AVeriTeC train and
  CheckThat! dev were used only for development and the pilot. `eval/datasets.py` downloads the official files once into
  `data/raw/` (gitignored).
* **Conditions.**
  * `closed_book` (**control**): no web tools, sandbox only, so it measures what the model knows.
  * `web_blocked` (**ablation**): web tools, with dataset mirrors and every fact-check publisher blocked as whole domains,
    plus URL paths containing "fact-check". The publishers are those that appear in AVeriTeC plus curated extras. The
    block is enforced on search, fetch and downloads (`eval/conditions.py`).
  * `web_default` (**method**): the product as users get it; only dataset mirrors are blocked.
  * `h3_clean` (**control**) / `h3_ocr` (**method**): the claim as exact text, or rendered in a generic chat or article page
    at three font sizes and read back by Windows OCR. Both then run the same extract → closed-book verify pipeline, so web
    variance does not blur the capture effect.
* **Baselines.** Majority label and uniform random (AVeriTeC); number/quantity-word heuristic, all-positive and stratified
  random (CheckThat!).
* **Metrics and tests.** The primary metric is label accuracy.
  * H1/H2: one-sided exact [McNemar](https://doi.org/10.1007/BF02295996) test on paired claims.
  * H3: one-sided 95 % lower bound from a paired [bootstrap](https://doi.org/10.1214/aos/1176344552) (10,000 resamples), against a non-inferiority margin of
    −3 points.
  * H4: approximate randomisation of F1 against the best simple baseline.
  * Holm correction over H1, H2 and H4, following [Dror et al. 2018](https://aclanthology.org/P18-1128/).
  * Secondary metrics: macro-F1, per-label F1, [Brier](https://doi.org/10.1175/1520-0493(1950)078%3C0001:VOFEIT%3E2.0.CO;2) score, ECE over 10 equal-mass bins ([Guo et al. 2017](https://arxiv.org/abs/1706.04599)),
    selective accuracy, and [Fleiss' κ](https://doi.org/10.1037/h0031619).
* **Leakage control.** Blocklists for the benchmark and fact-check sites, plus an audit of every web-condition claim's
  tool *results*. H1/H2 are re-run without the flagged claims (sensitivity analysis).
* **Preregistration and budget.** Hypotheses, n and decision rules were frozen in
  [`reports/preregistration.md`](reports/preregistration.md) at tag `prereg-v1`, after a pilot on
  AVeriTeC train sized the study (`eval/power.py`). Later changes are labelled exploratory. Every model call is recorded in
  the committed ledger, and the cap is enforced in code.

### Run matrix

Every evaluation run, what differs between runs, and n (read from `results/`). Each run was done once except E2, which
repeats one condition on purpose.

<!-- GEN:run_matrix -->
| # | Run | Data (split) | n | Conditions compared | Model and tools | Type | Report |
|---|---|---|---|---|---|---|---|
| 0 | Development and debugging | AVeriTeC train, CheckThat! dev, synthetic text, live pages (never the test data) | – | – | Haiku 5.5 | development | [exp-00](reports/exp-00-development.md) |
| 1 | Pilot (sizes the study) | AVeriTeC train | 25 claims × 3 | `closed_book` (sandbox only) · `web_blocked` (web tools, 57 fact-check publishers + fact-check URL paths blocked) · `web_default` (product: only dataset mirrors blocked) | Haiku 5.5 agent; WebSearch ≤ 2, WebFetch ≤ 3, fetch_file, offline bash sandbox | exploratory | [exp-01](reports/exp-01-pilot.md) |
| 2 | H1/H2: retrieval vs memory; value of fact-check sites | AVeriTeC dev, label-stratified sample | 120 claims × 3 | same 3 arms | same | confirmatory | [exp-02](reports/exp-02-h1-h2-retrieval.md) |
| 3 | H3: OCR capture channel | AVeriTeC dev (all) | 500 claims × 2 | `h3_clean` (exact text) vs `h3_ocr` (rendered in 2 layouts × 3 font sizes → Windows OCR); both extract, then verify closed-book | Haiku 5.5; Windows.Media.Ocr | confirmatory | [exp-03](reports/exp-03-h3-ocr.md) |
| 4 | H4: check-worthiness | CLEF CheckThat! 2024 Task 1 English test | 341 sentences | product extractor vs number/quantity heuristic, all-positive, stratified random | Haiku 5.5, no tools (zero-shot) | confirmatory | [exp-04](reports/exp-04-h4-checkworthiness.md) |
| 5 | E2: run-to-run variance | AVeriTeC dev sample | 100 claims × 3 runs | `closed_book` repeated | Haiku 5.5; sandbox | exploratory | [exp-05](reports/exp-05-e2-variance.md) |
| 6 | E3: correction faithfulness | the product's Refuted/Conflicting verdicts from row 2 | 87 corrections | correction vs the fact-checkers' justification | Haiku 5.5 judge, no tools | exploratory | [exp-06](reports/exp-06-e3-corrections.md) |
<!-- /GEN:run_matrix -->

---

## Features

* **Two capture paths**
  * Chrome/Chromium **MV3 extension**: exact page text, inline underlines via the CSS Custom Highlight API
    (no DOM edits), hover card with full verdict. Checks start only when you ask: toolbar button *Check this page
    now* or `Alt+Shift+F` (the visible page); *Check part of page…* or `Alt+Shift+S` (the paragraphs your selection
    touches, or, with nothing selected, a box you drag over the page; a checked selection is cleared, so the next
    press opens the box, and pressing it again closes the box); right-click "Fact-check selected text".
    Automatic checking while reading is an option.
  * **Desktop OCR** (Windows.Media.Ocr): `Ctrl+Alt+F` or the tray's *Check screen now* checks everything on all
    monitors, except windows it must not read (the app's own panel, blocked apps, private windows, and Chrome while
    the extension handles it), which are blacked out before OCR. `Ctrl+Alt+R` or *Check part of screen…* lets you
    drag a box, like Snipping Tool, and checks only that part ([picker](docs/images/region-picker.png)); Chrome
    inside the box is read too, since you picked it. The optional continuous mode checks the foreground window when
    it settles. Lines are grouped into messages/paragraphs before extraction.
* **Display**: per-monitor click-through **overlay** (colour = label, border width = confidence, tag "Refuted 93 %")
  and/or a **side panel** with label, confidence + reasoning, explanation, correction, sources (✓ quote found /
  ✗ not found / not checked), sandbox computations, and a "Check this claim" button for claims beyond the first
  3 that each check verifies automatically (`MAX_AUTO_CHECKS_PER_BATCH`). Screen boxes stay for 60 s after the last
  verdict arrives. The panel and the Chrome card, popup and Options page follow Windows / Chrome light and dark mode
  ([dark](docs/images/panel-dark-mode.png), [light](docs/images/panel-light-mode.png)).
* **Agent tools**: built-in WebSearch + WebFetch; `fetch_file` (raw CSV/JSON/XLSX/PDF/HTML into a per-claim `/work`
  folder, public internet only, SSRF-safe); `bash` in an offline bubblewrap sandbox with every interpreter/compiler
  in WSL.
* **Cost control**: hard project budget (default $20 API-equivalent; the evaluation ran under $10) in a committed [`budget_ledger.jsonl`](budget_ledger.jsonl),
  daily app cap, verdict cache, auto-check of only the first 3 new claims per batch, ≤ 2 web searches per claim.
* **Auth**: your Claude subscription login first; API key from `.env` only as automatic fallback.
* **Logging**: every prompt, tool call, tool output and result is written uncut to `logs/llm-*.jsonl` and the terminal.
* **Evaluation tooling**: resumable, budget-capped benchmark runner, live progress dashboard, one command that regenerates
  every table, figure and README number from `results/`, and a static results explorer on GitHub Pages.

## How it works

```mermaid
flowchart LR
  subgraph Capture
    EXT[Chrome extension<br/>content script] -->|Port| SW[service worker]
    OCR[Desktop: mss screenshot<br/>→ Windows OCR → line grouping]
  end
  SW -->|WebSocket + token<br/>127.0.0.1| API[FastAPI server]
  OCR --> SVC
  API --> SVC[FactCheckService<br/>dedup · cache · queue]
  SVC --> EXR[Extract claims<br/>Haiku, no tools]
  SVC --> VER[Verify claim<br/>Haiku agent]
  VER --> T1[WebSearch / WebFetch]
  VER --> T2[fetch_file → /work]
  VER --> T3[bash in bubblewrap<br/>WSL2, offline]
  VER --> CHK[rule check · repair pass<br/>URL-in-trace · quote re-fetch]
  CHK --> LED[(budget ledger)]
  CHK -->|events| UI[Qt overlay + panel + tray]
  CHK -->|events| SW
```

<details><summary>The same architecture as a paper-style figure</summary>

![Architecture diagram: capture (extension, desktop OCR) → localhost server → FactCheckService → extract and verify with tools → rule and quote checks → overlay, panel, hover card](reports/figures/architecture.png)

</details>

What happens when you run it:

1. `uv run factcheck` starts the Qt app (tray icon) and a background asyncio thread with the localhost server,
   the fact-check service and the capture loop.
2. When you press the toolbar button / `Alt+Shift+F` (Chrome) or `Ctrl+Alt+F` (desktop), text arrives from the
   extension (visible paragraphs of the page) or from OCR (all monitors). `Alt+Shift+S` / `Ctrl+Alt+R` send only the
   part you selected or dragged a box over. Optional automatic modes send it while you
   read (extension option; `FACTCHECK_MODE=continuous|both`: the foreground window, after two identical frames).
3. New blocks go to the **extractor** (one Haiku call, no tools), which goes sentence by sentence (the output schema
   requires an answer for every sentence) and returns every atomic claim with its exact span, most important first.
4. Cached claims are answered immediately; the first 3 new ones are queued for **verification**, the rest wait
   for a click on *Check this claim*. Each verification runs in its own CLI subprocess with an isolated config, a fresh `/work` folder,
   hooks that cap searches, and a JSON schema for the verdict.
5. The verdict is validated (e.g. a "Refuted" verdict must include a correction with its own source); one cheap
   tool-less repair pass fixes rule violations; sources are checked against the tool trace and re-fetched to
   verify quotes.
6. Events flow back to the page (underline colour + hover card) or to the overlay and panel.

What happens when you run the evaluation:

```mermaid
flowchart LR
  DS[eval/datasets.py<br/>AVeriTeC + CheckThat! → data/raw] --> RUN[eval/run.py<br/>claim × condition tasks<br/>resumable, budget-capped]
  RUN --> RES[(results/EXP/CONDITION.jsonl<br/>one line per claim)]
  RUN --> PRG[progress.json] --> DASH[eval/dashboard.py<br/>live dashboard]
  RES --> JDG[eval/judge.py<br/>E3 corrections]
  RES --> REP[eval/report.py<br/>+ readme_assets.py]
  JDG --> REP
  REP --> SUM[(results/summary.json)]
  REP --> GEN[reports/generated/*.md<br/>reports/figures/*.png]
  REP --> FILL[numbers in README,<br/>reports and paper]
  REP --> SITE[site/data → GitHub Pages explorer]
  FILL --> PDF[scripts/build_paper.py → paper.pdf]
  RES --> HF[scripts/upload_hf.py → Hugging Face dataset]
```

1. `eval/datasets.py` downloads the benchmark files once and parses them; `eval/conditions.py` builds each condition's
   URL policy.
2. `uv run python -m eval.run <experiment>` builds (claim, condition) tasks and shuffles them so conditions interleave. It
   runs them 4 at a time through the same `extract_claims` / `verify_claim` code the app uses, appends one JSON line per
   finished task to `results/<experiment>/<condition>.jsonl`, and skips tasks already there, so a crash or reboot just
   resumes. It rewrites `progress.json` after every item and stops cleanly when the budget ledger refuses a call.
3. `uv run python -m eval.dashboard` shows that progress live (accuracy so far, spend) at http://127.0.0.1:8770/dashboard.html.
4. `uv run python -m eval.report` recomputes every analysis from `results/`. It writes `results/summary.json`, the
   tables in `reports/generated/` and the figures in `reports/figures/` (including the X/Twitter image and the poster),
   fills the `<!-- GEN:... -->` blocks in this README, the reports and the paper, and exports the explorer's data.
5. `scripts/build_paper.py` renders the paper PDF; `scripts/upload_hf.py` publishes the per-claim results.

Details: [docs/architecture.md](docs/architecture.md) · security model: [docs/security.md](docs/security.md).

## Install

Requirements: Windows 11, [uv](https://docs.astral.sh/uv/), WSL2 with Ubuntu (for the sandbox; `bubblewrap` is
usually preinstalled: check with `wsl -e bwrap --version`), Google Chrome, and a Claude subscription logged in to
[Claude Code](https://code.claude.com/docs) (or an Anthropic API key).

```bash
git clone https://github.com/BurnyCoder/auto-fact-checker-of-websites-apps
cd auto-fact-checker-of-websites-apps
uv sync
wsl.exe -e bash scripts/setup_wsl_sandbox.sh
copy .env.example .env
```

* **Start it**: double-click **`Start Fact Check.cmd`** in the repo folder (or run `uv run factcheck`). It checks
  that uv is installed, installs the dependencies on the first start, and says so if the app is already running.
  For a desktop icon: right-click the file → *Send to* → *Desktop (create shortcut)*. Quit from the tray menu or by
  closing its window.
* **Auth**: nothing to do if Claude Code is logged in with your subscription (`AUTH_MODE=auto` uses it).
  Optionally put `ANTHROPIC_API_KEY` in `.env` as a fallback. The subscription mode is meant for personal,
  single-user use; the SDK docs ask distributed products to use API keys
  ([legal](https://code.claude.com/docs/en/legal-and-compliance.md)).
* **Chrome extension** (needs the app running for the token):
  1. `uv run factcheck`: a blue check-mark icon appears in the Windows tray (maybe behind the `^` arrow).
  2. Right-click it → *Copy extension token*.
  3. In Chrome open `chrome://extensions`, switch on *Developer mode* (top right), click *Load unpacked* (top left)
     and select this repo's `extension/` folder. The card "Fact Check What You See" must show the ID
     `dkfijekfdkhfpkbidoifbdibdihhcgcp` (the local server only accepts that ID).
  4. On the card click *Details* → *Extension options*, paste the token (Ctrl+V) into *Extension token*, click *Save*;
     the status line should read "Connected to the local app ✓".
  5. Open an article and press `Alt+Shift+F` (or click the extension's toolbar button → *Check this page now*).
     Every claim found gets a dotted underline; the 3 most important (`MAX_AUTO_CHECKS_PER_BATCH`) turn green / red /
     amber / grey as verdicts arrive, the rest wait for *Check this claim* in the hover card. *Check all N* there (or
     *Check all claims on this page* in the toolbar popup, or *Check all claims (N)* at the top of the side panel)
     presses every one of those buttons; each check costs a few cents of API-equivalent usage (measured: the `$/claim`
     column under [Statistical details](#statistical-details)). Nothing is sent before you ask, unless
     you tick *Check pages automatically* in Options. If the app is not running, a message says so.
  6. After updating `extension/` (e.g. `git pull`), click the reload arrow on the extension's card in
     `chrome://extensions`; reload open tabs, or just press the shortcut there (the extension re-attaches itself).
* **Budget:** `TOTAL_BUDGET_USD` (default 20) is one cap for everything recorded in `budget_ledger.jsonl`, including
  the development and benchmark spend of this repo. `DAILY_APP_BUDGET_USD`
  (default 10) caps the app per day, and each check first reserves its worst case ($0.21). When the cap is used up,
  the hover card says "Couldn't check: daily app budget … reached": raise the value in `.env` and restart the app.
  The default `FACTCHECK_MODE=hotkey` checks only when you press `Ctrl+Alt+F`; `continuous|both` check new text in
  every window you look at (chat apps included) and use the cap fastest.

![Live verdict card in Chrome on the Wikipedia "Golden Gate Bridge" article (real Haiku verdict, 2026-11-13)](docs/images/live-chrome-card.jpg)

## Use

```bash
uv run factcheck                                  # desktop app (tray, overlay, panel; Ctrl+Alt+F screen, Ctrl+Alt+R part)
                                                  # or double-click "Start Fact Check.cmd"
uv run factcheck-cli claim "Water boils at 90 °C at sea level."
uv run factcheck-cli text "Paste a paragraph; every check-worthy claim in it is verified."
uv run factcheck-cli budget                       # API-equivalent spend so far
uv run python scripts/render_ui_images.py         # README UI images (panel dark/light, region picker), $0
uv run python scripts/demo_overlay.py             # overlay + panel demo images, real Haiku on a rendered chat
uv run python scripts/demo_extension.py https://en.wikipedia.org/wiki/Great_Wall_of_China   # Chrome demo image
uv run python scripts/demo_extension.py https://en.wikipedia.org/wiki/Great_Wall_of_China --gif docs/images/extension-demo.gif --speed 4   # + GIF (needs ffmpeg)
```

Settings live in `.env` (see [`.env.example`](.env.example)): `FACTCHECK_MODE=hotkey|continuous|both` (default hotkey),
`FACTCHECK_DISPLAY=overlay|panel|both`, `TOTAL_BUDGET_USD`, `DAILY_APP_BUDGET_USD`, `MAX_WEB_SEARCHES`,
`BLOCKED_APPS`, `HOTKEY` (whole screen), `REGION_HOTKEY` (drag a box), `FACTCHECK_FAKE_LLM=true` (deterministic fake
verdicts, $0, for UI work). Chrome shortcuts can be changed in `chrome://extensions/shortcuts`.
Tray menu: pause, check screen now, check part of screen, switch trigger/display modes, copy extension token, open
logs, budget.

### Reproduce the evaluation

`results/` is committed, so `eval.report` rebuilds every table, figure and README number for $0. The `eval.run` and
`eval.judge` commands make real model calls: check the budget first.

```bash
uv run factcheck-cli budget                         # remaining budget (the ledger cap is hard)
uv run python -m eval.run confirmatory --smoke 5    # smoke test: 5 AVeriTeC train claims → results/smoke/
uv run python -m eval.run pilot                     # 1: pilot on AVeriTeC train (sizes the study)
uv run python -m eval.power                         #    power simulation from the pilot (fixed n before confirmatory runs)
uv run python -m eval.run confirmatory              # 2: H1/H2, three conditions on the preregistered dev sample
uv run python -m eval.run h3                        # 3: H3, exact text vs rendered → Windows OCR (needs Windows)
uv run python -m eval.run h4                        # 4: H4, check-worthiness on CheckThat! 2024 test
uv run python -m eval.run e2                        # 5: E2, closed-book repeats
uv run python -m eval.judge                         # 6: E3, corrections vs the fact-checkers' justification
uv run python -m eval.dashboard                     # live progress at http://127.0.0.1:8770/dashboard.html
uv run python -m eval.report                        # $0: regenerate every number, table and figure from results/
uv run python scripts/build_paper.py                # reports/paper/paper.pdf (needs pandoc + xelatex)
uv run python scripts/upload_hf.py                  # Hugging Face dataset + collection (needs `hf auth login`)
uv run python scripts/extraction_coverage.py --help # extraction coverage measurement (dev tool)
```

## Privacy and safety (short version)

* Screen text is sent only to Anthropic (through the Agent SDK). Logs stay local and are gitignored.
* Not captured: blocked apps (password managers by default), our own windows, incognito/private windows, and Chrome
  windows while the extension handles them; the whole-screen check blacks them out before OCR wherever they are on
  top. Pause any time from the tray.
* Screen text is untrusted: the agent has no access to your files or shell. Its only code execution is an
  **offline** bubblewrap sandbox in WSL2 (no TCP/IP, AF_VSOCK blocked by seccomp, no Windows-exe interop) that sees
  nothing but `/usr`, a read-only tools folder and the claim's own `/work` folder; downloads go through our SSRF-safe `fetch_file`. Escape attempts are covered by tests
  (`tests/test_sandbox.py`, `tests/test_fetchfile_policy.py`).
* Your global Claude Code configuration (CLAUDE.md, hooks, skills, MCP servers, connectors) is not loaded into the
  agent.

## Tests

```bash
uv run pytest            # all $0: fake SDK/FakeRunner, real sandbox escape tests, real OCR, Playwright extension e2e
```

## Glossary: plain words and precise meaning

<details><summary>Every technical term used above, explained for a layperson and for an expert</summary>

| Term | In plain words | Precisely |
|---|---|---|
| Claim (atomic, self-contained) | One checkable statement, split as small as it goes and readable on its own | A single proposition with a truth value; *atomic*: not decomposable further; *self-contained*: pronouns and context resolved (decontextualised), as in [SAFE](https://arxiv.org/abs/2403.18802) |
| Check-worthy | Worth a fact-checker's time | The positive class of [CheckThat! 2024 Task 1](https://checkthat.gitlab.io/clef2024/task1): a sentence human annotators judged worth fact-checking |
| AVeriTeC labels | True, false, not enough evidence, misleading | *Supported*, *Refuted*, *Not Enough Evidence* (NEE), *Conflicting Evidence/Cherry-picking* (evidence both ways, or technically true but misleading) ([Schlichtkrull et al. 2023](https://arxiv.org/abs/2305.13117)) |
| Gold label | The answer the professional fact-checkers gave | The benchmark's reference label each prediction is scored against |
| Method / baseline / control / ablation | The thing tested / a simple bar to beat / the same setup minus the ingredient under test / the method with one part removed | Here: product (`web_default`) / majority label, random, heuristic / closed-book, exact text / fact-check sites blocked |
| Closed-book | Answering from memory | No retrieval tools: parametric knowledge only (the offline sandbox stays available for computation) |
| Retrieval | Looking things up | Tool use during verification: WebSearch, WebFetch, `fetch_file` |
| Leakage | Finding the answer key instead of checking | The agent seeing the benchmark data or the fact-check article a claim came from; controlled by blocklists and audited in tool results |
| Zero-shot | No examples or training for this task | A pretrained model used with an instruction prompt only |
| Accuracy | Share of answers that are right | Fraction of claims whose predicted label equals the gold label |
| Precision / recall / F1 | Of what it flagged, how much was right / of what it should flag, how much it found / one score balancing both | P = TP/(TP+FP), R = TP/(TP+FN), F1 = 2PR/(P+R) |
| Macro-F1 | F1 averaged so rare labels count as much as common ones | Unweighted mean of the per-label F1 scores |
| 95 % CI (bootstrap) | The range the true value plausibly lies in | Percentile interval over 10,000 resamples of the claims with replacement ([Efron 1979](https://doi.org/10.1214/aos/1176344552)) |
| McNemar test | Compares two systems on the same claims, using only the claims where exactly one is right | Exact binomial test on the discordant pairs ([McNemar 1947](https://doi.org/10.1007/BF02295996)) |
| Holm correction | Stricter p-values because several hypotheses were tested | Step-down Bonferroni procedure keeping the family-wise error rate ≤ 5 % ([Dror et al. 2018](https://aclanthology.org/P18-1128/)) |
| Permutation (approximate randomisation) test | Shuffles which system gave which answer to see how often chance alone produces the gap | Paired label-swapping test of the F1 difference |
| Non-inferiority | Not worse by more than an agreed margin | The one-sided lower 95 % bound of the difference lies above −margin (here 3 accuracy points) |
| Power / MDE | The smallest real difference the study could reliably detect | Minimum detectable effect at 80 % power for the chosen n (`eval/power.py`) |
| Calibration | Does "80 % sure" mean right 80 % of the time? | Agreement between stated confidence and empirical accuracy |
| Brier score | Squared error of the confidence; lower is better | Mean of (confidence − correct)² ([Brier 1950](https://doi.org/10.1175/1520-0493(1950)078%3C0001:VOFEIT%3E2.0.CO;2)) |
| ECE | Average gap between confidence and accuracy | Expected calibration error over 10 equal-mass confidence bins ([Guo et al. 2017](https://arxiv.org/abs/1706.04599)) |
| Selective accuracy | Accuracy if only the most confident answers are shown | Accuracy on the top-c fraction of predictions ranked by confidence |
| Fleiss' κ | How much repeated runs agree beyond chance (1 = identical, 0 = chance) | Chance-corrected agreement for several raters, here 3 runs ([Fleiss 1971](https://doi.org/10.1037/h0031619)) |
| CER / WER | Share of characters / words the OCR got wrong | Levenshtein edit distance divided by the reference length |
| OCR | Turning pixels into text | [Windows.Media.Ocr](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr), the engine built into Windows, via pywinrt |
| Agent / Agent SDK | An AI model that uses tools in a loop until it can answer | The [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview.md) runs Claude Code's tool loop as a library |
| bubblewrap sandbox | A locked box where the AI may run code | Unprivileged Linux namespaces ([bwrap](https://github.com/containers/bubblewrap)) in WSL2: no network, explicit mount allow-list, seccomp filter |
| SSRF | Tricking a program into fetching private or internal addresses | [Server-side request forgery](https://owasp.org/www-community/attacks/Server_Side_Request_Forgery); `fetch_file` vets the resolved IP at connect time |
| MV3 extension | Chrome's current extension format | [Manifest V3](https://developer.chrome.com/docs/extensions/develop/migrate/what-is-mv3): service-worker background, declared permissions |
| CSS Custom Highlight API | Underlining text without changing the page | Ranges registered in `CSS.highlights` and styled with `::highlight()` ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/CSS_Custom_Highlight_API)) |
| API-equivalent cost | What the calls would cost at pay-as-you-go prices | The SDK's reported `total_cost_usd`, recorded per call; billed to a subscription here |
| Preregistration | Writing down the plan before seeing any results | Hypotheses, metrics, n and decision rules frozen at git tag `prereg-v1` |

</details>

## Related work and sources this builds on

* **Claim decomposition and verification.**
  * [SAFE](https://arxiv.org/abs/2403.18802) ([code](https://github.com/google-deepmind/long-form-factuality)): atomic, self-contained claims, then search-based checking. We reuse the decomposition idea.
  * [Loki](https://arxiv.org/abs/2410.01794) ([code](https://github.com/Libr-AI/OpenFactVerification)): a decompose → check-worthiness → query → retrieve → verify pipeline. We merge
    query, retrieval and verification into one tool-using agent.
  * [Factcheck-Bench](https://arxiv.org/abs/2311.09000) ([code](https://github.com/yuxiaw/Factcheck-GPT)).
  * The survey by [Guo, Schlichtkrull and Vlachos 2022](https://aclanthology.org/2022.tacl-1.11/).
* **Benchmarks.**
  * [AVeriTeC](https://arxiv.org/abs/2305.13117) ([data](https://github.com/MichSchli/AVeriTeC); [2024 shared task](https://arxiv.org/abs/2410.23850)): our labels and the H1–H3 data.
  * [CLEF CheckThat! 2024 Task 1](https://checkthat.gitlab.io/clef2024/task1) ([data](https://gitlab.com/checkthat_lab/clef2024-checkthat-lab)): H4.
  * Published fine-tuned reference systems: [IAI 2024](https://arxiv.org/abs/2408.01118).
* **Existing tools.** [OpenErrata](https://github.com/ZeroPathAI/OpenErrata) (browser fact-checking) and [screenpipe](https://screenpi.pe/about) (screen text through accessibility APIs and
  OCR). See the [literature review](reports/literature-review.md) for the full comparison.
* **Confidence.**
  * Verbalised confidence: [Tian et al. 2023](https://arxiv.org/abs/2305.14975), [Xiong et al. 2024](https://arxiv.org/abs/2306.13063).
  * Calibration metrics: [Guo et al. 2017](https://arxiv.org/abs/1706.04599).
* **Statistics.** [Dror et al. 2018](https://aclanthology.org/P18-1128/) (significance testing in NLP), [McNemar 1947](https://doi.org/10.1007/BF02295996),
  [Efron 1979](https://doi.org/10.1214/aos/1176344552), [Brier 1950](https://doi.org/10.1175/1520-0493(1950)078%3C0001:VOFEIT%3E2.0.CO;2), [Fleiss 1971](https://doi.org/10.1037/h0031619).
* **Platform.**
  * [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview.md) ([Python package](https://github.com/anthropics/claude-agent-sdk-python)).
  * [Claude Code sandboxing](https://code.claude.com/docs/en/sandboxing): the same bubblewrap mechanism, adopted with an explicit mount allow-list.
  * [bubblewrap](https://github.com/containers/bubblewrap), [Windows.Media.Ocr](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr) via [pywinrt](https://pypi.org/project/winrt-Windows.Media.Ocr/), and the [CSS Custom Highlight API](https://developer.mozilla.org/en-US/docs/Web/API/CSS_Custom_Highlight_API).

## Project layout

<details><summary>Folders and main files</summary>

```
src/factcheck/
  app.py            # desktop entry point: config → logging → Qt → backend → UI
  cli.py            # factcheck-cli
  backend.py        # asyncio thread: uvicorn server + service + capture
  config.py log.py models.py
  pipeline/         # agent.py (SDK wrapper), extract.py, verify.py, prompts.py, sandbox.py, fetchfile.py,
                    # agent_tools.py, sources.py, cache.py, budget.py, service.py, policy.py, fake.py
  server/api.py     # localhost WebSocket for the extension
  capture/          # winapi.py, ocr.py, layout.py, watcher.py
  ui/               # overlay.py, panel.py, tray.py, hotkey.py, state.py
extension/          # Chrome MV3 extension (plain JS)
eval/               # run.py (resumable benchmark runner), conditions.py, datasets.py, render.py (H3 pages),
                    # metrics.py, power.py, judge.py (E3), report.py + readme_assets.py (every number,
                    # table and figure), dashboard.py/.html (live progress)
scripts/            # WSL sandbox setup, demo scripts (images, GIF), paper build, HF upload, extraction coverage
results/            # raw per-claim results (JSONL per experiment and condition), summary.json, power.json
reports/            # literature review, preregistration, experiment reports, summary, paper,
                    # generated/ (tables), figures/ (plots, X/Twitter image, poster), reviews/
site/               # GitHub Pages results explorer (static HTML + data/)
docs/               # architecture.md, security.md, images/
tests/
```

</details>

## Technologies

Python 3.13 · [claude-agent-sdk](https://github.com/anthropics/claude-agent-sdk-python) 0.2.179 (Haiku 5.5) · PySide6 6.12 · FastAPI/uvicorn ·
[pywinrt](https://pypi.org/project/winrt-Windows.Media.Ocr/) Windows.Media.Ocr · mss · bubblewrap (WSL2) · httpx/httpcore · trafilatura · rapidfuzz · pysbd ·
Chrome MV3 + CSS Custom Highlight API · Playwright · pytest · uv.
Evaluation and docs: numpy · scikit-learn · matplotlib · pandoc + xelatex (paper) · ffmpeg (demo GIF) · huggingface_hub · GitHub Pages.

## To-do

* [ ] Run the current per-sentence extractor on CheckThat! 2024 and in the H3 pipeline (the reported extractor numbers are
  for the earlier capped prompt).
* [ ] Measure the OCR channel on real screens (with consent) instead of headless renders of clean pages.
* [ ] Add UI Automation (accessibility-API) text capture as a desktop channel, with OCR as the fallback.
* [ ] Larger samples for the rare labels (Not Enough Evidence, Conflicting Evidence/Cherry-picking).
* [ ] Claims newer than the model's training data, to measure retrieval without memorisation.
* [ ] Recalibrate the stated confidence on held-out data (it is optimistic but informative).
* [ ] Score retrieved evidence as the official AVeriTeC metric does, not only labels.
* [ ] Judge the E3 corrections with a model from another family, and check more of them by hand.
* [ ] Record a demo GIF of the desktop overlay path.

## License

Code: MIT (see `LICENSE`). Benchmark data used in `eval/` keeps its own terms (AVeriTeC: CC-BY-NC-4.0; CheckThat! 2024:
no licence stated). The raw benchmark files are not committed (`data/raw/` is gitignored). The results explorer data
(`site/data/`) and the Hugging Face dataset include AVeriTeC claim texts and gold labels, released under CC-BY-NC-4.0
with attribution. CheckThat! results store only sentence ids, gold labels and model outputs; the README quotes four
sentences as examples.
