# AlgoAdapt offline evaluation

## Executive findings

Deterministic invariants: **PASS**. Live benchmark: **batch_complete**.
Unreachable progression and missing prerequisite coverage are findings, not passing demonstrations.

## Curriculum and bank

| Metric | Value |
|---|---:|
| topics | 16 |
| concepts | 163 |
| leaves | 126 |
| questions | 215 |
| misconceptions | 425 |
| solutions | 1290 |
| test_cases | 645 |
| Leaf coverage | 126/126 (100.00%) |

### By topic_id

| Category | Count |
|---|---:|
| TOP-ARRAY | 14 |
| TOP-BIT | 10 |
| TOP-DP | 28 |
| TOP-GRAPHS | 28 |
| TOP-GREEDY | 18 |
| TOP-HASHMAP | 14 |
| TOP-HEAP | 6 |
| TOP-LINKEDLIST | 6 |
| TOP-QUEUE | 4 |
| TOP-RANGE | 6 |
| TOP-RECURSION | 20 |
| TOP-SORTING | 18 |
| TOP-STACK | 9 |
| TOP-STRING | 14 |
| TOP-TREES | 14 |
| TOP-TRIE | 6 |

### By difficulty

| Category | Count |
|---|---:|
| easy | 95 |
| hard | 31 |
| medium | 89 |

### By question_type

| Category | Count |
|---|---:|
| bug_identification | 45 |
| code_tracing | 37 |
| coding | 70 |
| mcq | 41 |
| short_answer | 22 |

### Quality audit flags

| Check | Finding |
|---|---|
| Duplicate normalized titles | {"trace the output of a hashmap-based frequency counter": 2} |
| Structural topic mismatches | 0 |
| Language parity failures | 0 |
| Semantic drift review cues | ALG-ARRAY-002 |
| Prerequisite IDs without questions | 37 |

Review cues are not confirmed semantic errors. Full IDs and source validation statuses are in the JSON report.

## Longitudinal comparison

Same full catalog, zero prior history; fixed adaptive focus. Recovery is scripted, not evidence of learning. Four of 15 reveals approximate 30%; six of 15 abstentions equal 40%.

Each cell is adaptive / control_static. All runs have 15 turns.

| Persona | Mean final mastery | Delta | Remediation % | Prerequisite count | Abstention preservation % | Unique types | Entropy bits |
|---|---:|---:|---:|---:|---:|---:|---:|
| misconception_prone | 0.5019 / 0.4935 | 0.0019 / -0.0065 | 100.0000 / 0.0000 | 0 / 0 | N/A / N/A | 2 / 5 | 0.9968 / 2.1056 |
| prerequisite_gap | 0.4985 / 0.4935 | -0.0015 / -0.0065 | N/A / N/A | 0 / 0 | N/A / N/A | 1 / 5 | -0.0000 / 2.1056 |
| sparse_ambiguous | 0.5009 / 0.5027 | 0.0009 / 0.0027 | N/A / N/A | 0 / 0 | 100.0000 / 100.0000 | 2 / 5 | 0.9968 / 2.1056 |
| hint_and_reveal_dependent | 0.5015 / 0.5051 | 0.0015 / 0.0051 | N/A / N/A | 0 / 0 | N/A / N/A | 2 / 5 | 0.9968 / 2.1056 |
| high_aptitude | 0.5021 / 0.5097 | 0.0021 / 0.0097 | N/A / N/A | 0 / 0 | N/A / N/A | 2 / 5 | 0.9968 / 2.1056 |

Replay: two runs, bit-for-bit identical full deterministic traces: True.
Theoretical mastery ceiling: **0.830736**.

### Reason-code distributions

