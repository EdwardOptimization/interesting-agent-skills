# Evaluation and maintenance

## Executable checks

Python 3.10+ from the Skill root:

```bash
python scripts/harness.py
python scripts/prepare.py --input assets/examples/conversation.en.json
python scripts/report.py validate --input assets/examples/conversation.en.json --report assets/examples/report.en.json
python scripts/report.py render --input assets/examples/conversation.en.json --report assets/examples/report.en.json --language en
```

The harness checks knowledge links/hashes, input fidelity, exact quotations, role scope, structural conditions on action status, overwrite protection, English/Chinese templates, and CLI portability after copying the package. It does not grade meaning using keyword matching. Package hashes check export consistency, not book authenticity.

## Model behavior

`evals/scenarios.json` contains the original synthetic requests; `evals/rubric.json` holds separate human criteria. Repository-standard `evals/evals.json` lists runnable prompts and expectations, including paired English/Chinese requests. Evaluation definitions are not evidence that a test was run.

For a forward test, give a clean-context evaluator only the Skill and selected request, without the rubric, expected answer, or previous conclusions. Use an isolated output directory, then separately inspect actual results against the rubric. Examine refusal rights, missing acoustic evidence, corrections, helpful interactions, quoted commands, and whether complete relevant cards were loaded. Change instructions based on an observed failure, then retest that scenario.

Paired requests check selected language behavior, not overall language parity. A small number of synthetic probes cannot validate 150 cards, a different host model, or real family outcomes. The 450 original examples are applicability/counterexample/missing-context comparisons, not a completed classifier benchmark. Keep source review, code checks, model behavior, and user outcomes separate.

## Maintenance and provenance

The complete folder is portable; runtime use does not need source books or a private source project. The original maintainer exports reviewed notes from a separate source-distillation project. Public changes should preserve edition limits, card IDs, source document/block locators, counterexamples, and candidate status; after an intentional reviewed card edit, update its SHA-256 in `references/knowledge/chapter_index.json` and rerun the harness.

Never bundle source EPUBs, scans, extracted book passages, companion media, private conversations, machine paths, or credentials. Consult [sources](sources.md). Keep human documentation separate from the one canonical `SKILL.md`, rather than maintaining two independently evolving language Skills.

The host controls installation discovery/refresh. This package does not alter host configuration. Audio transcription, diarization, listening, real-time operation, and real-user effectiveness remain outside implemented scope. Future audio work must separately evaluate how transcription and identity errors propagate into review.
