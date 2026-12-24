#!/usr/bin/env python3
"""Print the next free id of each kind, so nobody has to guess one."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import archive  # noqa: E402

NAMES = {'P': 'person', 'F': 'family', 'S': 'source', 'Q': 'question', 'PR': 'proof', 'A': 'article'}
for prefix, name in NAMES.items():
    print(f'{name:9} {archive.next_id(prefix)}')
