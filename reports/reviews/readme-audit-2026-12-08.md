# README audit, 2026-12-08 (README restructure to the project's research-README format)

Scope: `README.md` after the restructure on branch `docs/readme-format`. This audit was done independently of earlier
reviews. It checked three things: (1) nothing from the previous README was lost, (2) every claim the README makes is
backed by code, results or a source, and (3) no number is typed by hand.

## 1. No information lost

The check compared `git show main:README.md` with the new README using a script:
* every image path (5), URL or file link (36), inline-code token (44), bold phrase (36) and GEN block (2) of the old
  README is present in the new one
* of the old README's 172 prose lines, 167 appear verbatim. The other 5 are either re-wrapped or deliberately changed:
  * the hand-typed sample-size sentence ("120 claims … 13.5–17.5 points") is now the generated `readme_design` block,
    which reads `results/power.json`
  * "each check costs about $0.02" now points to the measured `$/claim` column, so no result number is typed by hand
  * the `reports/` line of the layout tree was extended

All 4 in-page anchors resolve to GitHub heading slugs. `#results-preregistered-evaluation` is kept on purpose, because
`scripts/upload_hf.py` links to it.

## 2. Claims checked against the code or the data

| README claim | Checked against |
|---|---|
| ≤ 2 web searches, ≤ 3 fetches per claim; first 3 claims per batch auto-checked; $20 total and $10 daily caps; model `claude-haiku-5-5` | `src/factcheck/config.py` |
| Each check reserves its worst case of $0.21 | `VerifyConfig(web=True).worst_case_usd()` = 0.21 |
| Screen boxes stay 60 s | `SCREEN_LAYOUT_TTL_S = 60.0` in `src/factcheck/ui/state.py` |
| Extension ID `dkfijekfdkhfpkbidoifbdibdihhcgcp` | derived from the `key` in `extension/manifest.json` |
| claude-agent-sdk 0.2.179, PySide6 6.12 | `uv.lock` |
| The SDK exposes no temperature or seed | `ClaudeAgentOptions` in the installed `claude_agent_sdk/types.py` has no such field |
| 57 fact-check publishers blocked, plus URL paths containing "fact-check" | `len(fact_check_domains() \| EXTRA_FACT_CHECKERS)`; `eval/conditions.py` |
| Sandbox: no network, AF_VSOCK blocked by seccomp | `--unshare-all` and the seccomp filter in `src/factcheck/pipeline/sandbox.py`; `tests/test_sandbox.py` |
| `fetch_file` vets the resolved IP at connect time | `PublicOnlyBackend.connect_tcp` in `src/factcheck/pipeline/fetchfile.py` |
| Blocked apps default to password managers | `blocked_apps` default in `config.py` |
| Runner: shuffled tasks, 4 at a time, resumable, stops cleanly on `BudgetExceeded`, smoke runs use train / CheckThat! dev only | `eval/run.py` |
| Dashboard at http://127.0.0.1:8770/dashboard.html showing accuracy so far and spend | `eval/dashboard.py`, `write_progress` in `eval/run.py`, `eval/dashboard.html` |
| Percentile bootstrap (10,000 resamples); approximate randomisation by per-item swap; 10 equal-mass ECE bins | `eval/metrics.py` |
| API-equivalent cost = the SDK's `total_cost_usd` | `src/factcheck/pipeline/agent.py` (`_record`) |
| AVeriTeC licence CC-BY-NC-4.0 | `eval/datasets.py` docstring, citing the [shared-task paper](https://arxiv.org/abs/2410.23850) |
| scikit-learn, matplotlib, huggingface_hub, numpy listed as technologies | `pyproject.toml` |
| Caption: the closed-book control predicts NEE far more often than the web arms | NEE predictions: 43 / 120 closed-book vs 8 / 120 blocked and 4 / 120 product (`results/confirmatory/*.jsonl`) |
| Caption: the rare labels are on the right of the outcome map | label order in `factcheck.models.LABELS` ends with NEE, Conflicting |

## 3. Every number generated

All numeric result statements in the README are inside `<!-- GEN:key -->` blocks filled by `uv run python -m eval.report`
from `results/`. The new blocks are `readme_design`, `readme_better_worse`, `readme_examples` and `run_matrix`, all in
`eval/readme_assets.py`. `tests/test_readme_assets.py` checks that every GEN marker in the README has a closing marker
and a generated file. The better/worse wording comes from the sign of the 95 % CI (`direction()`, unit-tested). Concrete
examples are picked by a fixed rule (lowest id per gold label) that is printed next to them, so they are not
cherry-picked.

Constants that describe the software's configuration (caps, 60 s, $0.21) are typed in the README. They are code facts,
not results, and are checked in section 2.

## 4. External sources checked (all returned HTTP 200 on 2026-12-08)

* X image size 1600 × 900 (16:9). X itself documents only an aspect-ratio range; the size comes from third-party guides:
  [Buffer](https://buffer.com/free-tools/image-resizer/x) and [Influencer Marketing Hub](https://influencermarketinghub.com/twitter-image-size/).
* NeurIPS 2026 main-conference poster, 140 cm × 90 cm landscape: [NeurIPS poster instructions](https://neurips.cc/Conferences/2026/PosterInstructions).
* GIF recording: [Playwright videos](https://playwright.dev/python/docs/videos); ffmpeg [palettegen](https://ffmpeg.org/ffmpeg-filters.html#palettegen-1)
  and [paletteuse](https://ffmpeg.org/ffmpeg-filters.html#paletteuse).
* DOIs resolved through Crossref: McNemar 1947, Fleiss 1971, Brier 1950, Efron 1979. Holm 1979 has no Crossref DOI, so
  Holm is cited through [Dror et al. 2018](https://aclanthology.org/P18-1128/).
* MDN CSS Custom Highlight API, Microsoft Windows.Media.Ocr, bubblewrap, OWASP SSRF, Chrome MV3, uv, the GitHub Pages
  explorer, and the Hugging Face dataset and collection.

## 5. Findings and open points

* Fixed during the restructure:
  * two hand-typed result numbers (see section 1)
  * overlapping tick labels in the outcome map
  * a first GIF that missed the hover card: the hover point was taken from the text node and not the claim range
  * an overclaim in the X image and poster: the H2 headline said fact-check sites "add little", but the 95 % CI runs from
    −5.8 to +9.2 points and does not exclude a sizeable gain. The headline now takes its verdict word from the CI rule
    (`direction()`): "no detectable difference".
  * a wrong date range: the poster, the paper (Limitations, "Memorisation") and `reports/exp-02-h1-h2-retrieval.md` said
    the AVeriTeC claims date from "2020–2022". Parsing the files shows dev claims from 2020-08-26 to 2020-10-31, and
    train claims (pilot only) ending 2020-08-25. The poster now computes the range from the sample. The paper and report
    now say 2020 and cite Haiku 5.5's training data cutoff, June 2026, from the
    [models overview](https://platform.claude.com/docs/en/about-claude/models/overview). `reports/preregistration.md`
    has the same wrong range (line 107). It stays as it is, because that file is frozen at tag `prereg-v1`; the
    correction is recorded here.
  * a poster limitation that overclaimed ("memory helps every arm") now reads "the model may already have seen their
    fact-checks".
* The demo GIF uses real Haiku verdicts with the verdict cache turned off. The recording cost about $0.10, in the ledger
  under "app & demos".
* `tests/test_extension_e2e.py::test_failed_check_explains_why_in_the_card` failed once in a full run and passed when
  rerun, both alone and in the next full run (145 passed). This looks like timing flakiness in the Playwright test, not
  something this change caused.
* Not verified here: how GitHub renders the README (mermaid, `<details>`, GIF). That is checked on the pushed branch
  before merging.

## 6. Plan-completeness check (after merging PR #27)

Each item of the approved plan was compared with `main`. Four gaps were found and closed in a follow-up PR:
* the poster did not embed `h4_checkworthiness.png`, although the plan lists it in the results column. It now sits
  next to the accuracy plot, with calibration on its own row underneath.
* the stale-marker test only checked that `reports/generated/<key>.md` existed. It now also requires every README block
  to equal its generated file. Checked by altering one number in a copy of the README: the test flags `eval_table`.
* Methodology had no licence for CheckThat! 2024. None is stated: the repository README defers to the task folders,
  which have no licence file. That was checked on 2026-12-08 through the GitLab API listing of `task1/` and
  `task1/data/`, and inside the data zips. The README now says so. The licence section also says what is redistributed:
  AVeriTeC claim texts and gold labels in `site/data/` and the Hugging Face dataset (CC-BY-NC-4.0, with attribution);
  for CheckThat!, only ids, labels and model outputs, plus four example sentences.
* Methodology now links `reports/preregistration.md`. Generated files are written with LF line endings, as `fill()`
  already does for the README, so Windows runs no longer leave CRLF warnings.

All other plan items were already done:
* the four commit units, the GIF options and the GIF itself (under 5 MB, sped up 4×, `extension-demo.png` unchanged)
* all 19 README sections and the 29 glossary terms
* the regeneration, paper rebuild, audit note, no-loss check and GitHub rendering check
* the budget check after the GIF (+$0.10)