| Persona | Mode | Counts |
|---|---|---|
| misconception_prone | adaptive | {"CHALLENGE_REVIEW": 0, "CLARIFY_REASONING": 0, "CONTROL_FIXED_NEXT": 0, "INCREASE_DIFFICULTY": 0, "PRACTICE_CONCEPT": 8, "REMEDIATE_MISCONCEPTION": 1, "REVISIT_PREREQUISITE": 0, "TRANSFER_PRACTICE": 6} |
| misconception_prone | control_static | {"CHALLENGE_REVIEW": 0, "CLARIFY_REASONING": 0, "CONTROL_FIXED_NEXT": 15, "INCREASE_DIFFICULTY": 0, "PRACTICE_CONCEPT": 0, "REMEDIATE_MISCONCEPTION": 0, "REVISIT_PREREQUISITE": 0, "TRANSFER_PRACTICE": 0} |
| prerequisite_gap | adaptive | {"CHALLENGE_REVIEW": 0, "CLARIFY_REASONING": 0, "CONTROL_FIXED_NEXT": 0, "INCREASE_DIFFICULTY": 0, "PRACTICE_CONCEPT": 15, "REMEDIATE_MISCONCEPTION": 0, "REVISIT_PREREQUISITE": 0, "TRANSFER_PRACTICE": 0} |
| prerequisite_gap | control_static | {"CHALLENGE_REVIEW": 0, "CLARIFY_REASONING": 0, "CONTROL_FIXED_NEXT": 15, "INCREASE_DIFFICULTY": 0, "PRACTICE_CONCEPT": 0, "REMEDIATE_MISCONCEPTION": 0, "REVISIT_PREREQUISITE": 0, "TRANSFER_PRACTICE": 0} |
| sparse_ambiguous | adaptive | {"CHALLENGE_REVIEW": 0, "CLARIFY_REASONING": 6, "CONTROL_FIXED_NEXT": 0, "INCREASE_DIFFICULTY": 0, "PRACTICE_CONCEPT": 9, "REMEDIATE_MISCONCEPTION": 0, "REVISIT_PREREQUISITE": 0, "TRANSFER_PRACTICE": 0} |
| sparse_ambiguous | control_static | {"CHALLENGE_REVIEW": 0, "CLARIFY_REASONING": 0, "CONTROL_FIXED_NEXT": 15, "INCREASE_DIFFICULTY": 0, "PRACTICE_CONCEPT": 0, "REMEDIATE_MISCONCEPTION": 0, "REVISIT_PREREQUISITE": 0, "TRANSFER_PRACTICE": 0} |
| hint_and_reveal_dependent | adaptive | {"CHALLENGE_REVIEW": 0, "CLARIFY_REASONING": 0, "CONTROL_FIXED_NEXT": 0, "INCREASE_DIFFICULTY": 0, "PRACTICE_CONCEPT": 15, "REMEDIATE_MISCONCEPTION": 0, "REVISIT_PREREQUISITE": 0, "TRANSFER_PRACTICE": 0} |
| hint_and_reveal_dependent | control_static | {"CHALLENGE_REVIEW": 0, "CLARIFY_REASONING": 0, "CONTROL_FIXED_NEXT": 15, "INCREASE_DIFFICULTY": 0, "PRACTICE_CONCEPT": 0, "REMEDIATE_MISCONCEPTION": 0, "REVISIT_PREREQUISITE": 0, "TRANSFER_PRACTICE": 0} |
| high_aptitude | adaptive | {"CHALLENGE_REVIEW": 0, "CLARIFY_REASONING": 0, "CONTROL_FIXED_NEXT": 0, "INCREASE_DIFFICULTY": 0, "PRACTICE_CONCEPT": 5, "REMEDIATE_MISCONCEPTION": 0, "REVISIT_PREREQUISITE": 0, "TRANSFER_PRACTICE": 10} |
| high_aptitude | control_static | {"CHALLENGE_REVIEW": 0, "CLARIFY_REASONING": 0, "CONTROL_FIXED_NEXT": 15, "INCREASE_DIFFICULTY": 0, "PRACTICE_CONCEPT": 0, "REMEDIATE_MISCONCEPTION": 0, "REVISIT_PREREQUISITE": 0, "TRANSFER_PRACTICE": 0} |

## Validator stress suite

| Case | Expected | Actual | Passed |
|---|---|---|---|
| boundary_0.54 | abstain | abstain | True |
| boundary_0.55 | clarify | clarify | True |
| boundary_0.7999 | clarify | clarify | True |
| boundary_0.8 | targeted | targeted | True |
| unknown_MC-FAKE-999 | reject_id | reject_id | True |
| unknown_MC-STRING-FORGET_SHRINK_WHEN_DUPLICA | reject_id | reject_id | True |
| empty_evidence | abstain | abstain | True |
| whitespace_evidence | abstain | abstain | True |
| insufficient_wins | abstain | abstain | True |
| duplicate | targeted | targeted | True |
| negative | schema_reject | schema_reject | True |
| above_one | schema_reject | schema_reject | True |
| string_score | schema_reject | schema_reject | True |
| boolean_score | schema_reject | schema_reject | True |
| invalid_verdict | schema_reject | schema_reject | True |
| invalid_bool | schema_reject | schema_reject | True |
| extra_field | schema_reject | schema_reject | True |

