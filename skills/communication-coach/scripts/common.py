"""Dependency-free contracts for text review. No semantic classifier."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE = ROOT / 'references' / 'knowledge'
VERSION = '1.0'
ID = re.compile(r'^[A-Za-z][A-Za-z0-9_-]{0,63}$')
AUDIO_SUFFIXES = {'.wav', '.mp3', '.m4a', '.mp4', '.aac', '.ogg', '.flac', '.opus', '.webm'}


class ContractError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ContractError(message)


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except (ValueError, RecursionError) as exc:
        # Parser resource guards use ValueError/RecursionError, not JSONDecodeError.
        raise ContractError(f'JSON parse failed: {exc}') from exc


def emit(value, output=None, overwrite=False):
    write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', output, overwrite)


def write_text(content, output=None, overwrite=False):
    if output is None:
        sys.stdout.write(content)
    else:
        p = Path(output)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('w' if overwrite else 'x', encoding='utf-8') as stream:
            stream.write(content)


def entry(main):
    try:
        return main() or 0
    except (ContractError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(json.dumps({'ok': False, 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


def string(value, field, empty=False):
    require(isinstance(value, str), f'{field}: expected text')
    require(empty or bool(value.strip()), f'{field}: empty text')
    return value


def strings(value, field):
    require(isinstance(value, list), f'{field}: expected list')
    for item in value:
        string(item, field)
    return value


def keys(value, required, allowed, field):
    require(isinstance(value, dict), f'{field}: expected object')
    require(set(required).issubset(value), f'{field}: missing fields {sorted(set(required)-set(value))}')
    require(set(value).issubset(allowed), f'{field}: unsupported fields {sorted(set(value)-set(allowed))}')


def normalize(value, *, scope=None, target=None, goal=None, source_kind='transcript_json'):
    if isinstance(value, list):
        value = {'segments': value}
    allowed = {'schema_version', 'conversation_id', 'scope', 'target_speaker', 'goal', 'segments',
               'source', 'available_evidence', 'stats'}
    keys(value, {'segments'}, allowed, 'input')
    require(value.get('schema_version', VERSION) == VERSION, 'input: unsupported schema_version')
    raw = value['segments']
    require(isinstance(raw, list) and raw, 'input.segments: expected nonempty list')
    segments = []
    for i, item in enumerate(raw, 1):
        keys(item, {'text'}, {'id', 'speaker', 'text', 'start_ms', 'end_ms'}, f'segment[{i}]')
        sid = item.get('id', f'S{i:03}')
        require(isinstance(sid, str) and ID.fullmatch(sid), f'segment[{i}].id: use an ASCII ID such as S001')
        speaker = item.get('speaker')
        if speaker is not None:
            speaker = string(speaker, f'{sid}.speaker').strip()
        text = string(item['text'], f'{sid}.text')
        start, end = item.get('start_ms'), item.get('end_ms')
        require((start is None) == (end is None), f'{sid}: provide both start_ms and end_ms, or neither')
        if start is not None:
            require(type(start) is int and type(end) is int and 0 <= start <= end,
                    f'{sid}: times must be nonnegative integer milliseconds with end >= start')
        segments.append(dict(id=sid, speaker=speaker, text=text, start_ms=start, end_ms=end))
    require(len({s['id'] for s in segments}) == len(segments), 'input: duplicate segment IDs')
    speakers = sorted({s['speaker'] for s in segments if s['speaker'] is not None})
    selected_target = target if target is not None else value.get('target_speaker')
    if selected_target is not None:
        string(selected_target, 'input.target_speaker')
    default_scope = 'self' if selected_target is not None else 'conversation'
    selected_scope = scope if scope is not None else value.get('scope', default_scope)
    require(isinstance(selected_scope, str) and selected_scope in {'self', 'conversation'}, 'input.scope: use self or conversation')
    if selected_scope == 'self':
        require(selected_target in speakers, 'self scope: identify a target_speaker present in supplied labels; do not guess identity')
    else:
        require(selected_target is None, 'conversation scope: target_speaker must be null')
    selected_goal = goal if goal is not None else value.get('goal', '')
    string(selected_goal, 'input.goal', empty=True)
    digest = hashlib.sha256(json.dumps(segments, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    cid = value.get('conversation_id', 'C'+digest[:12])
    require(isinstance(cid, str) and ID.fullmatch(cid), 'conversation_id: use an ASCII identifier')
    timed = sum(s['start_ms'] is not None for s in segments)
    return dict(schema_version=VERSION, conversation_id=cid, scope=selected_scope, target_speaker=selected_target,
                goal=selected_goal, source={'kind': source_kind, 'audio_reviewed': False}, segments=segments,
                available_evidence=['text']+(['annotated_times'] if timed else []),
                stats={'segments': len(segments), 'known_speakers': speakers, 'segments_with_time': timed})


def prepare(path, **options):
    path = Path(path)
    if path.suffix.lower() in AUDIO_SUFFIXES:
        raise ContractError('raw_audio_not_supported: this package has no ASR or listening backend; obtain an authorized transcript first')
    require(path.suffix.lower() in {'.json', '.txt', '.md'}, 'input: supported files are JSON, TXT and MD; convert other documents explicitly')
    if path.suffix.lower() == '.json':
        return normalize(load_json(path), **options)
    # Lines and colons do not prove speaker turns. Keep unlabelled text intact.
    with path.open(encoding='utf-8-sig', newline='') as stream:
        text = stream.read()
    return normalize({'segments': [{'text': text}]}, source_kind='plain_text', **options)


def chapter_index():
    return load_json(KNOWLEDGE / 'chapter_index.json')


def read_chapter(cid):
    index = chapter_index()
    require(cid in index['chapters'], 'unknown chapter ID')
    path = (KNOWLEDGE / index['chapters'][cid]['path']).resolve()
    require(path.is_relative_to(KNOWLEDGE.resolve()), 'chapter path escapes knowledge directory')
    return load_json(path)


def read_rule(rid):
    index = chapter_index()
    require(rid in index['rules'], 'unknown rule ID')
    chapter = read_chapter(index['rules'][rid])
    return chapter, next(r for r in chapter['rules'] if r['id'] == rid)


def check_evidence(items, lookup, field, *, required=True):
    require(isinstance(items, list) and (bool(items) or not required), f'{field}: evidence required')
    for item in items:
        keys(item, {'segment_id', 'quote'}, {'segment_id', 'quote'}, field)
        sid = item['segment_id']
        require(isinstance(sid, str) and sid in lookup, f'{field}: unknown segment ID')
        quote = string(item['quote'], f'{field}.quote')
        require(quote in lookup[sid]['text'], f'{field}: quote is not in the referenced segment')


def validate_report(report, conversation, *, max_findings=3):
    require(type(max_findings) is int and max_findings >= 0, 'max_findings: expected nonnegative integer')
    keys(report, {'schema_version', 'conversation_id', 'scope', 'findings', 'limits', 'actions'},
         {'schema_version', 'conversation_id', 'scope', 'findings', 'limits', 'actions'}, 'report')
    require(report['schema_version'] == VERSION, 'report: unsupported schema_version')
    require(report['conversation_id'] == conversation['conversation_id'], 'report belongs to another conversation')
    require(report['scope'] == conversation['scope'], 'report scope differs from supplied input')
    require(isinstance(report['findings'], list), 'report.findings: expected list')
    require(len(report['findings']) <= max_findings, 'too many findings for the requested report limit')
    strings(report['limits'], 'report.limits')
    require(bool(report['limits']), 'report.limits: state the relevant text-only evidence limit')
    lookup = {s['id']: s for s in conversation['segments']}
    speakers = conversation['stats']['known_speakers']
    ids, event_keys, warnings = set(), set(), []
    required = {'id', 'kind', 'focus_speaker', 'evidence', 'observation', 'interpretation',
                'needs_confirmation', 'rule_ids', 'options'}
    for finding in report['findings']:
        keys(finding, required, required, 'finding')
        fid = finding['id']
        require(isinstance(fid, str) and ID.fullmatch(fid) and fid not in ids, 'finding: invalid or duplicate ID')
        ids.add(fid)
        require(isinstance(finding['kind'], str) and finding['kind'] in {'opportunity', 'helpful', 'uncertain'}, f'{fid}: invalid kind')
        focus = finding['focus_speaker']
        require(focus is None or focus in speakers, f'{fid}: unknown focus_speaker')
        if conversation['scope'] == 'self':
            require(focus == conversation['target_speaker'], f'{fid}: self review must focus on the identified user')
        check_evidence(finding['evidence'], lookup, fid)
        string(finding['observation'], f'{fid}.observation')
        if finding['interpretation'] is not None:
            string(finding['interpretation'], f'{fid}.interpretation')
        strings(finding['needs_confirmation'], f'{fid}.needs_confirmation')
        if finding['kind'] == 'uncertain':
            require(bool(finding['needs_confirmation']), f'{fid}: uncertain findings need a concrete missing-context question')
        strings(finding['options'], f'{fid}.options')
        strings(finding['rule_ids'], f'{fid}.rule_ids')
        require(len(set(finding['rule_ids'])) == len(finding['rule_ids']), f'{fid}: duplicate rule IDs')
        for rid in finding['rule_ids']:
            read_rule(rid)
        event_key = (finding['kind'], tuple(sorted({e['segment_id'] for e in finding['evidence']})))
        if event_key in event_keys:
            warnings.append(f'{fid}: possible duplicate event; check whether observations should be merged')
        event_keys.add(event_key)
    require(isinstance(report['actions'], list), 'report.actions: expected list')
    for i, action in enumerate(report['actions'], 1):
        keys(action, {'text', 'actor', 'status', 'evidence'}, {'text', 'actor', 'status', 'evidence'}, f'action[{i}]')
        string(action['text'], f'action[{i}].text')
        actor = action['actor']
        require(actor is None or actor in speakers, f'action[{i}]: unknown actor')
        require(isinstance(action['status'], str) and action['status'] in {'suggested', 'accepted', 'declined', 'undecided'}, f'action[{i}]: invalid status')
        if conversation['scope'] == 'self':
            require(actor is None or actor == conversation['target_speaker'], 'self review cannot assign commitments to another speaker')
        check_evidence(action['evidence'], lookup, f'action[{i}]', required=action['status'] == 'accepted')
        if action['status'] == 'accepted':
            require(actor is not None, f'action[{i}]: accepted action needs an identified actor')
            require(any(lookup[e['segment_id']]['speaker'] == actor for e in action['evidence']),
                    f'action[{i}]: no acceptance evidence from the actor')
    return {'ok': True, 'findings': len(report['findings']), 'actions': len(report['actions']),
            'warnings': warnings, 'checked': 'structure, identifiers and exact quotation only; not semantic correctness or actual consent'}
