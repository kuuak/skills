#!/usr/bin/env bash
# Render a report HTML to a PDF beside it, then each page to a PNG for checking.
# Usage: render.sh <report.html> [png-dir]
#
# A report whose @font-face reads url("instrument-sans.woff2") gets the house
# font inlined from fonts/ at render time, in a temporary copy beside the HTML:
# the HTML itself stays small and keeps the plain url.
set -euo pipefail

skill_dir="$(cd "$(dirname "$0")" && pwd)"
html="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
pdf="${html%.html}.pdf"
png_dir="${2:-$(mktemp -d)}"
chrome="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
profile="$(mktemp -d)"
source_html="$html"
inlined=""
trap 'rm -rf "$profile" ${inlined:+"$inlined"}' EXIT

if grep -q 'url("instrument-sans.woff2")' "$html"; then
  inlined="$(dirname "$html")/.$(basename "${html%.html}").render.html"
  FONT="$skill_dir/fonts/InstrumentSans-Variable.woff2" perl -MMIME::Base64 -pe '
    BEGIN { open my $f, "<:raw", $ENV{FONT} or die "$ENV{FONT}: $!\n"; local $/; $b64 = encode_base64(<$f>, "") }
    s/url\("instrument-sans\.woff2"\)/url(data:font\/woff2;base64,$b64)/g' "$html" > "$inlined"
  source_html="$inlined"
fi

"$chrome" --headless=new --disable-gpu --no-pdf-header-footer \
  --user-data-dir="$profile" --print-to-pdf="$pdf" "file://$source_html" 2>/dev/null

mkdir -p "$png_dir"
rm -f "$png_dir"/page-*.png
if command -v pdftoppm >/dev/null; then
  pdftoppm -png -r 100 "$pdf" "$png_dir/page"
else
  swift "$skill_dir/pages.swift" "$pdf" "$png_dir"
fi

echo "pdf: $pdf"
echo "pages: $(ls "$png_dir"/page-*.png | wc -l | tr -d ' ') in $png_dir"