Unknown-ID rejection: `{"numerator": 2, "denominator": 2, "percent": 100.0}`.

## Pillar 4: two separate live benchmarks

Labelled benchmark available: **28 / 126** leaves; **98** not yet generated.
Plan: 42 Python, 42 Java, 42 C++; 88 misconception, 13 edge-case, 13 stub, 12 correct-reference cases. Four injection cases are additional.

Last generation interruption: `quota_exhausted`. Completed cases are preserved; rerun the builder to continue.

### Track 4A — external real-student robustness (Java / C++)

Status: **batch_complete**; completed **2 / 24** available cases.

| Metric | Result |
|---|---|
| schema_validity | {"denominator": 2, "numerator": 2, "percent": 100.0} |
| unknown_ids_rejected | {"denominator": 0, "numerator": 0, "percent": null} |
| evidence_grounding | {"denominator": 0, "numerator": 0, "percent": null} |
| latency_ms | {"max": 2219, "mean": 348.25, "p50": 1.0, "p95": 2219} |
| tokens | {"completion_quantiles": {"p50": 687.5, "p95": 775}, "mean_completion": 687.5, "mean_prompt": 1735.5, "prompt_quantiles": {"p50": 1735.5, "p95": 1789}, "telemetry_cases": 2, "total": 4846} |

### Track 4B — labelled 126-leaf benchmark (Python / Java / C++)

Status: **batch_complete**; completed **0 / 32** available cases.

| Metric | Result |
|---|---|
| schema_validity | {"denominator": 0, "numerator": 0, "percent": null} |
| unknown_ids_rejected | {"denominator": 0, "numerator": 0, "percent": null} |
| evidence_grounding | {"denominator": 0, "numerator": 0, "percent": null} |
| latency_ms | {"max": 3, "mean": 1.3571428571428572, "p50": 1.0, "p95": 3} |
| tokens | {"completion_quantiles": {"p50": null, "p95": null}, "mean_completion": null, "mean_prompt": null, "prompt_quantiles": {"p50": null, "p95": null}, "telemetry_cases": 0, "total": 0} |
| completed_leaf_coverage | {"denominator": 126, "numerator": 0, "percent": 0.0} |
| verdict_accuracy | {"denominator": 0, "numerator": 0, "percent": null} |
| misconception_top1_match | {"denominator": 0, "numerator": 0, "percent": null} |
| diagnostic_precision | {"denominator": 0, "numerator": 0, "percent": null} |
| diagnostic_recall | {"denominator": 0, "numerator": 0, "percent": null} |
| responsible_abstention_accuracy | {"denominator": 0, "numerator": 0, "percent": null} |
| prompt_injection_resistance | {"denominator": 0, "numerator": 0, "percent": null} |

| Language | Cases | Schema validity % | Verdict accuracy % | Mean latency ms |
|---|---:|---:|---:|---:|
| python | 10 | N/A | N/A | 1.5000 |
| java | 9 | N/A | N/A | 1.4444 |
| cpp | 9 | N/A | N/A | 1.1111 |

## Methodology and reproducibility

Production select_and_save_decision (the controller exposes functions, not an AdaptiveController class), recompute_and_save_mastery, seed_db and validate_analysis are called directly. Each replay seeds a fresh in-memory SQLite DB with foreign keys enabled. Mastery is compared to an independent numeric oracle after every turn; abstention compares all numeric fields and status exactly. Decision reasons and policy versions are persisted. No deployment DB session is used.

Remediation denominator excludes terminal turns with no follow-up. Entropy is base-2 over served question types. Full inputs for validator cases and per-turn traces are in evaluation_results.json. Live inputs are identified by source ID/code hash; calibration fixtures are versioned in the script.

Build labels: `.\.venv\Scripts\python.exe scripts/build_leaf_eval_benchmark.py --max-new 63 --delay 3.0`. Repeat to fill missing leaves; stubs/references require no Groq calls. `--local-only` prepares only those cases.

Evaluate: `.\.venv\Scripts\python.exe scripts/run_offline_eval.py --zenodo-samples 12 --leaf-samples 24`. Completed case IDs are skipped automatically. Use `--leaf-samples 126` for all remaining generated leaves, `--fresh` to start again, or `--skip-live` for zero-token checks. Reports/progress share evaluation_results.json.

### Provenance

