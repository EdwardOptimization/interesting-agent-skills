#!/usr/bin/env python3
"""Explicit knowledge lookup; no intent routing or conversation classification."""
import argparse
from common import KNOWLEDGE, chapter_index, emit, entry, load_json, read_chapter, read_rule, require


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='command', required=True)
    sub.add_parser('topics')
    sub.add_parser('catalog')
    sub.add_parser('capabilities')
    chapters = sub.add_parser('chapters')
    chapters.add_argument('--topic')
    chapters.add_argument('--book')
    read = sub.add_parser('read')
    select = read.add_mutually_exclusive_group(required=True)
    select.add_argument('--chapter')
    select.add_argument('--rule')
    args = p.parse_args()
    catalog = load_json(KNOWLEDGE / 'catalog.json')
    index = chapter_index()
    topics = load_json(KNOWLEDGE / 'topics.json')
    if args.command == 'catalog':
        result = catalog
    elif args.command == 'capabilities':
        result = catalog['capabilities']
    elif args.command == 'topics':
        result = [{'id': t['id'], 'title': t['title'], 'chapters': len(t['chapter_refs'])} for t in topics['topics']]
    elif args.command == 'chapters':
        ids = list(index['chapters'])
        if args.topic:
            topic = next((t for t in topics['topics'] if t['id'] == args.topic), None)
            require(topic is not None, 'unknown topic ID')
            ids = topic['chapter_refs']
        if args.book:
            require(args.book in catalog['books'], 'unknown book ID')
            ids = [cid for cid in ids if index['chapters'][cid]['book_id'] == args.book]
        result = [{'id': cid, **{k: index['chapters'][cid][k] for k in ['book_id', 'title', 'kind']}} for cid in ids]
    else:
        if args.chapter:
            chapter = read_chapter(args.chapter)
            result = {'book': catalog['books'][chapter['book_id']], 'chapter': chapter}
        else:
            chapter, rule = read_rule(args.rule)
            result = {'book': catalog['books'][chapter['book_id']], 'chapter_id': chapter['id'],
                      'chapter_title': chapter['title'], 'chapter_limits': chapter['limitations'], 'rule': rule}
    emit(result)


if __name__ == '__main__':
    raise SystemExit(entry(main))
