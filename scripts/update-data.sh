#!/bin/sh
# Download the song data into data/. Run from anywhere: sh scripts/update-data.sh
# The daily GitHub Actions workflow runs this too.
#
# Every source is optional: if a download fails or its data looks broken, the last file in
# data/ stays. Each result goes into data/status.json (scripts/status.py) for the status page.
set -eu
cd "$(dirname "$0")/.."
mkdir -p data
tmp=$(mktemp -d)
: >"$tmp/status.tsv"
finish() {
  python3 scripts/status.py "$tmp/status.tsv" || echo "Could not write data/status.json."
  rm -rf "$tmp"
}
trap finish EXIT
get() { curl -sfL -m 60 -A "Mozilla/5.0" -o "$1" "$2"; }
valid() { python3 -c "import json, sys; json.load(open(sys.argv[1]))" "$1" 2>/dev/null; }
# note FILE RESULT MESSAGE: RESULT is updated, unchanged or kept (the old file stays).
note() {
  printf '%s\t%s\t%s\n' "$1" "$2" "$3" >>"$tmp/status.tsv"
  echo "$1: $2${3:+ ($3)}"
}
# put NEW FILE [MESSAGE]: replace data/FILE with NEW, noting whether it changed.
put() {
  if cmp -s "$1" "data/$2"; then r=unchanged; else r=updated; fi
  mv "$1" "data/$2"
  note "$2" "$r" "${3:-}"
}
# The last line a failed script printed, as the reason.
why() { tail -n 1 "$tmp/err" 2>/dev/null | cut -c 1-200; }

# SEGA (JP song list) and diving-fish (CN song list).
if get "$tmp/sega.json" https://maimai.sega.jp/data/maimai_songs.json && valid "$tmp/sega.json"; then
  put "$tmp/sega.json" sega.json
else
  note sega.json kept "SEGA's song list could not be downloaded or read"
fi
if get "$tmp/cn.json" https://www.diving-fish.com/api/maimaidxprober/music_data && valid "$tmp/cn.json"; then
  put "$tmp/cn.json" cn.json
else
  note cn.json kept "diving-fish's song list could not be downloaded or read"
fi
# When the data was last checked, for the "checked" date on the song list.
printf '{"checked":"%s"}\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >data/checked.json

# JP internal levels (DXRating, checked against arcade-songs and diving-fish), and song
# details for the info panel (BPM, version, designers, note counts, chart tags).
if get "$tmp/dxdata.json" https://miruku.dxrating.net/api/v1/dxdata; then
  zeta=""
  get "$tmp/zeta.json" https://dp4p6x0xfi5o9.cloudfront.net/maimai/data.json ||
    zeta="no arcade-songs data: fewer internal levels are confirmed"
  if python3 scripts/jp_levels.py "$tmp/dxdata.json" "$tmp/zeta.json" data/cn.json >"$tmp/jp.json" 2>"$tmp/err"; then
    put "$tmp/jp.json" jp.json "$zeta"
  else
    note jp.json kept "$(why)"
  fi
  if python3 scripts/song_info.py "$tmp/dxdata.json" >"$tmp/info.json" 2>"$tmp/err"; then
    put "$tmp/info.json" info.json
  else
    note info.json kept "$(why)"
  fi
else
  note jp.json kept "DXRating could not be downloaded"
  note info.json kept "DXRating could not be downloaded"
fi

# Areas and their collectibles (LXNS, CN version).
lx=https://maimai.lxns.net/api/v0/maimai
if get "$tmp/genres.json" "$lx/collection-genre/list" &&
  get "$tmp/icons.json" "$lx/icon/list" &&
  get "$tmp/plates.json" "$lx/plate/list" &&
  get "$tmp/frames.json" "$lx/frame/list" &&
  get "$tmp/trophies.json" "$lx/trophy/list" &&
  get "$tmp/songs.json" "$lx/song/list?all=true"; then
  if python3 scripts/areas.py "$tmp" >"$tmp/areas.json" 2>"$tmp/err"; then
    put "$tmp/areas.json" areas.json
  else
    note areas.json kept "$(why)"
  fi
else
  note areas.json kept "LXNS could not be downloaded"
fi

# JP status of event (collab) areas: running, rerun or over, with dates (the gamerch wiki).
if python3 scripts/jp_status.py >"$tmp/jp-status.json" 2>"$tmp/err"; then
  put "$tmp/jp-status.json" jp-status.json
else
  note jp-status.json kept "$(why)"
fi

# When each area ran in JP, the international version (WW) and CN (RemyWiki). It blocks
# GitHub's servers (HTTP 403), so on the daily run this keeps the file refreshed by hand.
if python3 scripts/region_dates.py >"$tmp/region-dates.json" 2>"$tmp/err"; then
  put "$tmp/region-dates.json" region-dates.json
else
  note region-dates.json kept "$(why)"
fi
