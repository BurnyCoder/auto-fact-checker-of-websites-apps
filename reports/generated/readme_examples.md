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
