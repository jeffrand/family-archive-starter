#!/usr/bin/env python3
"""The one command to run after every batch of work.

    python3 tools/update.py              # check the archive, rebuild the generated lists and your copy of the site
    python3 tools/update.py --no-build   # skip the site

Stops at the first thing that fails. Nothing is committed.
"""
import os, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
steps = [('check_archive.py',), ('articles.py', 'status'), ('media_index.py',), ('burials.py',), ('pages_report.py',)]
if '--no-build' not in sys.argv[1:]:
    steps.append(('build_site.py',))
for script, *args in steps:
    print(f'\n--- {script} {" ".join(args)}'.rstrip(), flush=True)
    code = subprocess.run([sys.executable, os.path.join(here, script), *args]).returncode
    if code:
        sys.exit(f'\n{script} reported a problem. Fix it and run tools/update.py again.')
print('\nAll done. Now commit:  git add -A && git commit -m "What you added" && git pull --rebase && git push')
