# System 1 Decision Benchmark · provisional v5

This provisional successor contains **1,456 questions across 43 categories**. It removes the exact 701 questions answered correctly by all 26 configurations in the original v4 main graph, while retaining every remaining question and recorded primary response. The 66 previous configurations retain their recorded answers. The December 17 native runs use the frozen v5 bank. The complete v4 bank and reports remain unchanged.

**Inclusion threshold: 45% (at least 656/1,456 correct).** The user set this cutoff after reviewing Super Decider’s 669/1,456 (45.95%), the lowest score among the preceding graph models. Inclusion uses the exact rule **correct ×100 ≥45 ×1,456**, requiring at least **656 correct**, including ties. The downloads include 68 complete configurations. The active graph includes 44 after applying the threshold and version choices. The archive has 18 superseded configurations.

[REAX 1.5 results](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#reax15) · [Raven-1 partial benchmark](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#raven-partial) · [December 17 hosted decision models](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#dec17-native) · [HY4 Flash and Qwen 4 Max](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#openrouter-references) · [T-Decision-1 results](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#t-decision-update) · [December 11 hosted results](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#dec11-update) · [Interactive provisional v5 report](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html) · [Category rankings](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#rankings) · [Cost evidence](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#cost) · [Archived full v4](https://etsabary.github.io/system-1-decision-benchmark/v4/report.html)

[MOBIUS results](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#mobius) · [Koa Decisions results](https://etsabary.github.io/system-1-decision-benchmark/v5/report.html#koa-decisions)

## Main comparison

**Model-name colors.** Teal for hosted decisions, purple for single-computer local, rose for two-computer Ethernet local, and gold for reasoning-off LLM references.

![Accuracy on the 1,456 retained questions](results/releases/system1_v5_mobius_2026-12-30/comparison_accuracy.png)

| Configuration | Correct / 1,456 | Accuracy | Median | p95 | Selected-record known cost | Cost / 1,000 | Usable | Cost evidence |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| GPT-6.1 Terra · no reasoning | 1188/1,456 | 81.59% | 🟥 1,160 ms | 🟥 1,729 ms | 🟥 $0.75733 + ? | 🟥 $0.52014 + ? | 1454/1,456 | 1454 reported; 0 estimates; 0 free-access; 2 no-price/usage |
| REAX 1.5 · EU text | 1111/1,456 | 76.30% | 🟧 795 ms | 🟥 1,097 ms | 🟨 $0.02291 FX est. | 🟨 $0.01574 FX est. | 1456/1,456 | EUR 0.021433644 API-reported across 1,456 records. USD values are ECB FX estimates. |
| MOBIUS-1 30B | 1102/1,456 | 75.69% | 🟥 1,302 ms | 🟥 3,683 ms | ⬜ Free access | ⬜ Free access | 1456/1,456 | Free research access. The API supplied no monetary charges. Commercial pricing is unknown. |
| Salesforce Koa Decisions (Preview) | 1072/1,456 | 73.63% | 🟧 538 ms | 🟧 830 ms | ⬜ Free access + ? | ⬜ Free access + ? | 1449/1,456 | Free preview access for 1,449 usable requests. Seven charges unknown. API monetary telemetry and a production tariff were unavailable. |
| Fastino GLiDE 27B read-once BF16 | 1070/1,456 | 73.49% | 🟩 210 ms | 🟨 358 ms | 🟨 $0.02993 | 🟨 $0.02056 | 1456/1,456 | 0 reported; 1456 estimates; 0 free-access; 0 no-price/usage; actual API charges unreported |
| GPT-6 Sol · no reasoning | 1059/1,456 | 72.73% | 🟧 986 ms | 🟥 1,520 ms | 🟥 $1.51532 | 🟥 $1.04074 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Gemini Decision 2 | 1055/1,456 | 72.46% | 🟩 195 ms | 🟨 301 ms | 🟥 $0.07751 | 🟥 $0.05323 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Liquid d1.3-ultra | 1030/1,456 | 70.74% | 🟩 227 ms | 🟥 1,210 ms | 🟨 $0.02881 + ? | 🟨 $0.01979 + ? | 1450/1,456 | 1450 reported; 0 estimates; 0 free-access; 6 no-price/usage |
| D3 Ultra | 1024/1,456 | 70.33% | 🟩 172 ms | 🟨 338 ms | ⬜ Free access + ? | ⬜ Free access + ? | 1456/1,456 | 0 reported; 0 estimates; 1236 free-access; 220 no-price/usage |
| MOBIUS-1 Flash 9B | 1012/1,456 | 69.51% | 🟥 1,193 ms | 🟥 1,424 ms | ⬜ Free access | ⬜ Free access | 1456/1,456 | Free research access. The API supplied no monetary charges. Commercial pricing is unknown. |
| Drex Max v2 | 996/1,456 | 68.41% | 🟨 277 ms | 🟨 395 ms | 🟨 $0.03145 | 🟨 $0.02160 | 1456/1,456 | 0 reported; 1456 estimates; 0 free-access; 0 no-price/usage; actual API charges unreported |
| Perplexity Decider v1.3 · native | 984/1,456 | 67.58% | 🟩 216 ms | 🟨 335 ms | 🟨 $0.01535 | 🟨 $0.01054 | 1456/1,456 | 0 reported; 1456 estimates; 0 free-access; 0 no-price/usage; actual API charges unreported |
| Jev 1.16 | 983/1,456 | 67.51% | 🟩 150 ms | 🟨 268 ms | 🟨 $0.02368 | 🟨 $0.01626 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Baseten Bison 1 | 980/1,456 | 67.31% | 🟨 280 ms | 🟧 955 ms | 🟥 $0.08062 | 🟥 $0.05537 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Mammoth-1 (latest named alias) | 970/1,456 | 66.62% | 🟩 188 ms | 🟧 727 ms | 🟧 $0.04833 + ? | 🟧 $0.03320 + ? | 1455/1,456 | 0 reported; 511 estimates; 724 free-access; 221 no-price/usage |
| Liquid d1.3 | 961/1,456 | 66.00% | 🟩 207 ms | 🟨 318 ms | 🟩 $0.01378 | 🟩 $0.00946 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| HeyGen Decision 1 Turbo · preview | 959/1,456 | 65.87% | 🟨 271 ms | 🟧 899 ms | 🟥 $0.13255 | 🟥 $0.09104 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Turion Jev 31B | 954/1,456 | 65.52% | 🟧 510 ms | 🟥 1,029 ms | 🟩 $0.00110 + ? | 🟩 $0.00076 + ? | 1455/1,456 | 140 reported; 0 estimates; 0 free-access; 1316 no-price/usage |
| Nimble v4.1 Max | 950/1,456 | 65.25% | 🟩 193 ms | 🟩 248 ms | 🟨 $0.03104 | 🟨 $0.02132 | 1456/1,456 | 0 reported; 1456 estimates; 0 free-access; 0 no-price/usage; actual API charges unreported |
| SubQ Snap 1.3 | 947/1,456 | 65.04% | 🟨 307 ms | 🟧 749 ms | ⬜ Unknown | ⬜ Unknown | 1456/1,456 | 1456 charges unknown |
| HeyGen Decision 1 · Nov 12 | 937/1,456 | 64.35% | 🟨 340 ms | 🟧 947 ms | 🟥 $0.16276 | 🟥 $0.11178 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Perplexity Guardian 1 Decider | 924/1,456 | 63.46% | 🟩 206 ms | 🟨 287 ms | 🟨 $0.01535 | 🟨 $0.01054 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Amos 1 Large | 888/1,456 | 60.99% | 🟨 363 ms | 🟧 972 ms | ⬜ Free access + ? | ⬜ Free access + ? | 1456/1,456 | 0 reported; 0 estimates; 1236 free-access; 220 no-price/usage |
| Sonnet 5.5 · no thinking | 882/1,456 | 60.58% | 🟥 1,412 ms | 🟥 2,271 ms | 🟥 $2.90409 | 🟥 $1.99456 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| kettei-fat | 868/1,456 | 59.62% | 🟩 188 ms | 🟨 447 ms | 🟧 $0.03953 | 🟧 $0.02715 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Opus 5 · no thinking | 868/1,456 | 59.62% | 🟥 1,566 ms | 🟥 2,211 ms | 🟥 $5.94921 + ? | 🟥 $4.08600 + ? | 1271/1,456 | 1273 reported; 0 estimates; 0 free-access; 183 no-price/usage |
| Respan Span-02 (20261015) | 858/1,456 | 58.93% | 🟨 484 ms | 🟥 2,176 ms | 🟩 $0.00820 | 🟩 $0.00563 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Nemotron 3.5 Decision 8B BF16 | 850/1,456 | 58.38% | 🟩 189 ms | 🟨 309 ms | 🟧 $0.03915 | 🟧 $0.02689 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Morph Reflex | 841/1,456 | 57.76% | 🟨 354 ms | 🟧 514 ms | 🟨 $0.03266 | 🟨 $0.02243 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Levanto Sage 2 | 829/1,456 | 56.94% | 🟩 232 ms | 🟨 355 ms | 🟨 $0.03570 | 🟨 $0.02452 | 1456/1,456 | 0 reported; 1456 estimates; 0 free-access; 0 no-price/usage |
| Microsoft-Decision-1.1 | 827/1,456 | 56.80% | 🟨 325 ms | 🟧 996 ms | 🟨 $0.02941 | 🟨 $0.02020 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Qwen 4 Max · no reasoning | 826/1,456 | 56.73% | 🟧 838 ms | 🟥 1,911 ms | 🟥 $1.07133 | 🟥 $0.73580 | 1445/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Baseten Groundhog 1 | 824/1,456 | 56.59% | 🟨 271 ms | 🟧 866 ms | 🟨 $0.02822 | 🟨 $0.01938 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| T-Decision-1 9B Q5_K_M | 807/1,456 | 55.43% | 🟧 638 ms | 🟥 9,276 ms | ⬜ Unmetered local | ⬜ Unmetered local | 1456/1,456 | Hardware and electricity unmeasured |
| Mercury Decide | 767/1,456 | 52.68% | 🟨 255 ms | 🟥 1,217 ms | 🟨 $0.01575 + ? | 🟨 $0.01082 + ? | 1455/1,456 | 1455 reported; 0 estimates; 0 free-access; 1 no-price/usage |
| Cloudflare Clef 2 | 745/1,456 | 51.17% | 🟩 225 ms | 🟨 438 ms | 🟥 $0.21210 | 🟥 $0.14567 | 1456/1,456 | 1456 reported; 0 estimates; 0 free-access; 0 no-price/usage |
| Celeris 1.1 Decision | 736/1,456 | 50.55% | 🟩 142 ms | 🟨 287 ms | 🟨 $0.03064 + ? | 🟨 $0.02105 + ? | 1456/1,456 | 0 reported; 1236 estimates; 0 free-access; 220 no-price/usage |
| Elephant-1 | 720/1,456 | 49.45% | 🟩 124 ms | 🟨 268 ms | 🟨 $0.01697 + ? | 🟨 $0.01165 + ? | 1456/1,456 | 0 reported; 512 estimates; 724 free-access; 220 no-price/usage |
| D3 Flash 9B Q4 | 704/1,456 | 48.35% | 🟧 577 ms | 🟥 6,616 ms | ⬜ Unmetered local | ⬜ Unmetered local | 1455/1,456 | Hardware and electricity unmeasured |
| SingVL S1 4B Q4 | 698/1,456 | 47.94% | 🟨 344 ms | 🟥 1,164 ms | ⬜ Unmetered local | ⬜ Unmetered local | 1456/1,456 | Hardware and electricity unmeasured |
| Sarvam Prism | 679/1,456 | 46.63% | 🟨 409 ms | 🟨 466 ms | 🟨 $0.03239 | 🟨 $0.02225 | 1456/1,456 | 0 reported; 1456 estimates; 0 free-access; 0 no-price/usage |
| StartLux Instant 4B Q8 | 678/1,456 | 46.57% | 🟨 336 ms | 🟧 901 ms | ⬜ Unmetered local | ⬜ Unmetered local | 1456/1,456 | Hardware and electricity unmeasured |
| Super Decider | 669/1,456 | 45.95% | 🟩 215 ms | 🟨 263 ms | 🟨 $0.02412 | 🟨 $0.01657 | 1456/1,456 | 0 reported; 1456 estimates; 0 free-access; 0 no-price/usage |
| Perplexity Decider Flash v1.3 · native | 667/1,456 | 45.81% | 🟩 125 ms | 🟩 147 ms | 🟩 $0.00767 | 🟩 $0.00527 | 1456/1,456 | 0 reported; 1456 estimates; 0 free-access; 0 no-price/usage; actual API charges unreported |

## MOBIUS-1 and MOBIUS-1 Flash

REAX 1.5 leads the specialized decision models with 1,111/1,456 (76.30%). MOBIUS-1 30B ranks second with 1,102 (75.69%), ahead of Salesforce Koa (1,072) and Fastino GLiDE 27B (1,070). GPT-6.1 Terra remains first overall at 81.59%. MOBIUS-1 answered 101 questions correctly that REAX missed, and REAX answered 110 correctly that MOBIUS-1 missed.

Quantitative reasoning accounts for much of the difference. REAX scored 147/200 and MOBIUS-1 scored 128/200. Across the other 42 categories, MOBIUS-1 scored 974/1,256 and REAX scored 964/1,256. MOBIUS-1 led in scheduling (49/54 vs. 45/54) and spatial tracking (31/35 vs. 28/35). The quantitative questions were selected around earlier models’ errors. The breakdown describes this particular bank.

MOBIUS-1 Flash 9B scored 1,012/1,456 (69.51%). It matched the 30B model on scheduling (49/54) and edged it on quantitative reasoning (130/200). Flash struggled with contextual content policy (13/27) and truth-teller consistency (44/69). Its median and p95 were 1,193 and 1,424 ms, compared with 1,302 and 3,683 ms for the 30B model. REAX recorded 795 and 1,097 ms.

Both models ran through System Duo’s native text API on December 29, 2026 (Toronto). Each returned 1,456 usable first attempts, with zero reported output tokens and no generated text observed. Timings include network overhead and exclude client pacing. Free research access. The API supplied no monetary charges. Commercial pricing is unknown.

[Audit](results/releases/system1_v5_mobius_2026-12-30/mobius_audit.json) · [Usage evidence](results/releases/system1_v5_mobius_2026-12-30/mobius_usage.csv.gz) · [Research access](https://app.vllm-sr.ai/terms)

## Salesforce Koa Decisions

Salesforce Koa Decisions (Preview) scored 1,072/1,456 (73.63%), placing third among specialized decision models and fourth overall in the December 30 comparison. Median response time was 537.56 ms and p95 was 829.90 ms. Koa edged Fastino GLiDE 27B by two correct answers (143 Koa-only and 141 Fastino-only), with a 2.56× higher median response time.

Koa led Fastino on quantitative reasoning (137/200 vs. 94/200) and sequential procedures (24/47 vs. 17/47). Fastino led on truth-teller consistency (64/69 vs. 56/69), robust decisions without a prior (19/39 vs. 11/39), and probabilistic risk (23/30 vs. 18/30). The quantitative sample was selected around errors by earlier models, which limits generalization.

The native preview was tested over two Toronto dates. December 23 yielded 997 usable responses from 1,004 attempts before a rate-limit pause. December 26 completed the remaining 452 inputs, all usable. The seven unusable first attempts (five HTTP 429s, one HTTP 504 and one client timeout) remain in the accuracy and timing denominators. No scored inputs were retried. The API declared SalesforceKoaDecisions in both sessions. The precise checkpoint and precision were undisclosed. Each usable response reported one output-accounting token, with no generated text observed.

Free preview access for 1,449 usable requests. Seven charges unknown. API monetary telemetry and a production tariff were unavailable.

[Audit](results/releases/system1_v5_mobius_2026-12-30/koa_audit.json) · [Usage evidence](results/releases/system1_v5_mobius_2026-12-30/koa_usage_evidence.csv.gz) · [Preview access](https://artificialanalysis.ai/articles/salesforce-koa-decisions-preview)

## REAX 1.5

REAX 1.5 led the specialized decision models with 1,111/1,456 correct (76.30%). GPT-6.1 Terra remains first overall. REAX 1.5 answered 34 more questions correctly than REAX 1.3 and 41 more than Fastino GLiDE 27B. Its median/p95 response times were 794.78/1,096.72 ms. The API reported EUR 0.021433644 across all 1,456 primaries, including 198 zero-charge primaries. REAX 1.3 reported EUR 1.0204992. Its hosted route was retired.

The largest gain over Fastino was in quantitative reasoning (147/200 vs. 94/200), followed by sequential procedures (27/47 vs. 17/47). Fastino led truth-teller consistency (64/69 vs. 57/69) and had a lower median response time (209.73 ms). The quantitative sample was selected around errors by earlier models, which limits generalization.

[Audit](results/releases/system1_v5_mobius_2026-12-30/reax15_audit.json) · [Native EUR charges](results/releases/system1_v5_mobius_2026-12-30/native_currency_cost_evidence.csv.gz)

## December 17 hosted decision models

8 native configurations completed all 1,456 frozen text inputs. Operational accuracy scores the typed choice from the first attempt, when valid. Probability normalization and argmax agreement are reported separately. Raw output accounting and observed generated text are distinct measures. Raven-1 returned 106 correct answers in 373 first attempts, with 332 usable responses. This is an unstratified prefix of the fixed 1,456-question order. The original text was wrapped as a string under state.input, with each question and option set preserved. The upstream LangChain shared pool returned HTTP 429 on 41 attempts. OpenRouter reported a USD 0 subtotal across 332 requests. Charges are unknown for 41 requests. Upstream LangChain throttling recurred after two cooldowns and again after OpenRouter’s daily allowance reset at midnight UTC. Latency was 434.99 ms median and 678.65 ms p95 across all 373 first attempts, including HTTP 429 responses. Testing ended after repeated upstream rate limits. The main ranking and cutoff apply to completed full-bank results. [Partial audit](results/releases/system1_v5_raven_partial_2026-12-17/raven_partial_summary.json) · [Answer-free evidence](results/releases/system1_v5_raven_partial_2026-12-17/raven_partial_evidence.csv.gz).

### Fastino GLiDE 27B read-once BF16

1,070/1,456 correct (73.49%), 1,456 usable. Median 209.73 ms and p95 357.56 ms. Rank 3 of 41 in the December 17 comparison. Captured tariffs estimate USD 0.02993292 across 1,456 rows.

Fastino GLiDE v2.3 BF16 scored 1,008/1,456 at 216.11 ms median and 529.96 ms p95. On the same inputs, 123 were correct only for Fastino GLiDE 27B read-once BF16 and 61 only for Fastino GLiDE v2.3 BF16. Both returned usable answers on 1,456 inputs. Among categories with at least 20 inputs, the largest relative gain was Applying a contextual content policy (27/27 versus 17/27). The largest relative deficit was Sequential procedures (17/47 versus 23/47).

Requested fastino/GLiDE via https://api.fastino.ai/v1/systemone, pinned to Fastino. The declared response identity was glide_ro27. Precision was bf16. Provider output accounting was zero on 1,456, nonzero on 0, and unavailable on 0 first attempts. Response bodies showed generated text on 0 attempts. The responses omitted a separate reasoning-token counter. Fastino’s catalogue declares a 27B looped, read-once BF16 B200 configuration. Its mapping to the marketed GLiDE v1.3 name remains unverified.

### Gemini Decision 2

1,055/1,456 correct (72.46%), 1,456 usable. Median 195.01 ms and p95 300.56 ms. Rank 5 of 41 in the December 17 comparison. API reported USD 0.0775091 across 1,456 rows.

Gemini Decision 1 · Nov 11 scored 798/1,456 at 372.08 ms median and 495.57 ms p95. On the same inputs, 344 were correct only for Gemini Decision 2 and 87 only for Gemini Decision 1 · Nov 11. Both returned usable answers on 1,456 inputs. Among categories with at least 20 inputs, the largest relative gain was Tracking current conversational intention (32/33 versus 18/33). The largest relative deficit was Exceptions and priorities (21/24 versus 23/24).

Requested google/gemini-decision-2 via https://openrouter.ai/api/v1/decisions, pinned to Google AI Studio (google-ai-studio). The declared response identity was google/gemini-decision-2-20261215. Precision was unknown. Provider output accounting was zero on 1,456, nonzero on 0, and unavailable on 0 first attempts. Response bodies showed generated text on 0 attempts. The responses omitted a separate reasoning-token counter.

### Drex Max v2

996/1,456 correct (68.41%), 1,456 usable. Median 277.48 ms and p95 394.91 ms. Rank 8 of 41 in the December 17 comparison. Captured tariffs estimate USD 0.03144932 across 1,456 rows. The aggregate Nace debit of USD 0.03155612 reconciled to the scored tariff estimate plus USD 0.00010680 estimated for the unscored readiness calls. The API omitted per-request dollar charges.

Drex Max v1.2 scored 1,000/1,456 at 335.45 ms median and 465.07 ms p95. On the same inputs, 45 were correct only for Drex Max v2 and 49 only for Drex Max v1.2. Both returned usable answers on 1,456 inputs. Drex Max v2 answered 4 fewer questions correctly. It reduced median and p95 latency by 57.97 ms and 70.15 ms. The two captured tariff estimates were equal on this bank. Among categories with at least 20 inputs, the largest relative gain was Spatial tracking (31/35 versus 27/35). The largest relative deficit was Concurrent-history consistency (23/38 versus 27/38).

Requested drex-max-v2 via https://console.nace.ai/v1/systemone, pinned to Nace. The declared response identity was drex-max-v2. Precision was unknown. Provider output accounting was zero on 0, nonzero on 1,456, and unavailable on 0 first attempts. Response bodies showed generated text on 0 attempts. The responses omitted a separate reasoning-token counter.

### Jev 1.16

983/1,456 correct (67.51%), 1,456 usable. Median 149.99 ms and p95 267.78 ms. Rank 10 of 41 in the December 17 comparison. API reported USD 0.023678466 across 1,456 rows.

Jev 1.14 scored 786/1,456 at 172.76 ms median and 472.05 ms p95. On the same inputs, 320 were correct only for Jev 1.16 and 123 only for Jev 1.14. Both returned usable answers on 1,456 inputs. Among categories with at least 20 inputs, the largest relative gain was Recognizing multiple requested actions (33/34 versus 17/34). The largest relative deficit was Forward conditionals (20/22 versus 22/22).

Requested typesafe/jev-1.16 via https://openrouter.ai/api/v1/decisions, pinned to TypeSafe (typesafe). The declared response identity was typesafe/jev-1.16-20261216. Precision was unknown. Provider output accounting was zero on 0, nonzero on 1,456, and unavailable on 0 first attempts. Response bodies showed generated text on 0 attempts. The responses omitted a separate reasoning-token counter.

### Liquid d1.3

961/1,456 correct (66.00%), 1,456 usable. Median 207.39 ms and p95 318.34 ms. Rank 13 of 41 in the December 17 comparison. API reported USD 0.01377560 across 1,456 rows.

Liquid d1.2 scored 805/1,456 at 224.86 ms median and 391.23 ms p95. On the same inputs, 283 were correct only for Liquid d1.3 and 127 only for Liquid d1.2. Both returned usable answers on 1,456 inputs. Among categories with at least 20 inputs, the largest relative gain was Recognizing multiple requested actions (32/34 versus 22/34). The largest relative deficit was Temporal intervals (14/25 versus 20/25).

Requested liquid/d1.3 via https://openrouter.ai/api/v1/decisions, pinned to Liquid (liquid). The declared response identity was liquid/d1.3-20261210. Precision was unknown. Provider output accounting was zero on 1,456, nonzero on 0, and unavailable on 0 first attempts. Response bodies showed generated text on 0 attempts. The responses omitted a separate reasoning-token counter.

### Perplexity Guardian 1 Decider

924/1,456 correct (63.46%), 1,456 usable. Median 206.50 ms and p95 286.68 ms. Rank 19 of 41 in the December 17 comparison. API reported USD 0.01534610 across 1,456 rows.

Perplexity Decider v1.3 · native scored 984/1,456 at 215.68 ms median and 334.64 ms p95. On the same inputs, 138 were correct only for Perplexity Guardian 1 Decider and 198 only for Perplexity Decider v1.3 · native. Both returned usable answers on 1,456 inputs. Among categories with at least 20 inputs, the largest relative gain was Value of information (26/40 versus 18/40). The largest relative deficit was Understanding requests and routing (20/31 versus 27/31).

Requested perplexity/guardian-1-decider via https://openrouter.ai/api/v1/decisions, pinned to Perplexity (perplexity). The declared response identity was perplexity/guardian-1-decider-20261216. Precision was unknown. Provider output accounting was zero on 0, nonzero on 1,456, and unavailable on 0 first attempts. Response bodies showed generated text on 0 attempts. The responses omitted a separate reasoning-token counter.

### Nemotron 3.5 Decision 8B BF16

850/1,456 correct (58.38%), 1,456 usable. Median 189.05 ms and p95 308.84 ms. Rank 25 of 41 in the December 17 comparison. API reported USD 0.039154878 across 1,456 rows.

Baseten Bison 1 scored 980/1,456 at 279.98 ms median and 954.95 ms p95. On the same inputs, 138 were correct only for Nemotron 3.5 Decision 8B BF16 and 268 only for Baseten Bison 1. Both returned usable answers on 1,456 inputs. Among categories with at least 20 inputs, the largest relative gain was Reference binding (24/35 versus 19/35). The largest relative deficit was Tracking current conversational intention (22/33 versus 33/33).

Requested nvidia/nemotron-3.5-decision-8b via https://openrouter.ai/api/v1/decisions, pinned to DeepInfra (deepinfra/bf16). The declared response identity was nvidia/nemotron-3.5-decision-8b-20261208. Precision was bf16. Provider output accounting was zero on 0, nonzero on 1,456, and unavailable on 0 first attempts. Response bodies showed generated text on 0 attempts. The responses omitted a separate reasoning-token counter.

### Cloudflare Clef 2

745/1,456 correct (51.17%), 1,456 usable. Median 225.33 ms and p95 438.10 ms. Rank 33 of 41 in the December 17 comparison. API reported USD 0.21209808 across 1,456 rows.

Cloudflare Clef scored 615/1,456 at 341.92 ms median and 685.21 ms p95. On the same inputs, 298 were correct only for Cloudflare Clef 2 and 168 only for Cloudflare Clef. Both returned usable answers on 1,456 inputs. Among categories with at least 20 inputs, the largest relative gain was Value of information (27/40 versus 9/40). The largest relative deficit was Reference binding (12/35 versus 16/35).

Requested cloudflare/clef-2 via https://openrouter.ai/api/v1/decisions, pinned to Cloudflare (cloudflare). The declared response identity was cloudflare/clef-2-20261211. Precision was unknown. Provider output accounting was zero on 1,456, nonzero on 0, and unavailable on 0 first attempts. Response bodies showed generated text on 0 attempts. The responses omitted a separate reasoning-token counter.

### Readiness checks

Telnyx Decision Flash and Pro each returned HTTP 403 during readiness. Both have zero scored attempts. Jina Decision v1 and Solon 1.0 require provider API access for hosted testing. Both have zero scored attempts. [Jina Decision v1](https://jina.ai/models/jina-decision-v1) · [Sciforium Solon 1.0](https://www.sciforium.ai/models/solon-1-0) · [Telnyx decision access](https://developers.telnyx.com/docs/inference/decision-models)

[Native configuration and usage audits](results/releases/system1_v5_native_2026-12-17/dec17_native_model_audits.json) · [Item-level usage, status and source hashes](results/releases/system1_v5_native_2026-12-17/dec17_native_usage.csv.gz) · [Catalogue and independent audit provenance](results/releases/system1_v5_native_2026-12-17/dec17_native_sources.json) · [Matched model and category outcomes](results/releases/system1_v5_native_2026-12-17/dec17_native_matched_results.json) · [Frozen preceding release manifest](results/releases/system1_v5_native_2026-12-17/parent_dec11_openrouter_manifest.json)

## HY4 Flash and Qwen 4 Max with reasoning disabled

Ranks in this section describe the December 11 release.

Two ordinary chat LLM references tested with reasoning disabled. Each received the same fixed 1,456 prompts as the earlier Terra test with the 16-token cap, a pinned OpenRouter provider, and no fallback. Catalogue entries declare the dated endpoints. Every response returned its undated model alias. The records verify routing and reported behavior. The served weights lack independent verification. The Qwen 4 Max result covers OpenRouter chat. QwenCloud’s native decision-model is a separate service outside this evaluation.

### HY4 Flash · no reasoning

626/1,456 correct (42.99%), 1,455 usable. Median 1315.18 ms, p95 1909.39 ms. Below the 45% main comparison threshold. OpenRouter reported $0.051191528 USD for 1,456 requests.

OpenRouter Chat Completions routed tencent/hy4-flash through tencent/fp8 with catalogue endpoint tencent/hy4-flash-20261116 and FP8. 1,456/1,456 first attempts reported zero reasoning tokens with no reasoning text. 1,456 recorded nonzero answer output tokens. Unusable attempts include 1 invalid outputs, 0 HTTP/API failures and 0 transport failures. One HY4 Flash reply finished normally and returned an option ID outside the allowed set.

Among categories with at least 20 questions, its highest scores were Temporal intervals (19/25), Numerical pattern recognition (15/20). Its lowest were Causal intervention (9/37), Sequential procedures (12/47). Category scores describe this bank and its selection history.

Against GPT-6.1 Terra on the same inputs, it got 68 right that Terra missed and missed 630 that Terra got right. Terra answered 1,188/1,456 correctly at 1160.22 ms median and 1728.75 ms p95. Terra’s known charge subtotal was US$0.75732600 with 2 unreported charges. The routing, collection dates, and model configurations differ. Its closest score among the selected DeepSeek, T-Decision and Drex comparisons was DeepSeek V4.1 Flash 1017 · reasoning off at 528/1,456 correct and a 725.77 ms median. Their paired outcome included 308 correct only here and 210 correct only for DeepSeek V4.1 Flash 1017 · reasoning off. Its known USD subtotal was $0.05799740352, with 0 unknown charges.

### Qwen 4 Max · no reasoning

826/1,456 correct (56.73%), 1,445 usable. Median 837.60 ms, p95 1911.37 ms. Rank 24 of 38 among qualifying configurations. OpenRouter reported $1.071330675 USD for 1,456 requests.

OpenRouter Chat Completions routed qwen/qwen4-max through alibaba/us-east-1 with catalogue endpoint qwen/qwen4-max-20261115 and precision undisclosed. 1,456/1,456 first attempts reported zero reasoning tokens with no reasoning text. 1,456 recorded nonzero answer output tokens. Unusable attempts include 11 invalid outputs, 0 HTTP/API failures and 0 transport failures. 11 invalid replies had a length finish at the shared 16-token cap.

Among categories with at least 20 questions, its highest scores were Necessary conditions (30/32), One-to-one assignments (39/44). Its lowest were Sequential procedures (6/47), Robust decisions without a prior (10/39). Category scores describe this bank and its selection history.

Against GPT-6.1 Terra on the same inputs, it got 81 right that Terra missed and missed 443 that Terra got right. Terra answered 1,188/1,456 correctly at 1160.22 ms median and 1728.75 ms p95. Terra’s known charge subtotal was US$0.75732600 with 2 unreported charges. The routing, collection dates, and model configurations differ. Its closest score among the selected DeepSeek, T-Decision and Drex comparisons was T-Decision-1 9B Q5_K_M at 807/1,456 correct and a 638.18 ms median. Their paired outcome included 257 correct only here and 238 correct only for T-Decision-1 9B Q5_K_M. That local run’s hardware and electricity costs are unmetered.

On the same 1,456 inputs, HY4 Flash · no reasoning had 171 unique correct and Qwen 4 Max · no reasoning had 371. Both got 455 correct and 1,444 responses were usable from both.

[Run audit and configuration](results/releases/system1_v5_native_2026-12-17/dec11_openrouter_model_audits.json) · [Source and catalogue hashes](results/releases/system1_v5_native_2026-12-17/dec11_openrouter_sources.json) · [Item-level usage and reported charges](results/releases/system1_v5_native_2026-12-17/dec11_openrouter_usage_evidence.csv.gz) · [Matched comparisons across models and categories](results/releases/system1_v5_native_2026-12-17/dec11_openrouter_matched_results.json) · [Display names keyed by configuration](results/releases/system1_v5_native_2026-12-17/display_names.json) · [Frozen previous presentation manifest](results/releases/system1_v5_native_2026-12-17/parent_local_labels_manifest.json)

## T-Decision-1 on ASUS Ethernet

Ranks in this section describe the December 11 T-Decision presentation, with 37 qualifying configurations.

T-Decision-1 9B Q5_K_M scored 807/1,456 (55.43%), the highest score among recorded local full-bank v5 configurations. It ranks 25/37 among qualifying configurations, with all 1,456 replies usable. The median was 638.18 ms and the p95 was 9.28 s. 209 requests took over five seconds.

It gained 103 correct answers over D3 Flash 9B on the same bank. It got 219 right that D3 missed and missed 116 that D3 got right. Its median/p95 was 638/9,276 ms, compared with 577/6,616 ms for D3 in an earlier session.

Exceptions and priorities (23/24) and forward conditionals (21/22) were strengths. Sequential procedures (9/47) and decisions without a prior (11/39) were weaker.

The smaller presets each stopped after the same first 50 questions because their median exceeded five seconds. On that same prefix, the 9B scored 28/50 with a 565 ms median. Only the 9B has a full-bank score and rank.

| Preset | Screen score | Median | p95 | Over five seconds |
|---|---:|---:|---:|---:|
| T-Decision-1 2B Q8_0 | 16/50 | 7,870 ms | 8,547 ms | 50/50 |
| T-Decision-1 4B Q4_K_M | 27/50 | 7,447 ms | 9,051 ms | 26/50 |

Each preset on the ASUS Ethernet router requested both the local CUDA device and the Ethernet RPC device. The presets declared layer splitting with a 47/53 split for 2B and 4B and 55/45 for 9B. Router settings described a 4,096-token context, batch and microbatch with prompt caching and context shifting disabled. The publisher renderer reproduced all 1,556 input lengths. The installed GGUF weight identity, actual GPU layer placement and internal generation behavior remain unverified.

These are native llama.cpp SystemOne text measurements. All 1,556 recorded first attempts returned usable typed choices with zero reported output tokens. Cold loading, readiness and idle time are excluded from timings. Local hardware and electricity are unmetered.

## December 11 hosted results

Ranks in this section describe the December 11 hosted release, which had 36 active configurations.

### SubQ Snap 1.3

SubQ Snap 1.3 scored 947/1,456 (65.04%), with 1,456 usable replies and rank 14/36. Median/p95 complete-response times were 306.92/749.42 ms. SubQ Snap 1.2 scored 927/1,456 (63.67%), with 174.29/195.47 ms median/p95. Paired outcomes include 81 new-only and 61 predecessor-only correct responses. Across 1,456 commonly usable items, the new and previous versions scored 947 and 927.

Against Snap 1.1, which scored 943/1,456, Snap 1.3 changed by +4 correct. The two previous Snap versions remain in dated evidence.

Largest category gains were Exact truth counting 39 to 45/68, Scheduling 29 to 34/54, Selecting a tool or requesting clarification 14 to 18/35.

Largest category losses were Truth-teller consistency 53 to 49/69, Information-flow security 25 to 22/36, Causal intervention 33 to 31/37.

On 1,456 commonly usable questions, multiclass Brier score changed from 0.4690 to 0.4422 (lower is better). Incorrect choices with selected probability at least 0.90 changed from 51 to 29.

SubQ retired Snap 1.2 and redirects it to Snap 1.3. The measured new default gains 20 correct answers, with higher median and p95 latency in these runs.

SubQ returned no monetary usage. Its model pricing page lists text input as free, while its December 7 release notes list USD 0.04 per million text input tokens. Applying that stated rate to the observed inputs gives a USD 0.03144932 scenario, equal to the prior captured estimate. The actual charge is unknown.

The provider’s direct SystemOne endpoint declared subq-snap-1.3; precision was unspecified. Readiness remains outside scoring. All first attempts are retained, including 0 HTTP 429 responses. 1,456 primary responses reported a native output counter. The raw subtotal is 0, with 0 nonzero counters. Generated text was observed in 0 replies. Internal generation was not independently established.

### Drex Max v1.2

Drex Max v1.2 scored 1,000/1,456 (68.68%), with 1,456 usable replies and rank 7/36. Median/p95 complete-response times were 335.45/465.07 ms. Drex Max v1.1 · Nace native scored 996/1,456 (68.41%), with 344.59/490.10 ms median/p95. Paired outcomes include 42 new-only and 38 predecessor-only correct responses. Across 1,454 commonly usable items, the new and previous versions scored 999 and 996.

Largest category gains were Object swaps 23 to 26/43, Scheduling 35 to 37/54, Truth-teller consistency 54 to 56/69.

Largest category losses were Sequential procedures 25 to 21/47, Numerical pattern recognition 15 to 13/20, Understanding requests and routing 29 to 27/31.

On 1,454 commonly usable questions, multiclass Brier score changed from 0.4170 to 0.4149 (lower is better). Incorrect choices with selected probability at least 0.90 changed from 34 to 26.

Nace retired native v1.1 and its catalogue redirects the old ID to v1.2. The measured new default gains four correct answers and lowers median and p95 latency, with a higher input tariff.

The USD 0.03144932 bank tariff estimate and USD 0.00000356 excluded readiness estimate sum to the exact observed aggregate debit of USD 0.03145288 from existing credit. Per-request monetary counters were unreported. The published input tariff rose from USD 0.03 to USD 0.04 per million versus v1.1.

The provider’s direct SystemOne endpoint declared drex-max-v1.2; precision was unspecified. Readiness remains outside scoring. All first attempts are retained, including 0 HTTP 429 responses. 1,456 primary responses reported a native output counter. The raw subtotal is 238,910, with 1,456 nonzero counters. Generated text was observed in 0 replies. Internal generation was not independently established.

[SubQ model prices](https://docs.subq.ai/using-the-api/models/) · [SubQ release notes](https://docs.subq.ai/using-the-api/release-notes/) · [Nace model tariff](https://console.nace.ai/docs/drex/reference/models)

## December 3 hosted comparisons

### Liquid d1.3-ultra

Liquid d1.3-ultra scored 1,030/1,456 (70.74%), with 1,450 usable responses and rank 4/36. The median was 226.65 ms and p95 1,210.02 ms. OpenRouter reported $0.028808934 in charges, with 6 unknown. It scored +74 on the same bank versus d1.2-ultra (956/1,456, 269.87 ms median, 983.44 ms p95 and $0.02893). On the 1,450 commonly usable inputs, the new and older Ultra models scored 1,030 and 953, respectively.

Largest category gains were Quantitative reasoning 82 to 132/200, Information-flow security 23 to 32/36, Scheduling 37 to 46/54.

Largest category drops were Sequential procedures 19 to 14/47, Spatial tracking 24 to 19/35, Recognizing multiple requested actions 34 to 30/34.

Liquid d1.3-ultra replaces d1.2-ultra in the active comparison. The earlier Ultra measurements remain downloadable, and d1.2 standard remains eligible as a separate tier.

All 1,450 usable responses reported zero output tokens.

Liquid used the native OpenRouter Decisions API pinned to Liquid, with liquid/d1.3-ultra resolving to liquid/d1.3-ultra-20261130. Collection dates in Toronto were 2026-12-03. The phases covered attempts 1–215 with 3 workers, 216–224 with 3 workers, 225–1,456 with 1 worker. All 6 upstream HTTP 429 responses stayed in the attempted denominator. Continuations processed only unattempted inputs. Pooled latency includes unsuccessful attempts and excludes pacing pauses between requests. The two versions were measured in separate sessions.

The provider metadata left Liquid's serving precision unspecified.

### LingDT Decision Fast 1.0 free screen

LingDT Decision Fast 1.0 scored 18/100 under the benchmark's strict native response rule, with 61/100 usable. The same responses scored 29/100 when only the choice was scored. 39 responses failed the strict probability-sum tolerance of 10⁻⁶ with deviations consistent with four-decimal rounding. The choice-only score is diagnostic. The 100-input screen has no full-bank score or rank.

Strict scores on the same screen inputs were Liquid d1.2-ultra 62/100, Baseten Bison 1 69/100, StartLux Instant 4B Q8 46/100, Liquid d1.3-ultra 68/100.

The free Ant Digital FP8 route reported $0 across 100 scored requests, with a 1,044.18 ms median and 1,521.33 ms p95. The catalog snapshot was antdigital/lingdt-decision-fast-1.0-20261126:free. The response model field was antdigital/lingdt-decision-fast-1.0-20261126. Readiness requests are excluded from both sessions.

## November 22 hosted comparisons

4 separate full-bank evaluations use the same 1,456 inputs, 43 categories and 45% cutoff. The new Baseten variants join the comparison alongside Mammoth and Elephant. Microsoft-Decision-1.1 is the new default measurement. The previous Microsoft result remains archival. DeepSeek V4.1 Flash adds an LLM reference via the pinned DeepInfra FP8 route.

| Configuration | Correct / 1,456 | Usable | Accuracy on usable | Median / p95 | Known USD | November 22 placement |
|---|---:|---:|---:|---:|---:|---|
| Baseten Bison 1 | 980/1,456 (67.31%) | 1,456/1,456 | 67.31% | 280 / 955 ms | $0.08062 | rank 8/36 |
| Baseten Groundhog 1 | 824/1,456 (56.59%) | 1,456/1,456 | 56.59% | 271 / 866 ms | $0.02822 | rank 24/36 |
| Microsoft-Decision-1.1 | 827/1,456 (56.80%) | 1,456/1,456 | 56.80% | 325 / 996 ms | $0.02941 | rank 23/36 |
| DeepSeek V4.1 Flash 1017 · reasoning off | 528/1,456 (36.26%) | 1,239/1,456 | 42.62% | 726 / 1739 ms | $0.05800 | below the exact cutoff |

DeepSeek received the same single-number prompt and 16-token cap as Terra, with reasoning off. 1,456 responses reported zero reasoning tokens and contained no dedicated reasoning fields with content. 217 primaries failed the answer format, including 215 that hit the token cap. Some started explaining in the visible reply. Every primary counts toward operational accuracy. Accuracy on usable responses shows the scores after excluding unusable answers.

Each native route reported one output-accounting token per usable decision. The validated responses contained a choice and probabilities, with no generated-text fields.

- Baseten Bison 1 scored +10 correct versus Mammoth-1 (latest named alias) (970/1,456). On 1,455 commonly usable questions, the scores were 979 and 970. The reference median/p95 was 188 / 727 ms and its known subtotal was $0.04833 + ?. Largest category gains: Quantitative reasoning 92 to 121/200, Applying a contextual content policy 16 to 24/27. Largest category drops: Object swaps 29 to 17/43, Truth-teller consistency 43 to 37/69.
- Baseten Groundhog 1 scored +104 correct versus Elephant-1 (720/1,456). On 1,456 commonly usable questions, the scores were 824 and 720. The reference median/p95 was 124 / 268 ms and its known subtotal was $0.01697 + ?. Largest category gains: Quantitative reasoning 73 to 100/200, Necessary conditions 18 to 29/32. Largest category drops: Truth-teller consistency 38 to 34/69, Selecting a tool or requesting clarification 19 to 15/35.
- Microsoft-Decision-1.1 scored +190 correct versus Microsoft-Decision-1 (637/1,456). On 1,456 commonly usable questions, the scores were 827 and 637. The reference median/p95 was 284 / 790 ms and its known subtotal was $0.03001. Largest category gains: Necessary conditions 11 to 29/32, Causal intervention 12 to 29/37. Largest category drops: Value of information 23 to 17/40, Selecting a tool or requesting clarification 18 to 16/35.
- DeepSeek V4.1 Flash 1017 · reasoning off scored -660 correct versus GPT-6.1 Terra · no reasoning (1,188/1,456). On 1,237 commonly usable questions, the scores were 527 and 1,034. The reference median/p95 was 1160 / 1729 ms and its known subtotal was $0.75733 + ?. Largest category drops: Quantitative reasoning 160 to 97/200, Exact truth counting 50 to 18/68.

The November 22 sessions ran up to three concurrent requests per model and overlapped across models. Latency differences describe the measured sessions and could also reflect concurrency, routing or service load. Individual timing includes unsuccessful primaries. Readiness requests stay outside scored counts and costs. A tariff estimate and an unknown actual charge are different evidence from an API-reported amount.





## November 17 snapshot: Liquid d1.2

Two native Liquid versions add 2,912 usable first attempts with no errors, scored retries or client truncation. The frozen bank remains 1,456 questions across 43 categories; exactly 45% requires 656 correct. At the November 17 release, there were 46 complete configurations, with 33 active, six below cutoff and seven superseded. At the user's direction d1.2 replaces d1 and d1.1, while d1.2-ultra replaces d1-ultra. The two new tiers remain concurrent; every older measurement is archived separately from below-cutoff results.

Ultra's overall +14 correct includes a conspicuous quantitative regression: AQuA fell from 126/200 to 82/200 (−44). The other 1,256 questions gained a net 58 correct. Its median and p95 were both higher across these separate sessions. This is a mixed result, not a uniform upgrade.

Liquid d1.2-ultra scored 956/1,456 (65.66%), rank 10/33, versus d1-ultra's 942: +14 correct (+0.96 percentage points). Paired outcomes were 787 both correct, 169 new-only, 155 old-only and 345 neither. On 1,454 commonly usable inputs it scored 955 versus 942; one more correct came where the old configuration was unusable. Assignment improved from 32 to 41/44, sequential procedures from 10 to 19/47, and truth-teller consistency from 41 to 48/69. AQuA fell from 126 to 82/200; extraction is 17/36 and causal inference 15/39. These category patterns qualify the overall gain.

Liquid d1.2 scored 805/1,456 (55.29%), rank 22/33, versus d1.1's 777: +28 correct (+1.92 percentage points). Paired outcomes were 652 both correct, 153 new-only, 125 old-only and 526 neither. On 1,455 commonly usable inputs it scored 805 versus 777. Information flow improved from 15 to 22/36 and Boolean scope from 8 to 14/18, while exact truth-count reasoning fell from 44 to 39/68. Necessary conditions scored 31/32 and MAIQ sequences 16/20; sequential procedures are 12/47 and causal inference 9/39. Examples describe this selected bank and retain their denominators.

On the same 1,456 inputs Ultra scored 151 more correct than standard. There were 667 both correct, 289 Ultra-only, 138 standard-only and 362 neither. Ultra's higher score came with a higher measured median/p95 and API-reported cost in this collection.

New API-reported OpenRouter USD charges cover all 1,456 requests per model: Ultra USD 0.028928760; standard USD 0.01377560. Old Ultra's known USD 0.028907928 has two unknown charges; old d1.1's USD 0.01377218 has one. Those incomplete historical subtotals do not establish a full-bank cost saving. New median/p95 were 269.87/983.44 ms (Ultra) and 224.86/391.23 ms (standard), versus 206.63/482.94 ms and 189.91/529.50 ms previously. Ultra was slower at both measures; standard had a slower median and faster p95. Separate sessions do not isolate model weights as the cause.

Collected November 17 through OpenRouter's native /api/alpha/decisions route pinned to Liquid, with fallbacks disabled. Requested liquid/d1.2-ultra and liquid/d1.2 returned dated snapshots liquid/d1.2-ultra-20261116 and liquid/d1.2-20261116. Precision is unknown; provider declarations do not independently attest immutable weights or generation implementation. Each model retained 18 matching configuration checks. All reported output counters were zero, with no generated reasoning text observed; independent zero-generation attestation is unavailable. Separate readiness charges USD 0.0000021/0.000001 are excluded. Pooled per-item latency includes every primary, including Ultra's 8,560.52 ms request, and excludes idle pacing and pauses; it is not sustained throughput. The fixed bank does not test option-order invariance or the declared long-context limit. Category examples are post hoc and descriptive; all 43 category counts, current competition ranks and leader counts are available. AQuA selection dependence and unresolved MAIQ original human-item rights remain. Source collection-analysis ranks refer to the frozen November 15 cohort; liquid12_current_analysis.json uses the November 17 cohort of 33 active models.

## November 15 snapshot: Nimble and SubQ

Historical section: counts, ranks and current-cohort descriptions in this preserved section refer to November 15 and 34 active models. November 17 used 33.

### Nimble v4.1 Max and SubQ Snap 1.2: latest-version tradeoffs

Nimble v4.1 Max and SubQ Snap 1.2 add 2,912 usable first attempts on the frozen 1,456-question/43-category bank. There were no errors, scored retries or client truncation. The exact 45% threshold is unchanged: 656 correct are required. There are now 44 complete configurations, 34 active, six below cutoff and four superseded versions. At the user's direction these latest versions replace Nimble v4 Max and SubQ Snap 1.1 in active graphs; all older records remain archival, not below cutoff. Both Perplexity size variants remain active.

Nimble v4.1 Max scored 950/1,456 (65.25%), ranking 11/34, versus v4 Max's 943/1,456: +7 correct (+0.48 percentage points). On 1,455 commonly usable inputs it scored 949 versus 943; one additional correct answer is new coverage where the old result retained an HTTP 402. Median/p95 were 193.19/248.45 ms versus 240.06/351.23 ms. The 12,050.47 ms first primary remains included. Scheduling improved to 36/54 from 29/54 and sufficiency to 26/29 from 20/29; sequential procedures regressed to 9/47 from 18/47. Quantitative reasoning was 85/200, versus D3 Ultra's 124/200 and Fastino's 89/200. In the current 34-model cohort, Nimble ties the object-swaps lead at 29/43 and multiple-action recognition at 34/34 (competition rank 1); its 9/47 sequential-procedure score trails the 32/47 leader. These are old-version changes and matched-category comparisons, not proof of a general capability gain.

SubQ Snap 1.2 regressed to 927/1,456 (63.67%), ranking 14/34, versus 1.1's 943/1,456 (64.77%): −16 correct (−1.0989 percentage points). It replaces 1.1 because the provider retired the older version and the user requested the latest, not because accuracy improved. Median/p95 were 174.29/195.47 ms versus 177.24/205.54 ms, about 1.66%/4.90% lower across separate sessions. Spatial tracking improved to 26/35 from 20/35 and policy to 20/27 from 15/27; fault isolation improved to 10/11 from 6/11, a small denominator. Quantitative reasoning regressed to 81/200 from 88/200 and extraction to 13/36 from 18/36. In the current cohort, SubQ ties the untrusted-content lead at 35/35 and current-intention tracking at 33/33 (competition rank 1), and ranks 3/34 on truth-teller consistency at 53/69 versus the 56/69 leader. Its quantitative 81/200 trails the 160/200 overall-category leader. Old-version gains do not automatically establish a current-cohort strength.

Both captured tariffs are USD 0.04 per million input tokens, with output free. New estimates cover all 1,456 primaries each: Nimble USD 0.03103948 and SubQ USD 0.03144932. Actual API monetary charges are unreported for all 1,456 per model, not reported zero. SubQ 1.1 and 1.2 have exactly equal full-bank estimates, USD 0.03144932: this is lower accuracy at the same estimate with slightly lower measured latency. Nimble's old USD 0.03856199 estimated subtotal covers only 1,235 records, with 221 unknown costs and no API-reported charges; it is not extrapolated and cannot establish a precise billing-savings percentage or price cut. Separate readiness estimates USD 0.00000412/0.00000440 are excluded.

Native direct /v1/systemone requested and returned nimble-v4.1-max (Bespoke Labs, declared change November 5) and subq-snap-1.2 (Subquadratic, declared release November 11). Collection was November 15, with 18 matching metadata checks each. Hosted precision is unknown. Version/deployment declarations do not independently attest immutable weights or generation implementation. Nimble's two raw output-accounting tokens per question (2,912 total) are retained under the native counter policy; SubQ reports zero. No generated reasoning text was observed; independent zero-generation attestation is unavailable. Pooled individual latency includes slow primaries and excludes idle pacing; it is not sustained throughput. Separate sessions do not isolate a weight-only cause. This fixed bank does not test option-order invariance or the providers' long-context limits. Category examples are post hoc and descriptive; the all-43-category files preserve denominators, current competition ranks and leader counts. Examples are drawn from categories with at least 15 items except the explicitly small fault-isolation example. Old pair files use active_reference for their preceding 42-model baseline cohort; current ranks use the explicit replacement cohort. The original v5 removal cohort, AQuA selection dependence and MAIQ original-rights caveats remain.









## November 13 sessions: Perplexity v1.3 and HeyGen Decision 1

Four full-bank native hosted sessions add 5,824 first attempts, all usable, with no errors, scored retries or client truncation. The frozen 1,456-question/43-category bank and exact 45% cutoff are unchanged. At that dated release there were 42 complete configurations, 34 active, six below cutoff and two superseded versions. This section describes those November 13 sessions; their current ranks are stated below. Perplexity Decider v1.3 replaces v1.2 in the active comparison under the standing current-version policy; all older measurements and primary records remain unchanged. The new direct route/version/date and cost basis remain separately labelled.

Perplexity Decider v1.3 scored 984/1,456 (67.58%), versus v1.2’s 949; median response time was 215.68 ms versus 245.84 ms. Flash v1.3 scored 667/1,456 (45.81%) at a 124.87 ms median. HeyGen Decision 1 scored 937/1,456 (64.35%) at 340.16 ms, and Turbo preview 959/1,456 (65.87%) at 270.98 ms. Turbo adds 22 correct answers with lower measured median and API-reported cost. The paired HeyGen outcomes were 863 both correct, 74 standard-only, 96 Turbo-only and 423 neither. Both remain distinct native decision models; Turbo is preview, not an ordinary generative LLM reference.

In the December 23 comparison the ranks were 9/41 for Perplexity Decider v1.3 · native, 14/41 for HeyGen Decision 1 Turbo · preview, 18/41 for HeyGen Decision 1 · Nov 12, and 41/41 for Perplexity Decider Flash v1.3 · native.

Perplexity’s native input tariffs of USD 0.02/M (Decider) and 0.01/M (Flash) yield captured estimates of USD 0.01534610 and 0.00767305. All 1,456 primaries per model have estimates, but actual API monetary charges are unreported for all 1,456; they are not reported zero charges. Separate readiness estimates of USD 0.00000194 and 0.00000097 are excluded. HeyGen API-reported charges total USD 0.16275784 standard and 0.13255038 Turbo, with no missing charges; their separate USD 0.00001666 and 0.00001071 readiness charges are excluded. These are session subtotals and captured tariffs, not future price guarantees.

Both Perplexity native /v1/decisions requests named explicit v1.3 versions; returned model fields echo those versions without independently attesting immutable weights. HeyGen used OpenRouter’s native Decisions API pinned to HeyGen, declaring November 12 snapshots. Precision is unknown for all four, and each retained 17 matching metadata checks. Perplexity reports one raw output-accounting token per question (1,456 per model), retained without a zero-counter requirement. HeyGen reports zero output tokens. No generated reasoning text was observed, and hidden weights and generation implementation were not independently attested. Per-request timing pools individual primaries and excludes idle dispatch pacing; it is not sustained throughput. HeyGen dispatch gaps met the one-second floor; transport starts after TLS setup are a different timestamp and can be closer together.


## Gemini Decision 1: native hosted decisions

Ranks in this section describe the December 11 T-Decision presentation, with 37 qualifying configurations.

Gemini Decision 1 scored 798/1,456 (54.81%), with all 1,456 responses usable, ranking 27th among 37 active configurations. Median/p95 complete-response latency was 372.08/495.57 ms. API-reported charges total USD 0.0797482, with no missing charges; the separate USD 0.0000116 readiness charge is excluded.

Gemini adds 12 correct answers over Jev 1.14 (786/1,456) at 2.15 times its median latency. Morph Reflex scored 841/1,456 at a 354.45 ms median. It adds 120 correct answers over StartLux Instant 4B Q8, 100 over SingVL and 94 over D3 Flash Q4_K_M. The measurements retain their different routes, dates, precision and hardware.

This is OpenRouter’s native Decisions route pinned to Google AI Studio, requested as google/gemini-decision-1 and returned as google/gemini-decision-1-20261111. Precision is unknown. The fixed full-bank collection on November 12 used first attempts only, with no request errors, scored retries or client truncation and 18 matching metadata snapshots. All responses reported zero output tokens with no generated reasoning text observed; hidden weights and zero-generation internals were not independently attested.


## D3 Flash 9B: a local comparison

Ranks in this section describe the December 11 T-Decision presentation, with 37 qualifying configurations.

D3 Flash 9B Q4_K_M scored 704/1,456 (48.35%), ranking 32nd among 37 qualifying configurations. Median/p95 response latency was 577/6,616 ms, with 1,455 usable responses. Rose names and bars identify this two-computer local setup alongside SingVL.

It adds six correct answers over SingVL (0.41 percentage points), at 1.68 times its median latency, and 26 over StartLux Instant 4B Q8. Request routing is 19/31 versus SingVL’s 8/31, and temporal intervals 17/25 versus 9/25. SingVL leads conversational intention (24/33 versus 14/33), quantitative reasoning (93/200 versus 84/200) and reference binding (22/35 versus 15/35). The small overall difference masks distinct task profiles.

The user reports the same ASUS TUF Ryzen 7 and Lenovo Legion Intel Core i7 deployment, each with an RTX 2060 and 6 GB VRAM, using llama.cpp CUDA/RPC over Ethernet. The API declares native D3 Flash Q4_K_M and 4,096 context. Exact weight identity, equivalence to the older Artemis checkpoint, conversion fidelity and actual GPU placement are not independently attested. Hardware and electricity costs are unmetered. Full configuration and collection details accompany the downloadable evidence.


## SingVL: two-computer local inference

Ranks in this section describe the December 11 T-Decision presentation, with 37 qualifying configurations.

SingVL S1 4B Q4_K_M scored 698/1,456 (47.94%), with all 1,456 responses usable. Median/p95 complete-response latency was 344/1,164 ms. Rose model names and bars identify this two-computer local setup. The user reports an ASUS TUF with AMD Ryzen 7 and a Lenovo Legion with Intel Core i7, each with an RTX 2060 and 6 GB VRAM. The ASUS coordinates llama.cpp CUDA/RPC inference with the Lenovo worker over the LAN. Each GPU retains its own memory; the nominal total is 12 GB across the two computers. This is a different deployment from the purple local baselines. Hardware and electricity are unmetered, not zero; latency includes LAN and adapter overhead.

The result meets the fixed 45% cutoff and ranked 33rd among the 37 active configurations. It exceeds StartLux Instant 4B Q8 by 20 correct answers (1.37 percentage points). Necessary conditions (26/32) and forward conditionals (17/22) are relative strengths; robust decisions without a prior (3/39) and value of information (10/40) are weaknesses. Quantitative reasoning is 93/200 versus StartLux’s 75/200; scheduling is 27/54 versus 17/54, and conversational intention is 24/33 versus 14/33. StartLux leads request routing (19/31 versus 8/31) and value of information (20/40 versus 10/40). The overall lead masks different task profiles. The category figures are descriptive and do not establish a general advantage from adding a second GPU.

The serving API declares Q4_K_M weights, llama.cpp b12301-956591f45 and 4,096-token backend context and input allowance. The original 1,024-context 20-question screen is excluded. The hardware description is user-reported; actual GPU placement, weight-file identity, conversion correctness and zero-generation internals were not independently attested through the API. This score applies to the quantized compatibility runtime, not the original full-precision Transformers implementation. All responses returned valid typed decisions and reported zero output tokens, with no generated reasoning text observed.


## Drex Max v1.1: a separately tested native version

At the November 9 release, native Drex Max v1.1 replaced the older Drex Max in the active graph under the user’s conditional replacement instruction. The older result remains a superseded reference, with every score and recorded response preserved. It is above the 45% cutoff and is not classified as below cutoff.

The new native Nace API declares Drex Max v1.1, released October 28, whereas the earlier DeepInfra/OpenRouter configuration returned an October 16 checkpoint. The new version scored 996/1,456 (68.41%), versus 952/1,456 (65.38%) previously: +44 correct answers (+3.02 percentage points). New median/p95 response times are 345/490 ms, versus 331/1,324 ms. The paired outcomes include 141 new-only correct and 97 old-only correct answers. These are distinct versions, routes and collection sessions; the comparison does not isolate a weight-only effect.

New Drex has no monetary API charge telemetry. Its captured-tariff estimate is USD 0.02355297 at $0.03 per million reported input tokens, with 2 no-usage primary costs unknown. The previous known API-reported subtotal is USD 0.04695126 plus 9 unknown charges. The new estimate is 0.502× that older known subtotal; this comparison does not establish actual billing savings. The retained no-answer HTTP 429 primaries were never replayed or assigned zero cost. Only unattempted inputs resumed after the rate-limit pause. Collection moved from two workers to sequential pacing; waits are outside request timers, so pooled latency is not uniform-throughput evidence. The provider documents 120 requests/minute for free access and 600 for paid access; applicable limits and phases are recorded separately.

Native Drex returns typed choices and probabilities. Raw output-token counters are nonzero in 1454 responses and sum to 238612. Those counters are preserved under the existing native-choice scoring policy. No generated reasoning text was observed; zero generation is not independently attested and is not claimed. Only the captured input-token tariff enters the cost estimate; output is not billed by that tariff.


## REAX: accuracy with an ensemble cost and latency trade-off

The provider describes REAX 1.3 as a large two-model native decision ensemble: it returns probabilities with zero generated answer tokens. In this full-bank test its cost and latency are closer to the LLM references than to the fastest inexpensive decision specialists. It scored 1077/1,456 (73.97%), versus Terra’s 1188/1,456 (81.59%); its median was 946 ms versus Terra’s 1,160 ms (18.4% faster). REAX’s FX-estimated USD cost is 50.8% higher than Terra’s known USD subtotal on the same 1,456 inputs. Terra has 2 unknown charges, so this compares available subtotals rather than complete final bills.

REAX’s FX-estimated selected-record USD cost is 38.2× Fastino’s tariff-estimated cost and 35.0× Morph Reflex’s API-reported cost. These ratios describe the recorded sessions and conversion rate, not guaranteed future prices. Its accuracy qualified it for the December 19 graph. REAX 1.5 supersedes it in the active comparison.


Speed and cost use 🟩 green / 🟨 yellow / 🟧 orange / 🟥 red bands: ≤250 / ≤500 / ≤1,000 / >1,000 ms; ≤$0.010 / ≤$0.025 / ≤$0.050 / >$0.050 per 1,000 questions. ⬜ denotes unmetered or unknown cost. “+ ?” marks missing charges. API-reported USD, tariff estimates, EUR-to-USD FX estimates and free access remain distinct.

## Response time and cost

Timings and costs use individual selected primary records. All 56 preceding configurations retain the same selected records. The T-Decision-1 configurations have separate evidence. Morph Reflex and REAX 1.3 retain their preceding full-bank sessions. Median and p95 include selected unsuccessful requests; they are never averages of category medians. Monetary amounts are selected-record charges or estimates, not guaranteed future prices.

Morph Reflex’s selected 1,456 primaries have API-reported USD charges of $0.032662362. REAX 1.3 reports EUR 1.0204992 across 1456 selected primaries. Its USD $1.14224475456 comparison is an FX estimate, using EUR 1 = USD 1.1193 from the ECB reference rate dated 2026-11-09. The converted USD amount was not reported by the provider. Exact native EUR nanos, conversion records and the captured rate receipt are downloadable. Readiness calls and other unscored requests remain outside these totals.

### Response time

![Response time for provisional v5](results/releases/system1_v5_mobius_2026-12-30/comparison_latency.png)

### Cost per 1,000 questions

![Cost per 1,000 questions for provisional v5](results/releases/system1_v5_mobius_2026-12-30/comparison_cost.png)

## Category results

The category scale is fixed at 0–100%. Each cell shows correct/retained total and percentage; ★ marks all tied leaders. Category sizes vary after removal.

![Fixed accuracy scale](results/releases/system1_v5_mobius_2026-12-30/accuracy_legend.png)

### Rules, evidence and logical scope

F01 Lookup and filtering (n=5); F02 Forward conditionals (n=22); F03 Necessary conditions (n=32); F04 Boolean scope (n=18); F05 Quantifiers and sets (n=9); F11 Sufficiency and inconsistency (n=29).

![Rules, evidence and logical scope accuracy with retained counts and tied leaders](results/releases/system1_v5_mobius_2026-12-30/categories_rules.png)

### Ordering, schedules and assignments

F06 Comparisons (n=7); F07 Scheduling (n=54); F08 One-to-one assignments (n=44); F14 Temporal intervals (n=25); F22 Preference ordering (n=9).

![Ordering, schedules and assignments accuracy with retained counts and tied leaders](results/releases/system1_v5_mobius_2026-12-30/categories_ordering.png)

### State tracking and perspectives

F09 Exact truth counting (n=68); F10 Truth-teller consistency (n=69); F12 Object swaps (n=43); F13 Sequential procedures (n=47); F15 Spatial tracking (n=35); F16 Reference binding (n=35); F17 Beliefs and perspectives (n=19).

![State tracking and perspectives accuracy with retained counts and tied leaders](results/releases/system1_v5_mobius_2026-12-30/categories_state.png)

### Causes, plans and authoritative evidence

F18 Causal intervention (n=37); F19 Exceptions and priorities (n=24); F20 Planning (n=16); F21 Directed reachability (n=5); F23 Rule counterexamples (n=14); F24 Authority and stale records (n=8); F25 Fault diagnosis (n=11).

![Causes, plans and authoritative evidence accuracy with retained counts and tied leaders](results/releases/system1_v5_mobius_2026-12-30/categories_causes.png)

### Decisions under uncertainty

F26 Probabilistic risk (n=30); F27 Value of information (n=40); F28 Robust decisions without a prior (n=39); F29 Strategic decisions (n=39); F30 Concurrent-history consistency (n=38); F31 Information-flow security (n=36).

![Decisions under uncertainty accuracy with retained counts and tied leaders](results/releases/system1_v5_mobius_2026-12-30/categories_uncertainty.png)

### Practical decisions: scope, policy and actions

P01 Understanding requests and routing (n=31); P02 Recognizing multiple requested actions (n=34); P03 Tracking current conversational intention (n=33); P04 Selecting a tool or requesting clarification (n=35); P05 Checking authorization and scope (n=35).

![Practical decisions: scope, policy and actions accuracy with retained counts and tied leaders](results/releases/system1_v5_mobius_2026-12-30/categories_practical_actions.png)

### Practical decisions: evidence, security and quality

P06 Making decisions with untrusted content (n=35); P07 Applying a contextual content policy (n=27); P08 Extracting and normalizing facts (n=36); P09 Checking claims against supplied evidence (n=32); P10 Assigning severity or priority from a rubric (n=31).

![Practical decisions: evidence, security and quality accuracy with retained counts and tied leaders](results/releases/system1_v5_mobius_2026-12-30/categories_practical_evidence.png)

### IQ sequences and admissions-style mathematics

F32 Numerical pattern recognition (n=20); F33 Quantitative reasoning (n=200).

![IQ sequences and admissions-style mathematics accuracy with retained counts and tied leaders](results/releases/system1_v5_mobius_2026-12-30/categories_numerical.png)

## ASUS native v5 partial screens

These are separate 100-question screens on the fixed answer-blind shuffled v5 prefix, with unstratified category counts. They are not 1,456-question scores, full-bank rankings or classifications against the 45% cutoff. At the November 13 ASUS-screen publication, the 42 complete configurations and 61,152-record main ledgers were preserved. The partial screens remain unchanged and separate. The same 100 inputs were used for each screen. No score was extrapolated to the unattempted 1,356 questions per model.

| Configuration | Correct / screen | Usable | Median | p95 | Wilson 95% upper | Continuation | Cost |
|---|---:|---:|---:|---:|---:|---|---|
| QEV 0.5B · native FP32 text/readout | 19/100 (19.00%, sample only) | 100/100 | 🟩 169.74 ms | 🟨 454.82 ms | 27.78% | Stopped; no full-bank classification | ⬜ Unmetered hardware / electricity |
| QEV 1.3B · native FP32 text/readout | 22/100 (22.00%, sample only) | 100/100 | 🟨 263.78 ms | 🟧 891.50 ms | 31.07% | Stopped; no full-bank classification | ⬜ Unmetered hardware / electricity |
| GS1 0.8B · native PyTorch FP32 eager resident | 27/100 (27.00%, sample only) | 100/100 | 🟥 1111.32 ms | 🟥 1442.01 ms | 36.43% | Stopped; no full-bank classification | ⬜ Unmetered hardware / electricity |

Each screen stopped at the predefined 100-question check because its Wilson 95% upper bound was below 45%. This is a sequential screening heuristic, not a formal repeated-look guarantee or a full-bank inclusion decision. All attempted answers were usable first primaries; there were no scored retries, errors, truncation or runtime-condition changes. All reported output counters were zero, with no generated reasoning text observed and no independent zero-generation attestation. QEV 0.5B reported abstained=true on five responses and QEV 1.3B on two, while returning valid typed choices; those choices are scored normally and the flags remain in the usage ledger. Local hardware and electricity are unmetered, not zero cost. Pooled individual latencies exclude idle pacing and do not measure sustained throughput.

The user confirmed one ASUS RTX 2060 running the publisher’s native PyTorch implementation with 4,096-token context and one resident model at a time. Server replies declared CUDA, reuse and stable runtime profiles. These declarations do not independently attest GPU execution, exact installed weights or source/conversion fidelity. QEV text/readout was declared FP32 with repeated-KV CUDA SDPA; unused vision weights retained BF16 storage. GS1 used its declared FP32 CUDA eager-reference runtime; its replies did not declare a backbone/version checkpoint, so none is inferred. These samples describe the ASUS-served FP32 configurations; the original BF16 runtime was not measured. The compact QEV 0.5B and 1.3B packages legitimately declare parent QEV 0.8B and 2B backbones; parent names are not a precision or installed-weight attestation. This is a separate native single-GPU configuration from earlier distributed GGUF/llama.cpp/RPC measurements.

Initial model loading, synthetic readiness and oversize checks, earlier 2,048-context per-request preflight, pre-score 4,096-context readiness cycles and the unscored monitor diagnostic are excluded. An unscored control test found that GET /props unloaded native weights; monitoring was changed to catalogue-only before any scored primary. Those earlier records remain separately archived. Source rights, frozen cohort-conditioned question selection, AQuA error-selection dependence and the unresolved original MAIQ item-rights caveat remain unchanged; the 120 companion diagnostics retain separate denominators.

- [Screen method, stops and runtime limitations](results/releases/system1_v5_native_2026-12-17/ASUS_NATIVE_SCREEN_NOTES.md)
- [Separate 100-question screen summaries](results/releases/system1_v5_native_2026-12-17/asus_native_screen_statistics.json)
- [Server-declared runtime profiles and source hashes](results/releases/system1_v5_native_2026-12-17/asus_native_screen_profiles.json)
- [Partial-screen individual timing evidence](results/releases/system1_v5_native_2026-12-17/asus_native_screen_timing.csv.gz)
- [Partial-screen unmetered cost evidence](results/releases/system1_v5_native_2026-12-17/asus_native_screen_cost.csv.gz)
- [Partial-screen correctness and usability booleans](results/releases/system1_v5_native_2026-12-17/asus_native_screen_correctness.csv.gz)
- [Partial-screen native usage and record hashes](results/releases/system1_v5_native_2026-12-17/asus_native_screen_usage.csv.gz)
- [Partial-screen audit and review provenance](results/releases/system1_v5_native_2026-12-17/asus_native_screen_audit.json)
- [Frozen full-bank parent manifest](results/releases/system1_v5_native_2026-12-17/parent_hosted_refresh_manifest.json)







## Below the 45% cutoff

V5 uses the retained 1,456-question bank and 45% cutoff. Historical v4 scores below use its original 2,157 questions and former 62% cutoff.

- **Drex v2.0: v5 653/1,456 (44.85%)**; coverage 95.26%. Historical v4: 1296/2,157 (60.08%).
- **D3 Artemis 9B IQ3_M: v5 631/1,456 (43.34%)**; coverage 88.74%. Historical v4: 1322/2,157 (61.29%).
- **HY4 Flash · no reasoning: v5 626/1,456 (42.99%)**. Coverage 99.93%.
- **Cerno 4B v1.2 NF4: v5 598/1,456 (41.07%)**; coverage 89.90%. Historical v4: 1276/2,157 (59.16%).
- **DeepSeek V4.1 Flash 1017 · reasoning off: v5 528/1,456 (36.26%)**; coverage 85.10%.
- **meraGPT Decider 1: v5 338/1,456 (23.21%)**; coverage 100.00%. Historical v4: 620/2,157 (28.74%).

## Superseded versions retained for reference

Version replacement is separate from the 45% cutoff. All measurements and recorded responses remain available.

- **Drex Max: 952/1,456 (65.38%)**; median/p95 331/1,324 ms; known cost $0.04695 + ?. Superseded by the separately tested native version, not below cutoff.
- **Perplexity Decider v1.2: 949/1,456 (65.18%)**; median/p95 246/416 ms; known cost $0.01572 + ?. Superseded by the separately tested native version, not below cutoff.
- **Nimble v4 Max: 943/1,456 (64.77%)**; median/p95 240/351 ms; known cost $0.03856 + ?. Superseded by the separately tested native version, not below cutoff.
- **SubQ Snap 1.1: 943/1,456 (64.77%)**; median/p95 177/206 ms; known cost $0.03145. Superseded by the separately tested native version, not below cutoff.
- **Liquid d1: 674/1,456 (46.29%)**; median/p95 175/768 ms; known cost $0.01378. Superseded by the separately tested native version, not below cutoff.
- **Liquid d1.1: 777/1,456 (53.37%)**; median/p95 190/529 ms; known cost $0.01377 + ?. Superseded by the separately tested native version, not below cutoff.
- **Liquid d1-ultra: 942/1,456 (64.70%)**; median/p95 207/483 ms; known cost $0.02891 + ?. Superseded by the separately tested native version, not below cutoff.
- **Microsoft-Decision-1: 637/1,456 (43.75%)**; median/p95 284/790 ms; known cost $0.03001. Superseded by the separately tested native version, not below cutoff.
- **Liquid d1.2-ultra: 956/1,456 (65.66%)**; median/p95 270/983 ms; known cost $0.02893. Superseded by the separately tested native version, not below cutoff.
- **SubQ Snap 1.2: 927/1,456 (63.67%)**; median/p95 174/195 ms; known cost $0.03145. Superseded by the separately tested native version, not below cutoff.
- **Drex Max v1.1 · Nace native: 996/1,456 (68.41%)**; median/p95 345/490 ms; known cost $0.02355 + ?. Superseded by the separately tested native version, not below cutoff.
- Fastino GLiDE v2.3 BF16 scored 1,008/1,456 (69.23%). The active version choice is Fastino GLiDE 27B read-once BF16.
- Gemini Decision 1 · Nov 11 scored 798/1,456 (54.81%). The active version choice is Gemini Decision 2.
- Drex Max v1.2 scored 1,000/1,456 (68.68%). The active version choice is Drex Max v2.
- Jev 1.14 scored 786/1,456 (53.98%). The active version choice is Jev 1.16.
- Liquid d1.2 scored 805/1,456 (55.29%). The active version choice is Liquid d1.3.
- Cloudflare Clef scored 615/1,456 (42.24%). The active version choice is Cloudflare Clef 2.

- **REAX 1.3 · ensemble** scored **1,077/1,456 (73.97%)**. REAX 1.5 is the active successor.

## Historical v4 exploratory screens

These are unchanged historical samples with their original denominators, not v5 scores or classifications against its threshold. No stopped test was resumed.

- **Strike 1:** 57/100 correct; free-tier screen stopped after 100 requests. [Historical method and limits](results/releases/system1_v5_native_2026-12-17/STRIKE_SCREEN_NOTES.md).
- **Hanzo Kai 1.9:** 46/244 correct; the free daily cap was followed by a separate eight-hour plan window after credits were purchased. The user stopped the test. [Historical method and limits](results/releases/system1_v5_native_2026-12-17/KAI_CASE_NOTE.md).
- **THIS/THAT 1.2 and GLiNER2.5-Decide:** THIS/THAT: 32/100 correct. GLiNER: 4/14 usable answers, plus 6 input-length rejections in 20 attempts. [Historical method and limits](results/releases/system1_v5_native_2026-12-17/LOCAL_SCREEN_NOTES.md).
- **Hindsight and Lumma:** Hindsight: 29/100 correct. Lumma: 452/799 attempts correct, including an unavailable request. [Historical method and limits](results/releases/system1_v5_native_2026-12-17/NEW_LOCAL_SCREEN_NOTES.md).
- **GPT-6 Luna Decisions:** 82/181 correct on the separately attempted additions; historical baseline 758/1,342. The expansion stopped below its recorded 50% rule. [Historical method and limits](results/releases/system1_v5_native_2026-12-17/OPENAI_DECISIONS_NOTES.md).

## Selection, scope and limitations

The removed set was chosen using the exact recorded answers of the original 26-model v4 main graph, including four reasoning-disabled LLM references. This cohort-conditioned selection leaves the original cohort’s relative overall order unchanged and changes category weights unevenly. It is not an independent demonstration of general difficulty. Future configurations use the frozen 1,456 inputs and exact 45% threshold.

The quantitative category retains 60 questions selected for Fastino/D3 Artemis errors and 140 selected for an error by at least one of Fastino, Mammoth, GPT-6 Sol, D3 Ultra or Drex Max. Multiple selection models distribute that dependence without removing it. Public questions may appear in training data; these scores are not human IQ norms. The separate 120 companion diagnostics remain excluded.

The smaller bank reduces future requests by **701/2,157 (32.5%)**. Token charges need not fall by the same proportion. Costs and response times preserve differences in dates, routes, model settings, precision and hardware.

## Question origins and licenses

The retained bank has **1,236 questions from the project development bank, 20 MAIQ number sequences and 200 AQuA quantitative questions**. AQuA-RAT declares Apache-2.0 and contains crowdsourced admissions-style mathematics, not authenticated official GRE or SAT questions. MAIQ’s repository declares MIT, but original human-test item rights remain unestablished; inclusion retains that caveat. The development lineage does not fully establish individual authorship or possible external influences for every project-bank item. The project MIT license does not supersede third-party rights. The two noncommercial LogiQA items remain outside the bank. [Full source and license notices](results/releases/system1_v5_native_2026-12-17/SOURCE_AND_LICENSES.md).

## Download and reproducibility

Ranks in archived collection notes and release-time analysis files describe their original dated cohort. The main comparison uses the current cohort. Liquid’s dated analysis retains its November 17 cohort of 33 active models, and Nimble/SubQ retains its November 15 cohort of 34.

- [Answer-free provisional v5 questions](results/releases/system1_v5_native_2026-12-17/questions_1456.jsonl)
- [Question-level origin and license metadata](results/releases/system1_v5_native_2026-12-17/source_metadata_1456.jsonl)
- [Source and license notes](results/releases/system1_v5_native_2026-12-17/SOURCE_AND_LICENSES.md)
- [All model summaries](results/releases/system1_v5_native_2026-12-17/statistics.json)
- [All models by 43 categories](results/releases/system1_v5_native_2026-12-17/all_category_scores.csv)
- [Retained timing and status evidence](results/releases/system1_v5_native_2026-12-17/timing_evidence.csv.gz)
- [Retained cost evidence](results/releases/system1_v5_native_2026-12-17/cost_evidence.csv.gz)
- [Retained cost summaries](results/releases/system1_v5_native_2026-12-17/cost_statistics.json)
- [Category guide](results/releases/system1_v5_native_2026-12-17/category_guide.json)
- [701 removed question IDs and categories](results/releases/system1_v5_native_2026-12-17/removed_items.csv)
- [1,456 retained question IDs and categories](results/releases/system1_v5_native_2026-12-17/retained_items.csv)
- [Fixed selection cohort and subset provenance](results/releases/system1_v5_native_2026-12-17/selection_provenance.json)
- [Retained correctness and usability booleans](results/releases/system1_v5_native_2026-12-17/correctness_evidence.csv.gz)
- [Removed-item correctness and usability booleans](results/releases/system1_v5_native_2026-12-17/removed_correctness_evidence.csv.gz)
- [Historical no-answer recovery evidence](results/releases/system1_v5_native_2026-12-17/transport_recoveries.json)
- [Historical collection recovery evidence](results/releases/system1_v5_native_2026-12-17/model_collection_recoveries.json)
- [Historical context diagnostics](results/releases/system1_v5_native_2026-12-17/model_context_diagnostics.json)
- [Subset audit receipt](results/releases/system1_v5_native_2026-12-17/audit_receipt.json)
- [Release checksums](results/releases/system1_v5_native_2026-12-17/manifest.json)
- [Morph and REAX configuration, collection and billing notes](results/releases/system1_v5_native_2026-12-17/HOSTED_MODEL_NOTES.md)
- [Independent new-model audit summaries](results/releases/system1_v5_native_2026-12-17/hosted_model_audits.json)
- [New-model cost summaries](results/releases/system1_v5_native_2026-12-17/hosted_cost_summaries.json)
- [Full-bank REAX, Terra, Fastino and Morph comparisons](results/releases/system1_v5_native_2026-12-17/new_model_comparison.json)
- [REAX ensemble accuracy, speed and cost trade-off](results/releases/system1_v5_native_2026-12-17/REAX_TERRA_COMPARISON.md)
- [Native EUR charges and separately estimated USD conversion](results/releases/system1_v5_native_2026-12-17/native_currency_cost_evidence.csv.gz)
- [Captured ECB rate receipt](results/releases/system1_v5_native_2026-12-17/fx_receipt.json)
- [Captured ECB exchange-rate XML](results/releases/system1_v5_native_2026-12-17/ecb_eurofxref_2026-11-09.xml)
- [Frozen initial v5 audit receipt](results/releases/system1_v5_native_2026-12-17/baseline_v5_audit_receipt.json)
- [Drex native version, replacement and collection notes](results/releases/system1_v5_native_2026-12-17/DREX_VERSION_NOTES.md)
- [Drex old/new paired comparison and replacement decision](results/releases/system1_v5_native_2026-12-17/drex_comparison.json)
- [Drex first-primary audit](results/releases/system1_v5_native_2026-12-17/drex_model_audit.json)
- [Drex per-primary input usage and retained raw output counters](results/releases/system1_v5_native_2026-12-17/drex_usage_evidence.csv.gz)
- [Drex raw output-counter interpretation](results/releases/system1_v5_native_2026-12-17/drex_counter_policy.json)
- [Drex version and provider provenance](results/releases/system1_v5_native_2026-12-17/drex_version_provenance.json)
- [Drex concurrency and rate-limit collection phases](results/releases/system1_v5_native_2026-12-17/drex_transport_phases.json)
- [Frozen preceding hosted-release audit receipt](results/releases/system1_v5_native_2026-12-17/parent_hosted_audit_receipt.json)
- [SingVL distributed deployment and collection notes](results/releases/system1_v5_native_2026-12-17/SINGVL_DISTRIBUTED_NOTES.md)
- [User-reported hardware and captured serving configuration](results/releases/system1_v5_native_2026-12-17/singvl_hardware.json)
- [Independent SingVL first-primary audit](results/releases/system1_v5_native_2026-12-17/singvl_model_audit.json)
- [Per-primary native usage and source hashes](results/releases/system1_v5_native_2026-12-17/singvl_usage_evidence.csv.gz)
- [Historical SingVL release-time category analysis](results/releases/system1_v5_native_2026-12-17/singvl_analysis.json)
- [Previous Drex-release audit receipt](results/releases/system1_v5_native_2026-12-17/parent_drex_audit_receipt.json)
- [D3 Flash configuration and neutral collection record](results/releases/system1_v5_native_2026-12-17/D3_FLASH_NOTES.md)
- [D3 user-reported deployment and serving configuration](results/releases/system1_v5_native_2026-12-17/d3_flash_hardware.json)
- [Independent D3 first-primary audit](results/releases/system1_v5_native_2026-12-17/d3_flash_model_audit.json)
- [D3 native usage and retained missing telemetry](results/releases/system1_v5_native_2026-12-17/d3_flash_usage_evidence.csv.gz)
- [D3 request pacing and retained timeout evidence](results/releases/system1_v5_native_2026-12-17/d3_flash_transport_phases.json)
- [Historical D3 release-time category and paired analysis](results/releases/system1_v5_native_2026-12-17/d3_flash_analysis.json)
- [D3 against every preceding model by category](results/releases/system1_v5_native_2026-12-17/d3_flash_category_comparison.csv)
- [Frozen preceding SingVL audit receipt](results/releases/system1_v5_native_2026-12-17/parent_singvl_audit_receipt.json)
- [Gemini native configuration and collection notes](results/releases/system1_v5_native_2026-12-17/GEMINI_DECISION1_NOTES.md)
- [Independent Gemini first-primary audit](results/releases/system1_v5_native_2026-12-17/gemini_decision1_model_audit.json)
- [Gemini per-primary usage, declared snapshot and API-reported USD](results/releases/system1_v5_native_2026-12-17/gemini_decision1_usage_evidence.csv.gz)
- [Gemini release-time categories and paired comparisons](results/releases/system1_v5_native_2026-12-17/gemini_decision1_analysis.json)
- [Gemini against all 37 preceding models by category](results/releases/system1_v5_native_2026-12-17/gemini_decision1_category_comparison.csv)
- [Frozen preceding D3 audit receipt](results/releases/system1_v5_native_2026-12-17/parent_d3_flash_audit_receipt.json)
- [Nimble/SubQ versions, measured tradeoffs and billing limits](results/releases/system1_v5_native_2026-12-17/NIMBLE_SUBQ_NOTES.md)
- [Two first-primary audits](results/releases/system1_v5_native_2026-12-17/nimble_subq_model_audits.json)
- [Native usage, hashes and complete captured-tariff estimates](results/releases/system1_v5_native_2026-12-17/nimble_subq_usage_evidence.csv.gz)
- [All43categories/current34-model competition ranks and leader comparisons](results/releases/system1_v5_native_2026-12-17/nimble_subq_analysis.json)
- [Old/new counts and current-cohort category ranks](results/releases/system1_v5_native_2026-12-17/nimble_subq_category_comparison.csv)
- [Nimble paired version comparison](results/releases/system1_v5_native_2026-12-17/nimble_version_comparison.json)
- [SubQ regression and equal-estimate comparison](results/releases/system1_v5_native_2026-12-17/subq_version_comparison.json)
- [Nimble measured category pattern](results/releases/system1_v5_native_2026-12-17/nimble_v41_max_STRENGTHS_WEAKNESSES.md)
- [SubQ measured category pattern](results/releases/system1_v5_native_2026-12-17/subq_snap12_STRENGTHS_WEAKNESSES.md)
- [Nimble against all42 preceding configurations](results/releases/system1_v5_native_2026-12-17/nimble_v41_max_paired_comparison_all42.json)
- [SubQ against all42 preceding configurations](results/releases/system1_v5_native_2026-12-17/subq_snap12_paired_comparison_all42.json)
- [Frozen predecessor manifest](results/releases/system1_v5_native_2026-12-17/parent_asus_manifest.json)
- [Perplexity/HeyGen configuration, version replacement and cost qualifications](results/releases/system1_v5_native_2026-12-17/HOSTED_REFRESH_NOTES.md)
- [Four native hosted first-primary audits](results/releases/system1_v5_native_2026-12-17/hosted_refresh_model_audits.json)
- [Four native hosted usage and cost records](results/releases/system1_v5_native_2026-12-17/hosted_refresh_usage_evidence.csv.gz)
- [Historical November13 release-time category and paired analyses](results/releases/system1_v5_native_2026-12-17/hosted_refresh_analysis.json)
- [Four models against every other measured configuration by category](results/releases/system1_v5_native_2026-12-17/hosted_refresh_category_comparison.csv)
- [Perplexity native version replacement decision](results/releases/system1_v5_native_2026-12-17/pplx_version_comparison.json)
- [Frozen preceding Gemini-release audit receipt](results/releases/system1_v5_native_2026-12-17/parent_gemini_audit_receipt.json)
- [November 22 model audits](results/releases/system1_v5_native_2026-12-17/nov22_model_audits.json)
- [November 22 per-item usage and route evidence](results/releases/system1_v5_native_2026-12-17/nov22_usage_evidence.csv.gz)
- [November 22 matched model outcomes](results/releases/system1_v5_native_2026-12-17/nov22_paired_comparisons.json)
- [Frozen November 17 manifest](results/releases/system1_v5_native_2026-12-17/parent_liquid12_manifest.json)
- [Local configurations, coverage and measurement scope](results/releases/system1_v5_native_2026-12-17/t_decision_model_audits.json)
- [Matched first 50, full-bank and category comparisons](results/releases/system1_v5_native_2026-12-17/t_decision_paired_comparisons.json)
- [9B full-bank usage and source hashes](results/releases/system1_v5_native_2026-12-17/t_decision_usage_evidence.csv.gz)
- [2B and 4B screen timings](results/releases/system1_v5_native_2026-12-17/t_decision_screen_timing.csv.gz)
- [2B and 4B unmetered cost evidence](results/releases/system1_v5_native_2026-12-17/t_decision_screen_cost.csv.gz)
- [2B and 4B correctness and usability flags](results/releases/system1_v5_native_2026-12-17/t_decision_screen_correctness.csv.gz)
- [2B and 4B native usage and source hashes](results/releases/system1_v5_native_2026-12-17/t_decision_screen_usage.csv.gz)
- [Preserved December 11 hosted release manifest](results/releases/system1_v5_native_2026-12-17/parent_dec11_hosted_manifest.json)
- [Preserved December 11 hosted audit receipt](results/releases/system1_v5_native_2026-12-17/parent_dec11_hosted_audit_receipt.json)
- [December 11 hosted model audits and cost notes](results/releases/system1_v5_native_2026-12-17/dec11_model_audits.json)
- [December 11 hosted per-item native usage and source hashes](results/releases/system1_v5_native_2026-12-17/dec11_usage_evidence.csv.gz)
- [December 11 hosted matched model and category outcomes](results/releases/system1_v5_native_2026-12-17/dec11_paired_comparisons.json)
- [December 11 hosted calibration metrics on jointly usable inputs](results/releases/system1_v5_native_2026-12-17/dec11_calibration_diagnostics.json)
- [Preserved December 3 release manifest](results/releases/system1_v5_native_2026-12-17/parent_dec3_manifest.json)
- [Preserved December 3 audit receipt](results/releases/system1_v5_native_2026-12-17/parent_dec3_audit_receipt.json)
- [December 3 screen summaries and matched comparisons](results/releases/system1_v5_native_2026-12-17/dec3_screen_summary.json)
- [December 3 per-item screen evidence](results/releases/system1_v5_native_2026-12-17/dec3_screen_evidence.csv.gz)
- [December 3 full-bank model audit](results/releases/system1_v5_native_2026-12-17/dec3_model_audits.json)
- [December 3 per-item full-bank usage evidence](results/releases/system1_v5_native_2026-12-17/dec3_usage_evidence.csv.gz)
- [December 3 full-bank paired comparisons](results/releases/system1_v5_native_2026-12-17/dec3_paired_comparisons.json)
- [Preserved November 22 release manifest](results/releases/system1_v5_native_2026-12-17/parent_nov22_manifest.json)
- [Preserved November 22 audit receipt](results/releases/system1_v5_native_2026-12-17/parent_nov22_audit_receipt.json)
- [Liquid version tradeoffs and collection limits](results/releases/system1_v5_native_2026-12-17/LIQUID12_NOTES.md)
- [Two native first-primary audits](results/releases/system1_v5_native_2026-12-17/liquid12_model_audits.json)
- [Native usage, reported USD and source hashes](results/releases/system1_v5_native_2026-12-17/liquid12_usage_evidence.csv.gz)
- [All43categories and current33-model ranks](results/releases/system1_v5_native_2026-12-17/liquid12_current_analysis.json)
- [Pair and predecessor matched outcomes](results/releases/system1_v5_native_2026-12-17/liquid12_pair_version_comparison.json)
- [Frozen preceding dated manifest](results/releases/system1_v5_native_2026-12-17/parent_nimble_subq_manifest.json)
- [Liquid d1.2-ultra historical collection analysis: FINAL_ANALYSIS.json](results/releases/system1_v5_native_2026-12-17/liquid12_ultra_FINAL_ANALYSIS.json)
- [Liquid d1.2-ultra historical collection analysis: STRENGTHS_WEAKNESSES.json](results/releases/system1_v5_native_2026-12-17/liquid12_ultra_STRENGTHS_WEAKNESSES.json)
- [Liquid d1.2-ultra historical collection analysis: paired_comparison_all44.json](results/releases/system1_v5_native_2026-12-17/liquid12_ultra_paired_comparison_all44.json)
- [Liquid d1.2-ultra historical collection analysis: category_comparison_all44.csv](results/releases/system1_v5_native_2026-12-17/liquid12_ultra_category_comparison_all44.csv)
- [Liquid d1.2 historical collection analysis: FINAL_ANALYSIS.json](results/releases/system1_v5_native_2026-12-17/liquid12_FINAL_ANALYSIS.json)
- [Liquid d1.2 historical collection analysis: STRENGTHS_WEAKNESSES.json](results/releases/system1_v5_native_2026-12-17/liquid12_STRENGTHS_WEAKNESSES.json)
- [Liquid d1.2 historical collection analysis: paired_comparison_all44.json](results/releases/system1_v5_native_2026-12-17/liquid12_paired_comparison_all44.json)
- [Liquid d1.2 historical collection analysis: category_comparison_all44.csv](results/releases/system1_v5_native_2026-12-17/liquid12_category_comparison_all44.csv)

The [scripts/](scripts/README.md) support offline validation without credentials. The [preceding hosted v5 report](https://github.com/etsabary/system-1-decision-benchmark/blob/main/results/releases/system1_v5_hosted_2026-11-09/report.html), [initial v5 report](https://github.com/etsabary/system-1-decision-benchmark/blob/main/results/releases/system1_v5_provisional_2026-11-09/report.html), [full v4 report](https://github.com/etsabary/system-1-decision-benchmark/blob/main/results/releases/system1_v4_openai_2026-11-06/report.html), [v3](https://github.com/etsabary/system-1-decision-benchmark/blob/main/results/releases/system1_v3_presentation_2026-11-01/report.html) and [v2](https://github.com/etsabary/system-1-decision-benchmark/blob/main/results/releases/system1_v2_presentation_2026-11-01/report.html) remain unchanged. Model-selected choices and the gold scoring key remain private.

```sh
python3 scripts/publish_system1_v5_raven_partial_2026_12_17.py verify results/releases/system1_v5_raven_partial_2026-12-17 results/releases/system1_v5_native_2026-12-17
python3 scripts/validate_system1_v5_mobius_2026_12_30.py results/releases/system1_v5_mobius_2026-12-30 results/releases/system1_v5_koa_2026-12-26 --mirror docs/v5 --repo .
python3 scripts/validate_october21_release.py
```
