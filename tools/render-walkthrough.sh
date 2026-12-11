#!/bin/sh
# render-walkthrough.sh: each walkthroughs/*.md becomes a PDF beside it, in the fellowship's purple, Letter.
#   sh tools/render-walkthrough.sh                 every page in walkthroughs/
#   sh tools/render-walkthrough.sh walkthroughs/HOW-A-PHOTO-REACHES-THE-GALLERY.md
# md-to-pdf 5: the copy installed on this computer when there is one (~/.local/share/md-to-pdf), else npx, which
# downloads it. One page at a time. Footer: the fellowship's logo on a clear ground (assets/psychedelicsinrecovery-favicon.png) with the organisation and repository left, page N of M
# centre, the time printed right.
# Standard input is closed (</dev/null): md-to-pdf waits for its input to end whenever that is not a terminal, and a
# render started from a script then sits idle. A render gets 150 seconds and is run once more if it stalls.
set -eu
cd "$(dirname "$0")/.."
if [ -z "${MD2PDF:-}" ]; then
  if [ -x "$HOME/.local/share/md-to-pdf/node_modules/.bin/md-to-pdf" ]; then MD2PDF="$HOME/.local/share/md-to-pdf/node_modules/.bin/md-to-pdf"
  else MD2PDF="npx -y md-to-pdf@5"; fi
fi
CSS="body{font-family:Helvetica,Arial,sans-serif;color:#1f1b2e;font-size:11px;line-height:1.5} img{display:inline-block !important;vertical-align:-3px;margin:0 3px} h1{color:#3b1f6e} h2{color:#3b1f6e;border-bottom:2px solid #5b2bb5;padding-bottom:3px;margin-top:22px} h3{color:#5b2bb5} a{color:#5b2bb5} code{background:#ede9fe;padding:1px 4px;border-radius:3px} pre{background:#f6f3ff;border:1px solid #ede9fe;border-radius:6px;padding:10px} code{font-size:10px !important} pre code,.hljs{background:transparent !important;padding:0 !important} table{border-collapse:collapse;width:100%} th{background:#ede9fe;color:#3b1f6e;text-align:left} th,td{border:1px solid #ddd6fe;padding:5px 8px;vertical-align:top}"
STAMP="printed $(TZ=America/New_York date '+%Y-%m-%d %H:%M') ET"
OPTS="$(FOOT_STAMP="$STAMP" python3 -I -c '
import base64, json, os
icon = ""
mark = "assets/psychedelicsinrecovery-favicon.png"   # the fellowship\x27s own logo on a clear ground, as in its other printing repositories
if os.path.exists(mark):
    icon = "<img src=\x27data:image/png;base64,%s\x27 style=\x27height:10px\x27>" % base64.b64encode(open(mark, "rb").read()).decode()
foot = ("<div style=\x27width:100%;box-sizing:border-box;font-size:7px;color:#3b1f6e;font-family:Helvetica,Arial,sans-serif;padding:0 0.6in;display:flex;align-items:center\x27>"
        "<span style=\x27flex:1;display:flex;align-items:center;gap:5px\x27>" + icon + "<span>psychedelicsinrecovery &middot; gallery</span></span>"
        "<span style=\x27flex:1;text-align:center\x27>page <span class=\x27pageNumber\x27></span> of <span class=\x27totalPages\x27></span></span>"
        "<span style=\x27flex:1;text-align:right\x27>" + os.environ["FOOT_STAMP"] + "</span></div>")
print(json.dumps({"format": "Letter", "printBackground": True, "displayHeaderFooter": True, "headerTemplate": "<span></span>",
                  "footerTemplate": foot, "margin": {"top": "0.6in", "bottom": "0.6in", "left": "0.6in", "right": "0.6in"}}))
')"
one () {
  perl -e 'alarm 150; exec @ARGV' $MD2PDF "$1" --basedir "$PWD" --css "$CSS" \
    --launch-options '{"args":["--no-sandbox","--force-prefers-reduced-motion"]}' --pdf-options "$OPTS" </dev/null >/dev/null
}
[ "$#" -gt 0 ] || set -- walkthroughs/*.md
for f in "$@"; do
  one "$f" || { echo "render stalled or failed; trying once more" >&2; one "$f"; }
  echo "${f%.md}.pdf"
done
