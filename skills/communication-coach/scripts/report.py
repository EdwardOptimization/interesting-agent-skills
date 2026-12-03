#!/usr/bin/env python3
"""Check a model-authored report and render it; does not author analysis."""
import argparse
import json
import re
import sys
from common import KNOWLEDGE, emit, entry, load_json, prepare, read_rule, require, validate_report, write_text

MESSAGES = {
    'zh-CN': {
        'title': '沟通复盘', 'material': '材料范围：仅依据提供的文字／转写，未听取音频。',
        'target': '关注对象：', 'supplied_label': '（按提供的标签）。',
        'empty': '本段没有足够依据指出需要改进的表达。',
        'kinds': {'opportunity': '值得留意', 'helpful': '有效互动', 'uncertain': '需要更多背景'},
        'focus': '观察对象：', 'interaction': '整体互动', 'period': '。',
        'times': '（提供的时间标注）', 'interpretation': '可能的理解：',
        'confirmation': '待核对：', 'option': '可以尝试：', 'references': '参考视角：',
        'actions': '可选的下一步',
        'states': {'suggested': '建议，尚未同意', 'accepted': '报告标为已接受，须结合引文核对',
                   'declined': '已拒绝', 'undecided': '未决定'},
        'limits': '材料局限：', 'separator': '；',
        'correction': '如果某个解释不符合当时的情况，可以指出片段并补充背景；也可以不采纳建议。'},
    'en': {
        'title': 'Conversation Review', 'material': 'Scope: supplied text/transcript only; no audio was reviewed.',
        'target': 'Reviewing: ', 'supplied_label': ' (as labelled in the input).',
        'empty': 'This excerpt does not provide sufficient grounds to identify an expression needing improvement.',
        'kinds': {'opportunity': 'Worth considering', 'helpful': 'Helpful interaction', 'uncertain': 'More context needed'},
        'focus': 'Focus: ', 'interaction': 'the interaction', 'period': '.',
        'times': ' (supplied time annotations)', 'interpretation': 'Possible interpretation: ',
        'confirmation': 'To check: ', 'option': 'An option: ', 'references': 'Reference perspective: ',
        'actions': 'Optional next steps',
        'states': {'suggested': 'suggested, not agreed', 'accepted': 'marked accepted in the report; check the quotation in context',
                   'declined': 'declined', 'undecided': 'undecided'},
        'limits': 'Material limits: ', 'separator': '; ',
        'correction': 'You can correct an interpretation by identifying the passage and adding context, or decline a suggestion.'}}


def md(value):
    return re.sub(r'([\\`*_{}\[\]()#+!|<>])', r'\\\1', value)


def stamp(ms):
    minutes, rest = divmod(ms, 60000)
    return f'{minutes:02}:{rest//1000:02}.{rest%1000:03}'


def render(report, conversation, *, language='zh-CN'):
    require(isinstance(language, str) and language in MESSAGES, 'language: use en or zh-CN')
    messages = MESSAGES[language]
    lookup = {s['id']: s for s in conversation['segments']}
    catalog = load_json(KNOWLEDGE / 'catalog.json')
    parts = ['# '+messages['title'], '', messages['material'], '']
    if conversation['scope'] == 'self':
        parts += [messages['target']+md(conversation['target_speaker'])+messages['supplied_label'], '']
    if not report['findings']:
        parts += [messages['empty'], '']
    labels = messages['kinds']
    for i, finding in enumerate(report['findings'], 1):
        parts += [f'## {i}. {labels[finding["kind"]]}', '', md(finding['observation']), '']
        if conversation['scope'] == 'conversation':
            focus = md(finding['focus_speaker']) if finding['focus_speaker'] is not None else messages['interaction']
            parts += [messages['focus']+focus+messages['period'], '']
        for evidence in finding['evidence']:
            segment = lookup[evidence['segment_id']]
            locator = segment['id']
            if segment['speaker'] is not None:
                locator += ' · '+segment['speaker']
            if segment['start_ms'] is not None:
                locator += ' · '+stamp(segment['start_ms'])+'—'+stamp(segment['end_ms'])+messages['times']
            parts += [md(locator), '> '+'\n> '.join(md(evidence['quote']).splitlines()), '']
        if finding['interpretation']:
            parts += [messages['interpretation']+md(finding['interpretation']), '']
        for item in finding['needs_confirmation']:
            parts += [messages['confirmation']+md(item), '']
        for option in finding['options']:
            parts += [messages['option']+md(option), '']
        references = []
        for rid in finding['rule_ids']:
            chapter, _ = read_rule(rid)
            title_field = 'original_title' if language == 'en' else 'title'
            label = catalog['books'][chapter['book_id']][title_field]+' / '+chapter['title']+' / '+rid
            if label not in references:
                references.append(label)
        if references:
            parts += [messages['references']+md(messages['separator'].join(references))+messages['period'], '']
    if report['actions']:
        parts += ['## '+messages['actions'], '']
        states = messages['states']
        for action in report['actions']:
            actor = messages['separator']+md(action['actor']) if action['actor'] is not None else ''
            parts += ['- '+md(action['text'])+' ('+states[action['status']]+actor+')']
            for evidence in action['evidence']:
                parts += ['  - '+md(evidence['segment_id'])+'：'+' '.join(md(evidence['quote']).splitlines())]
        parts.append('')
    parts += [messages['limits']+md(messages['separator'].join(report['limits'])), '', messages['correction'], '']
    return '\n'.join(parts)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=['validate', 'render'])
    p.add_argument('--input', required=True, help='Normalized or supplied JSON transcript')
    p.add_argument('--report', required=True)
    p.add_argument('--output')
    p.add_argument('--max-findings', type=int, default=3)
    p.add_argument('--language', choices=sorted(MESSAGES), default='zh-CN', help='Fixed Markdown labels only; authored text and quotes are not translated')
    p.add_argument('--overwrite', action='store_true')
    args = p.parse_args()
    conversation = prepare(args.input)
    report = load_json(args.report)
    result = validate_report(report, conversation, max_findings=args.max_findings)
    if args.command == 'validate':
        emit(result, args.output, args.overwrite)
    else:
        write_text(render(report, conversation, language=args.language), args.output, args.overwrite)
        if result['warnings']:
            print(json.dumps({'ok': True, 'warnings': result['warnings']}, ensure_ascii=False), file=sys.stderr)


if __name__ == '__main__':
    raise SystemExit(entry(main))
