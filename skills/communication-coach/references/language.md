# Language handling

## Three independent choices

Instruction language, transcript language, and report language are separate. This Skill has an English entrypoint, Chinese knowledge notes, and English/Chinese Markdown templates. A multilingual host model interprets the notes; neither the instructions nor the note language forces an answer language.

Use the user's explicit report-language choice first, otherwise the language of their request. If neither supplies a cue, use the transcript's main language. For example:

| Request | Transcript | Report |
| --- | --- | --- |
| Chinese | Chinese | Chinese analysis with original Chinese quotations |
| English | English | English analysis with original English quotations |
| Chinese | English | Chinese analysis with original English quotations |
| English, explicitly asking for Chinese | English | Chinese analysis with original English quotations |
| Either | Mixed Chinese/English | Chosen report language; preserve each quoted turn as supplied |

Do not translate the entire transcript as a prerequisite. Translations can lose scope, indirectness, ambiguity, or wordplay. If a translation helps, label it as an explanation alongside the original. The validator accepts exact substrings of the supplied segment, not an equivalent translated quotation.

## Context before labels

“行”“随便”“你真行” and “fine,” “whatever,” or “great job” can mean different things in context. Do not automatically classify them as consent, hostility, sarcasm, or praise. Text alone cannot establish vocal tone. The same applies to politeness forms, omission of subjects, code switching, and role-play quotations.

A bounded statement such as “这四次预约，你每次都提前到了” or “You arrived early for all four appointments” is not an unsupported absolute simply because it contains “每次” or “all.” Check scope and context in the complete card. Translation should preserve the user's concern and refusal rights, rather than convert every expression into an English-style direct request or a fixed NVC formula.

Language is not a proxy for nationality, family roles, values, or willingness. Ask about a specific interpretation only when the missing background would change the review.

## Deterministic helpers

Inputs and authored JSON accept Unicode. IDs and schema keys stay stable across languages; speaker labels and original text remain as supplied. All quote matching uses the original text.

```bash
python scripts/report.py render --input normalized.json --report report.json --language en
python scripts/report.py render --input normalized.json --report report.json --language zh-CN
```

`--language` selects headings, status labels, and fixed explanatory text. It does not translate observations, options, limits, source chapter titles, or quotations. Write analysis fields in the intended report language before rendering. The default template remains `zh-CN` for compatibility; a host producing an English file must select `en` explicitly.

## Evidence limits

The knowledge notes are currently Chinese rather than a separately reviewed English translation. A host with weak Chinese reading may apply them poorly even to an English transcript. State that limitation instead of silently claiming identical quality. Neither English instructions nor a small set of paired checks establishes multilingual parity. Evaluate each target language and model combination; other Unicode languages are accepted as data, but this release does not claim they have been behaviorally tested.
