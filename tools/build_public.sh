#!/bin/sh
# Build the website into dist/, ready to put online. This is the build command to give your host.
# Living people are treated as website_living_people in archive.yaml says (docs/PRIVACY.md).
set -e
cd "$(dirname "$0")/.."
python3 -c "import yaml" 2>/dev/null \
  || python3 -m pip install --quiet -r requirements.txt \
  || python3 -m pip install --quiet --break-system-packages -r requirements.txt
rm -rf dist
python3 tools/build_site.py --website
# Ask search engines to stay away, and do not tell other sites which page a reader came from.
printf '/*\n  Referrer-Policy: no-referrer\n  X-Robots-Tag: noindex\n' > dist/_headers
