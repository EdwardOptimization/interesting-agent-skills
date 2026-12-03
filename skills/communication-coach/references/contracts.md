# Input, output, and capability contracts

## Current capability

Python 3.10+, standard library only. Scripts make no network requests, do not listen, transcribe, identify voices, or automatically decide whether communication is problematic. A host model reads the cards and performs contextual review; scripts handle deterministic structure and references.

`python scripts/knowledge.py capabilities` lists the boundary. Raw audio returns `raw_audio_not_supported`; never substitute guessed or empty transcription for success. If a host offers transcription separately, check the actual interface, data handling, and existing task authorization. This package does not automatically upload recordings, download models, invoke paid services, or begin monitoring.

Local scripts do not mean a local model: text passed to a model enters the current conversation. No retention service, family dossier, or ongoing listening is implemented. Existing recording authorization and platform data settings are not established by this package.

## Input

UTF-8 TXT, MD, and JSON, optionally with a BOM. TXT/MD stays one unlabelled segment; line breaks and colons do not prove speaker turns. A caller may mark known transcript turns but must not invent identities.

Minimal JSON: `{"segments":[{"text":"Original wording"}]}`. A direct segment array is also accepted. Complete synthetic examples are in `assets/examples/conversation.json` and `conversation.en.json`.

| Segment field | Contract |
| --- | --- |
| `id` | Optional; S001 etc. is generated. Supplied IDs are unique and match `[A-Za-z][A-Za-z0-9_-]{0,63}`. |
| `speaker` | Supplied label or null, never a voice-identity claim. |
| `text` | Nonempty string; original characters are preserved. |
| `start_ms`, `end_ms` | Both supplied or both absent; nonnegative integer milliseconds, end ≥ start. Overlap is allowed as an annotation, not classified as interruption. |

Optional top-level fields: `conversation_id`, `scope`, `target_speaker`, `goal`. `scope` is `self` or `conversation`. Self review requires a known target label; overall review has no target. Without scope, a supplied target implies self, otherwise conversation. The goal may be empty.

```bash
python scripts/prepare.py --input conversation.json --scope self --target-speaker A --output normalized.json
```

Output adds `schema_version: "1.0"`, `source`, `available_evidence`, and `stats`. Derived metadata is recomputed; supplied times do not establish listening evidence, and `source.audio_reviewed` is always false. Without a conversation ID, one is generated from the segment content. This is an identifier, not anonymization. Existing files are protected unless `--overwrite` is explicitly set.

## Model-authored report

Ordinary chat need not create files. For a verifiable artifact, the model authors JSON before running validation. See synthetic `assets/examples/report.json` or `report.en.json`; these demonstrate format, not an analysis algorithm.

The top level contains exactly `schema_version`, `conversation_id`, `scope`, `findings`, `limits`, `actions`. The first three match the input. Findings default to a maximum of three; adjust `--max-findings` for a longer requested review. Findings and actions may be empty. Limits describe relevant evidence constraints.

| Finding field | Contract |
| --- | --- |
| `id` | Unique ASCII ID, e.g. F1. |
| `kind` | `opportunity`, `helpful`, or `uncertain`. |
| `focus_speaker` | Known label or null; self mode uses the target label. |
| `evidence` | Nonempty list of objects containing only `segment_id` and `quote`; quote is an exact substring of that segment. |
| `observation` | Specific observation; an existing quote does not prove the observation correct. |
| `interpretation` | Correctable interpretation or null. |
| `needs_confirmation` | List of missing-context questions; nonempty for uncertain findings. |
| `rule_ids` | IDs of read and applicable cards; may be empty for direct observations. |
| `options` | Optional expressions or practices; an empty list is valid. |

Actions contain exactly `text`, `actor`, `status`, `evidence`. Status is `suggested`, `accepted`, `declined`, or `undecided`. Acceptance requires a known actor and at least one exact quote from that actor; other statuses may have no quote. Self review cannot assign another speaker's commitments.

**A matching quote does not prove consent.** “I did not agree” passes substring checking too. The model must judge meaning, conditions, irony, withdrawal, and scope. Without explicit acceptance, keep an action suggested or undecided. Later confirmation may be added as separately attributed material, never inserted as a fabricated original turn.

```bash
python scripts/report.py validate --input normalized.json --report report.json
python scripts/report.py render --input normalized.json --report report.json --language en --output review.md
```

`--language en` and `--language zh-CN` select fixed Markdown text. Default is zh-CN for compatibility. Author analysis fields in the chosen report language; the renderer does not translate them or evidence. Original quotations always remain in their supplied language; see [language handling](language.md).

Structure/reference errors return nonzero status and error JSON. Success does not establish semantic correctness. Same-kind findings using the same segment set produce a possible-duplicate warning, allowing distinct observations to remain. Validate returns warnings in JSON; render emits them on stderr while producing Markdown and returning zero. Input preserves original characters; Markdown presentation normalizes line-break layout.
