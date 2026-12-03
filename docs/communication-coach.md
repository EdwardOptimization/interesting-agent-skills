# Communication Coach

[中文说明](communication-coach.zh-CN.md) · [Skill](../skills/communication-coach/SKILL.md) · [Evaluation record](../skills/communication-coach/evals/results/validation.json)

A text-first conversation-review Skill for your own expression, partner conversations, and parent-child interactions. It preserves useful behavior as well as suggesting changes, treats interpretation as correctable, and allows no action plan.

## Install and try

```bash
npx skills add EdwardOptimization/interesting-agent-skills --skill communication-coach
```

Or copy the complete `skills/communication-coach` directory to the Skill directory configured by your host. Python 3.10+ is needed only for helper scripts, which use the standard library. The host provides the language model; the package includes no model, API credential, audio backend, or hosted service.

Example request:

```text
Use $communication-coach to review this conversation, focusing on me as A.
Reply in English. Preserve the original quotes; do not make an action plan.

A: I am tired. Could we discuss the trip tomorrow?
B: Sure. Would after dinner work?
A: Yes, thanks.
```

Clear dialogue can be reviewed directly. File helpers are optional:

```bash
python skills/communication-coach/scripts/knowledge.py topics
python skills/communication-coach/scripts/knowledge.py read --rule NVC-ch03-R02
python skills/communication-coach/scripts/prepare.py --input skills/communication-coach/assets/examples/conversation.en.json
python skills/communication-coach/scripts/report.py render \
  --input skills/communication-coach/assets/examples/conversation.en.json \
  --report skills/communication-coach/assets/examples/report.en.json \
  --language en
```

The example report is authored synthetic data. Scripts normalize, check, and render; they do not generate semantic analysis. Unknown speakers and times remain unknown. Text alone cannot establish tone, volume, or actual interruption.

## Language choices

One Skill is maintained. The canonical instructions and developer references are English; current knowledge notes are Chinese. Report language follows an explicit user choice, otherwise the user's request. Chinese requests can review English dialogue, and vice versa. Evidence always retains its original wording and script; an optional translation is separately labelled.

The renderer has `--language en` and `--language zh-CN`. This only changes fixed labels, not the analysis or evidence. The agent must author analysis in the requested language before rendering. The legacy default is zh-CN.

Language can affect interpretation and indirectness. An English entrypoint does not prove better reasoning or equal quality across languages. The host needs to understand the Chinese notes; a weaker Chinese-reading model may apply them poorly to either input language. The paired probes in this project check specific behavior, not multilingual parity. See [language handling](../skills/communication-coach/references/language.md).

## Knowledge and evidence

Five recorded editions supply 55 main chapters/topics, 13 supplementary units, 150 candidate cards, and 450 original examples. Only relevant cards are loaded. Each retains context requirements, counterexamples, edition information, and source document/block locators. There are no original books, extracted passages, scans, companion media, private conversations, or machine-specific data in the package.

The parenting edition is *How to Be the Parent You Always Wanted to Be*, despite its Chinese “精华版” title. It is not an abridgement of *How to Talk So Kids Will Listen*. See [sources and limits](../skills/communication-coach/references/sources.md).

## Validation

```bash
python scripts/validate_skills.py
python skills/communication-coach/scripts/harness.py
```

Executable checks cover data and quotation fidelity, role scope, report format, both templates, and portability. Forward-test outputs and their limited scope are recorded under [evals/results](../skills/communication-coach/evals/results/validation.json). A passing quote check does not prove consent, a sound interpretation, or an effective intervention. All cards remain candidate knowledge.

No ASR, voice identification, diarization, listening, real-time monitoring, clinical diagnosis, relationship prediction, or real-user effectiveness study is implemented. Local helper execution does not make the model interaction local-only: material read by the model enters the current host conversation.
