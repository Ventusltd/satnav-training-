#!/usr/bin/env python3
"""Recompute the sha256 and byte count of every file listed in vendor/SHELF.json.

Usage: python3 -I vendor/verify.py   (standard library only; reads files, executes nothing)
Exit 0 when every file matches and no unlisted file sits in a library folder; 1 otherwise.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OWN = {'SHELF.json', 'README.md', 'verify.py'}


def main():
    shelf = json.load(open(os.path.join(HERE, 'SHELF.json'), encoding='utf-8'))
    bad, listed, total, count = [], set(), 0, 0
    for lib in shelf['libraries']:
        for f in lib['files']:
            path = os.path.join(HERE, *f['path'].split('/'))
            listed.add(os.path.normpath(path))
            count += 1
            if not os.path.isfile(path):
                bad.append(f"MISSING {f['path']}")
                continue
            data = open(path, 'rb').read()
            total += len(data)
            if len(data) != f['bytes']:
                bad.append(f"BYTES {f['path']}: {len(data)} != {f['bytes']}")
            if hashlib.sha256(data).hexdigest() != f['sha256']:
                bad.append(f"SHA256 {f['path']}")
    for root, _dirs, files in os.walk(HERE):
        for name in files:
            p = os.path.normpath(os.path.join(root, name))
            if root == HERE and name in OWN:
                continue
            if p not in listed:
                bad.append(f"UNLISTED {os.path.relpath(p, HERE)}")
    if count != shelf['file_count'] or total != shelf['total_bytes']:
        bad.append(f"TOTALS files {count}/{shelf['file_count']} bytes {total}/{shelf['total_bytes']}")
    for line in bad:
        print('FAIL', line)
    print(f"{'FAIL' if bad else 'PASS'}: {len(shelf['libraries'])} libraries, {count} files, {total} bytes checked, {len(bad)} problems")
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
