#!/usr/bin/env python3
"""Executable contract/portability checks; does not grade model semantics."""
from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from common import (ROOT, KNOWLEDGE, ContractError, chapter_index, load_json,
                    normalize, prepare, read_chapter, read_rule, validate_report, write_text)
from report import render


class FrameworkTests(unittest.TestCase):
    def setUp(self):
        self.input = normalize(load_json(ROOT / 'assets/examples/conversation.json'))
        self.report = load_json(ROOT / 'assets/examples/report.json')

    def reject_report(self, mutate):
        report = copy.deepcopy(self.report)
        mutate(report)
        with self.assertRaises(ContractError):
            validate_report(report, self.input)

    def test_example_roundtrip(self):
        self.assertTrue(validate_report(self.report, self.input)['ok'])
        self.assertEqual(normalize(self.input)['segments'], self.input['segments'])

    def test_preserves_text_and_unknown_identity(self):
        text = '  A: 原文\nB: 仍是材料  '
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sample.txt'
            path.write_text(text, encoding='utf-8-sig')
            value = prepare(path)
        self.assertEqual(len(value['segments']), 1)
        self.assertEqual(value['segments'][0]['text'], text)
        self.assertIsNone(value['segments'][0]['speaker'])
        self.assertFalse(value['source']['audio_reviewed'])

    def test_stable_ids(self):
        value = [{'text': '材料'}]
        self.assertEqual(normalize(value)['conversation_id'], normalize(value)['conversation_id'])
        self.assertNotEqual(normalize(value)['conversation_id'], normalize([{'text': '别的材料'}])['conversation_id'])

    def test_preserves_crlf_and_cr(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sample.txt'
            text = '第一行\r\n第二行\r第三行\n'
            path.write_bytes(text.encode('utf-8'))
            self.assertEqual(prepare(path)['segments'][0]['text'], text)

    def test_parser_limits_give_contract_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'large.json'
            # Default Python 3.11+ parser guard. Older runtimes parse then reject the schema.
            for text in ['{"segments": '+('9'*5000)+'}', '['*10000+'0'+']'*10000]:
                path.write_text(text, encoding='utf-8')
                with self.subTest(length=len(text)), self.assertRaises(ContractError):
                    prepare(path)

    def test_self_requires_actual_label(self):
        for target in ['missing', [], False]:
            with self.subTest(target=target), self.assertRaises(ContractError):
                normalize([{'text': '材料', 'speaker': 'A'}], scope='self', target=target)

    def test_malformed_scope(self):
        for scope in [False, [], {}, None, 'unknown']:
            with self.subTest(scope=scope), self.assertRaises(ContractError):
                normalize({'segments': [{'text': '材料'}], 'scope': scope})

    def test_no_target_in_conversation_scope(self):
        with self.assertRaises(ContractError):
            normalize([{'text': '材料', 'speaker': 'A'}], scope='conversation', target='A')

    def test_duplicate_segment_ids(self):
        with self.assertRaises(ContractError):
            normalize([{'id': 'S1', 'text': '甲'}, {'id': 'S1', 'text': '乙'}])

    def test_nonempty_input_and_text(self):
        for value in [[], {'segments': []}, {'segments': [{'text': ' '}]}, {'segments': [{'text': False}]}]:
            with self.subTest(value=value), self.assertRaises(ContractError):
                normalize(value)

    def test_annotations_are_not_acoustics(self):
        value = normalize([{'text': '甲', 'start_ms': 100, 'end_ms': 200},
                           {'text': '乙', 'start_ms': 150, 'end_ms': 250}])
        self.assertEqual(value['available_evidence'], ['text', 'annotated_times'])
        self.assertEqual(value['stats']['segments_with_time'], 2)
        self.assertFalse(value['source']['audio_reviewed'])

    def test_invalid_times(self):
        for time_fields in [{'start_ms': 1}, {'start_ms': True, 'end_ms': 2},
                            {'start_ms': -1, 'end_ms': 2}, {'start_ms': 3, 'end_ms': 2},
                            {'start_ms': 1.0, 'end_ms': 2}]:
            with self.subTest(fields=time_fields), self.assertRaises(ContractError):
                normalize([{'text': '材料', **time_fields}])

    def test_does_not_trust_generated_stats(self):
        value = normalize({'segments': [{'text': '材料'}],
                           'source': {'audio_reviewed': True}, 'stats': {'speakers': 12},
                           'available_evidence': ['voice_identification']})
        self.assertEqual(value['stats']['known_speakers'], [])
        self.assertEqual(value['available_evidence'], ['text'])
        self.assertFalse(value['source']['audio_reviewed'])

    def test_audio_rejected_explicitly(self):
        for suffix in ['.wav', '.m4a', '.MP3', '.webm']:
            with self.subTest(suffix=suffix), self.assertRaisesRegex(ContractError, 'raw_audio_not_supported'):
                prepare('not_even_read'+suffix)

    def test_overwrite_requires_option(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.md'
            write_text('original', path)
            with self.assertRaises(FileExistsError):
                write_text('changed', path)
            self.assertEqual(path.read_text(), 'original')
            write_text('changed', path, overwrite=True)
            self.assertEqual(path.read_text(), 'changed')

    def test_fabricated_quote_rejected(self):
        self.reject_report(lambda r: r['findings'][0]['evidence'][0].update(quote='并未说过的话'))

    def test_wrong_segment_rejected(self):
        self.reject_report(lambda r: r['findings'][0]['evidence'][0].update(segment_id='S004'))
        self.reject_report(lambda r: r['findings'][0]['evidence'][0].update(segment_id='S999'))

    def test_unknown_rule_rejected(self):
        self.reject_report(lambda r: r['findings'][0].update(rule_ids=['NVC-ch99-R99']))

    def test_self_scope_does_not_review_other_speaker(self):
        self.reject_report(lambda r: r['findings'][0].update(focus_speaker='B'))
        self.reject_report(lambda r: r['findings'][0].update(focus_speaker=None))

    def test_other_speaker_commitment_rejected_in_self_scope(self):
        self.reject_report(lambda r: r.update(actions=[{'text': '吃完收桌子', 'actor': 'B', 'status': 'accepted',
                                                     'evidence': [{'segment_id': 'S004', 'quote': '可以，吃完我收。'}]}]))

    def test_accepted_action_requires_actor_quote(self):
        action = {'text': '下次说具体事件', 'actor': 'A', 'status': 'accepted', 'evidence': []}
        self.reject_report(lambda r: r.update(actions=[action]))
        action['evidence'] = [{'segment_id': 'S004', 'quote': '可以，吃完我收。'}]
        self.reject_report(lambda r: r.update(actions=[action]))

    def test_suggested_action_is_not_accepted(self):
        action = {'text': '若愿意下次说具体事件', 'actor': 'A', 'status': 'suggested', 'evidence': []}
        report = copy.deepcopy(self.report)
        report['actions'] = [action]
        self.assertTrue(validate_report(report, self.input)['ok'])
        self.assertIn('建议，尚未同意', render(report, self.input))

    def test_english_template_preserves_chinese_evidence(self):
        text = render(self.report, self.input, language='en')
        self.assertTrue(text.startswith('# Conversation Review'))
        self.assertIn('Possible interpretation: ', text)
        self.assertIn('> '+self.report['findings'][0]['evidence'][0]['quote'], text)
        self.assertIn(self.report['findings'][0]['observation'], text)
        self.assertNotIn('材料范围：', text)

    def test_unsupported_template_language_rejected(self):
        for language in ['unknown', None, []]:
            with self.subTest(language=language), self.assertRaises(ContractError):
                render(self.report, self.input, language=language)

    def test_bilingual_example_files(self):
        conversation = prepare(ROOT/'assets/examples/conversation.en.json')
        report = load_json(ROOT/'assets/examples/report.en.json')
        self.assertTrue(validate_report(report, conversation)['ok'])
        text = render(report, conversation, language='en')
        self.assertIn('> '+report['findings'][0]['evidence'][0]['quote'], text)
        self.assertIn('Helpful interaction', text)

    def test_unicode_labels_and_mixed_language_text(self):
        text = '我说："Not tonight." 先到这里。'
        value = normalize({'target_speaker': '本人', 'segments': [{'speaker': '本人', 'text': text}]})
        self.assertEqual(value['target_speaker'], '本人')
        self.assertEqual(value['segments'][0]['text'], text)

    def test_no_issues_no_actions_valid(self):
        report = {**self.report, 'findings': [], 'actions': []}
        self.assertTrue(validate_report(report, self.input)['ok'])

    def test_uncertainty_needs_context_question(self):
        self.reject_report(lambda r: r['findings'][1].update(kind='uncertain', needs_confirmation=[]))

    def test_unsupported_metrics_rejected(self):
        self.reject_report(lambda r: r.update(anger_score=0.8))
        self.reject_report(lambda r: r['findings'][0].update(blame_percentage=50))

    def test_malformed_report_fields_rejected(self):
        for invalid in [[], {}, False, None]:
            with self.subTest(invalid=invalid):
                self.reject_report(lambda r: r['findings'][0].update(kind=invalid))
                self.reject_report(lambda r: r.update(actions=[{'text': '建议', 'actor': None,
                                                               'status': invalid, 'evidence': []}]))

    def test_duplicate_events_warn(self):
        report = copy.deepcopy(self.report)
        duplicate = {**copy.deepcopy(report['findings'][0]), 'id': 'F3'}
        report['findings'].append(duplicate)
        self.assertEqual(len(validate_report(report, self.input)['warnings']), 1)

    def test_conversation_focus_visible_in_rendering(self):
        conversation = normalize({**self.input, 'scope': 'conversation', 'target_speaker': None})
        report = {**copy.deepcopy(self.report), 'scope': 'conversation'}
        report['findings'] = [report['findings'][0]]
        self.assertTrue(validate_report(report, conversation)['ok'])
        first = render(report, conversation)
        report['findings'][0]['focus_speaker'] = 'B'
        self.assertTrue(validate_report(report, conversation)['ok'])
        self.assertNotEqual(first, render(report, conversation))
        self.assertIn('观察对象：B', render(report, conversation))

    def test_render_cli_keeps_duplicate_warning(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.json'
            report = copy.deepcopy(self.report)
            report['findings'].append({**copy.deepcopy(report['findings'][0]), 'id': 'F3'})
            path.write_text(json.dumps(report, ensure_ascii=False), encoding='utf-8')
            result = subprocess.run([sys.executable, str(ROOT/'scripts/report.py'), 'render',
                                     '--input', str(ROOT/'assets/examples/conversation.json'), '--report', str(path)],
                                    text=True, capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(json.loads(result.stderr)['warnings'])
            self.assertTrue(result.stdout.startswith('# 沟通复盘'))

    def test_report_limit_and_conversation_mismatch(self):
        with self.assertRaises(ContractError):
            validate_report(self.report, self.input, max_findings=1)
        self.reject_report(lambda r: r.update(conversation_id='Other'))
        self.reject_report(lambda r: r.update(scope='conversation'))

    def test_all_knowledge_links_and_hashes(self):
        index = chapter_index()
        catalog = load_json(KNOWLEDGE / 'catalog.json')
        ids = set()
        for cid, item in index['chapters'].items():
            path = KNOWLEDGE / item['path']
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), item['sha256'])
            chapter = read_chapter(cid)
            self.assertEqual(chapter['id'], cid)
            self.assertIn(chapter['book_id'], catalog['books'])
            for rule in chapter['rules']:
                self.assertNotIn(rule['id'], ids)
                ids.add(rule['id'])
                self.assertEqual(index['rules'][rule['id']], cid)
                self.assertTrue(rule['source_refs'])
                self.assertEqual(rule['status'], 'candidate_not_behaviorally_validated')
                self.assertEqual(read_rule(rule['id'])[0]['id'], cid)
        self.assertEqual(ids, set(index['rules']))
        self.assertEqual(len(ids), catalog['coverage']['rules'])
        self.assertEqual(len(index['chapters']), catalog['coverage']['all_packets'])
        for topic in load_json(KNOWLEDGE / 'topics.json')['topics']:
            self.assertTrue(set(topic['chapter_refs']).issubset(index['chapters']))
        principles = load_json(KNOWLEDGE / 'principles.json')
        for group in ['principles', 'tensions', 'de_duplication']:
            for item in principles[group]:
                self.assertTrue(set(item['chapter_refs']).issubset(index['chapters']))

    def test_no_private_source_payload(self):
        for path in KNOWLEDGE.rglob('*.json'):
            text = path.read_text(encoding='utf-8')
            for forbidden in ['"source_path"', '"reviewed_paths"', '/mnt/', '/home/', 'research/sources/']:
                self.assertNotIn(forbidden, text, str(path))
        self.assertFalse(list(ROOT.rglob('*.epub')))

    def test_portable_cli_from_unrelated_cwd(self):
        with tempfile.TemporaryDirectory() as directory:
            staging = Path(directory)
            bundle = staging / 'bundle'
            shutil.copytree(ROOT, bundle, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            env = dict(os.environ, PYTHONPATH='', PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1')

            def run(script, *args):
                return subprocess.run([sys.executable, str(bundle/'scripts'/script), *map(str, args)],
                                      cwd=staging, env=env, text=True, capture_output=True, timeout=15)

            knowledge = run('knowledge.py', 'read', '--rule', 'NVC-ch03-R02')
            self.assertEqual(knowledge.returncode, 0, knowledge.stderr)
            self.assertEqual(json.loads(knowledge.stdout)['rule']['id'], 'NVC-ch03-R02')
            normalized = staging / 'normalized.json'
            source = bundle / 'assets/examples/conversation.json'
            outcome = run('prepare.py', '--input', source, '--output', normalized)
            self.assertEqual(outcome.returncode, 0, outcome.stderr)
            report = bundle / 'assets/examples/report.json'
            validation = run('report.py', 'validate', '--input', normalized, '--report', report)
            self.assertEqual(validation.returncode, 0, validation.stderr)
            self.assertTrue(json.loads(validation.stdout)['ok'])
            rendering = run('report.py', 'render', '--input', normalized, '--report', report)
            self.assertEqual(rendering.returncode, 0, rendering.stderr)
            self.assertIn('NVC-ch03-R02', rendering.stdout)
            english = run('report.py', 'render', '--input', bundle/'assets/examples/conversation.en.json',
                          '--report', bundle/'assets/examples/report.en.json', '--language', 'en')
            self.assertEqual(english.returncode, 0, english.stderr)
            self.assertTrue(english.stdout.startswith('# Conversation Review'))
            bad_audio = run('prepare.py', '--input', staging/'unread.wav')
            self.assertEqual(bad_audio.returncode, 2)
            self.assertIn('raw_audio_not_supported', json.loads(bad_audio.stderr)['error'])
            malformed = staging / 'bad.json'
            malformed.write_text('{bad json', encoding='utf-8')
            bad_json = run('prepare.py', '--input', malformed)
            self.assertEqual(bad_json.returncode, 2)
            self.assertFalse(json.loads(bad_json.stderr)['ok'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