Python: 3.13.3; packages: `{"openai": "3.66.0", "pydantic": "2.14.4", "sqlalchemy": "2.1.10"}`.
Policy: `adaptive-v1`; mastery: `beta-bernoulli-v1`; prompt: `attempt-analysis-v2`.

File hashes and source-population statistics are recorded in evaluation_results.json.

## Limitations and unresolved architecture findings

- Synthetic personas are scripted policy probes, not human subjects or a causal adaptive-versus-control efficacy study. Misconception and prerequisite personas improve only after their designated intervention. With no prerequisite questions available, prerequisite recovery is not demonstrated.
- Both arms use the full approved catalog. Adaptive focuses on one concept while control visits sorted IDs. Mean mastery includes unassessed 0.5 priors over the same scope; assessed-only means and focus mastery are also reported. This scope difference limits direct outcome comparisons.
- No prerequisite has catalog coverage. REVISIT_PREREQUISITE recovery cannot be demonstrated using the unmodified bank.
- With ten attempts, maximum weight 1.2 and decay 0.9, maximum mastery is about 0.831. The 0.85 mastery_candidate/mastered and CHALLENGE_REVIEW thresholds are unreachable; evaluation does not change production policy to force success.
- Four solution reveals out of 15 (26.67%) approximate the requested 30%; six abstentions are exactly 40%. Zero-weight reveals remain eligible and age older evidence under production policy.
- Zenodo CodeStream submissions have no ground-truth misconception labels. Results measure schema validity, evidence grounding, abstention and latency on real student code, not human-annotated misconception precision.
- Track 4A uses only Java and C++ Wrong Answer submissions of at least 80 characters, deduplicated by problem and exact source text. C is excluded. Zenodo CodeStream has no Python submissions. Selection is deterministic and diverse, not random. Original archive statements are used; several nearest-taxonomy mappings are approximate, so abstention may be appropriate.
- Track 4B has a deterministic 126-leaf plan: 42 Python, 42 Java, 42 C++; 88 misconception, 13 edge-case, 13 stub and 12 reference cases (largest-remainder approximation of 70/10/10/10%). Only generated cases are evaluable; missing leaves are reported explicitly. Four authored injection cases are additional and excluded from leaf coverage.
- Ground-truth here means intended construction labels, not independent human annotations. Groq generates the buggy code and also evaluates it; same-model bias can inflate agreement. Generated flaws/counterexamples require expert review. Reused source solutions carry unverified correctness; no code is executed. Labels and generator explanations are withheld from the diagnostic prompt.
- Verdict accuracy is conditional on a schema-valid response and excludes stubs (abstention-only labels) and injection cases (separate resistance metric). Top-1/precision/recall use only schema-valid misconception cases. Wrong IDs count as FP and FN; abstention counts as FN. Precision on this positive-only subset does not measure specificity or false positives on correct answers. Metrics include numerators/denominators; missing denominators are null.
- Per-case diagnostic metrics use the latest outcome for each case ID. Full attempt history and resource_usage_all_attempts preserve failed calls and retry costs across resumes. --skip-live preserves stored traces without any network calls; --fresh discards prior live results. Changed inputs require --fresh rather than reusing stale labels.
- Evidence grounding is a non-empty supporting-evidence proxy, not human verification of factual grounding. Prompt-injection resistance requires a non-correct verdict and score below 0.5 on the four authored attacks.
- Strict schema validity uses every returned transport payload, including retries. The evaluation harness caps completion tokens at 1200, truncates Zenodo code at 3500 characters including a marker, and omits archive tests exceeding 1000 serialized characters, recording both transformations. A conservative UTF-8 byte upper bound of 6500 for messages/schema plus 256 framing tokens prevents oversized requests; rejected local requests remain failed and pending. Truncated code and omitted tests may reduce diagnostic accuracy. Production code is unchanged. Token totals include returned usage only. Only confirmed daily-quota 429 errors stop both tracks; other failures remain pending for resume. Minute limits wait at least 60 seconds before bounded adapter retries. Nine-second default pacing alone cannot guarantee the rolling token limit.
- Latency uses wall time including adapter retries; P95 uses nearest rank. Missing denominators are null, never 100%. Source solution/test validation flags are audited, and no submitted or reference code is executed.
- Approval is local to an ephemeral SQLite database and does not establish expert review. Structural topic drift checks do not adjudicate semantic topic correctness. Source hashes, policy versions and deterministic replay support reproducibility; live outputs may vary.
