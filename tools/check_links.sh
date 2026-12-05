#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyleft 🄯 2026 ISL and contributors
# Check every external link in handbook/ and the root *.md files (README, CONTRIBUTING, ...).
# Markdown links and bare URLs are both found. Writes link-report.tsv:
#   STATUS<TAB>FINAL_URL<TAB>URL<TAB>PAGES
# Status 000 = no connection after 3 tries; 429 = rate limited after 3 tries (reported as SKIP). Status SKIP = URL is listed in
# tools/link-allowlist.txt (sites that block bots; open those in a browser).
# ALLOWLIST=0 ignores the allowlist (use it locally to check the sites GitHub cannot reach).
# Exit code 1 if any link is neither 200 nor SKIP.
set -euo pipefail
cd "$(dirname "$0")/.."

JOBS="${JOBS:-8}"
files=$(find handbook -name '*.md'; ls ./*.md | sed 's#^\./##')
export files
urls=$(mktemp); trap 'rm -f "$urls"' EXIT

# The feedback buttons that tools/disclaimer.py adds (new issue, edit), and example/placeholder hosts, are skipped.
# shellcheck disable=SC2086
grep -ohE 'https?://[^][:space:])<>"'"'"'`]+' $files \
  | sed -E 's/[.,;:!?*_]+$//' \
  | grep -vE '^https://github\.com/FreeXYZ-HalfPI/[^/]+/(issues/new\?|edit/main/)' \
  | grep -vE '^https?://(localhost|127\.0\.0\.1|example\.(com|org)|[^/]*\.example)(/|:|$)' \
  | sort -u > "$urls"

check() {
  local u="$1" out="" code="000" pages p
  for try in 1 2 3; do
    out=$(curl -s -o /dev/null -L --max-redirs 8 --max-time 30 --connect-timeout 8 \
      -A 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156 Safari/537.36' \
      -H 'Accept-Language: de,en;q=0.8' -w '%{http_code}\t%{url_effective}' "$u" || true)
    code="${out%%$'\t'*}"
    # only "no connection" (000) and rate limiting (429) are retried; other HTTP answers are final
    [ "$code" != "000" ] && [ "$code" != "429" ] && break
    sleep $((try * 2))
  done
  [ -n "$out" ] || out=$'000\t'"$u"
  # 429 after 3 tries = the site rate-limits GitHub's runners (instagram.com, github.com): blocked, not broken
  if [ "$code" = "429" ] && [ "${ALLOWLIST:-1}" != "0" ]; then
    out="SKIP"$'\t'"${out#*$'\t'}"
  elif [ "$code" != "200" ] && [ "${ALLOWLIST:-1}" != "0" ]; then
    while IFS= read -r p; do
      case "$p" in ''|'#'*) continue ;; esac
      if [[ "$u" == "$p"* ]]; then out="SKIP"$'\t'"${out#*$'\t'}"; break; fi
    done < tools/link-allowlist.txt
  fi
  # shellcheck disable=SC2086
  pages=$(grep -lF "$u" $files | sed 's#^handbook/##' | tr '\n' ' ')
  printf '%s\t%s\t%s\n' "$out" "$u" "$pages"
}
export -f check

xargs -P "$JOBS" -I{} bash -c 'check "$@"' _ {} < "$urls" | sort > link-report.tsv
echo "Checked $(wc -l < link-report.tsv) links -> link-report.tsv ($(awk -F'\t' '$1=="SKIP"' link-report.tsv | wc -l) allowlisted)"
bad=$(awk -F'\t' '$1 != "200" && $1 != "SKIP"' link-report.tsv)
if [ -n "$bad" ]; then echo "$bad"; exit 1; fi
