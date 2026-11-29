#!/usr/bin/env bash
# Mirrors the published Webflow site into ./_site as static files.
set -euo pipefail
BASE="https://nebikurtulus-com-719b786d096ccc4be2db6a.webflow.io"
HOST="nebikurtulus-com-719b786d096ccc4be2db6a.webflow.io"
rm -rf _mirror _site
mkdir -p _mirror
cd _mirror
# Crawl every page on the Webflow host (HTML only; images, video, JS and CSS stay on Webflow's CDN).
wget --recursive --level=inf --no-parent --no-host-directories \
     --adjust-extension --restrict-file-names=windows \
     --domains="$HOST" --reject-regex='rhythmix' \
     --reject='*.jpg,*.jpeg,*.png,*.gif,*.svg,*.webp,*.avif,*.mp4,*.json,*.js,*.css,*.pdf' \
     --wait=0.3 --tries=3 -e robots=off "$BASE/" || true
cd ..
mkdir -p _site
cp -R _mirror/. _site/
# Files kept in the repo (resume PDF) are copied in as-is.
cp -R static/. _site/
python3 scripts/shots.py _site
python3 scripts/postprocess.py _site
echo "nebikurtulus.info" > _site/CNAME
touch _site/.nojekyll
find _site -type f | sort
