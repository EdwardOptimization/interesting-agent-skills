#!/usr/bin/env python3
"""Normalize supplied text; never transcribe audio or infer speaker identity."""
import argparse
from common import emit, entry, prepare


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', required=True)
    p.add_argument('--output')
    p.add_argument('--scope', choices=['self', 'conversation'])
    p.add_argument('--target-speaker')
    p.add_argument('--goal')
    p.add_argument('--overwrite', action='store_true')
    args = p.parse_args()
    value = prepare(args.input, scope=args.scope, target=args.target_speaker, goal=args.goal)
    emit(value, args.output, args.overwrite)


if __name__ == '__main__':
    raise SystemExit(entry(main))
