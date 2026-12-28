#!/bin/sh
# Download the song data into data/. Run from anywhere: sh scripts/update-data.sh
# The daily GitHub Actions workflow runs this too.
set -eu
cd "$(dirname "$0")/.."
mkdir -p data
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
get() { curl -sfL -m 60 -A "Mozilla/5.0" -o "$1" "$2"; }

# SEGA (JP song list) and diving-fish (CN). Required: stop on a failed or broken download,
# so a bad file never replaces a good one.
get "$tmp/sega.json" https://maimai.sega.jp/data/maimai_songs.json
get "$tmp/cn.json" https://www.diving-fish.com/api/maimaidxprober/music_data
python3 -c "import json, sys; [json.load(open(f)) for f in sys.argv[1:]]" "$tmp/sega.json" "$tmp/cn.json"
mv "$tmp/sega.json" "$tmp/cn.json" data/
echo "Updated data/sega.json and data/cn.json."
# When the data was last checked, for the "checked" date on the song list.
printf '{"checked":"%s"}\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >data/checked.json

# JP internal levels (DXRating, checked against arcade-songs and diving-fish). Optional:
# if a download fails, the last data/jp.json stays.
if get "$tmp/dxdata.json" https://miruku.dxrating.net/api/v1/dxdata; then
  get "$tmp/zeta.json" https://dp4p6x0xfi5o9.cloudfront.net/maimai/data.json ||
    echo "No arcade-songs data: fewer internal levels are confirmed."
  if python3 scripts/jp_levels.py "$tmp/dxdata.json" "$tmp/zeta.json" data/cn.json >"$tmp/jp.json"; then
    mv "$tmp/jp.json" data/jp.json
    echo "Updated data/jp.json."
  else
    echo "Kept the old data/jp.json."
  fi
  # Song details for the info panel (BPM, version, designers, note counts, chart tags).
  if python3 scripts/song_info.py "$tmp/dxdata.json" >"$tmp/info.json"; then
    mv "$tmp/info.json" data/info.json
    echo "Updated data/info.json."
  else
    echo "Kept the old data/info.json."
  fi
else
  echo "No DXRating data: kept the old data/jp.json."
fi

# Areas and their collectibles (LXNS, CN version). Optional: if a download fails, the last
# data/areas.json stays.
lx=https://maimai.lxns.net/api/v0/maimai
if get "$tmp/genres.json" "$lx/collection-genre/list" &&
  get "$tmp/icons.json" "$lx/icon/list" &&
  get "$tmp/plates.json" "$lx/plate/list" &&
  get "$tmp/frames.json" "$lx/frame/list" &&
  get "$tmp/trophies.json" "$lx/trophy/list" &&
  get "$tmp/songs.json" "$lx/song/list?all=true" &&
  python3 scripts/areas.py "$tmp" >"$tmp/areas.json"; then
  mv "$tmp/areas.json" data/areas.json
  echo "Updated data/areas.json."
else
  echo "No LXNS data: kept the old data/areas.json."
fi

# JP status of event (collab) areas: running, rerun or over, with dates (the gamerch wiki).
# Optional: if the wiki can't be read, the last data/jp-status.json stays.
if python3 scripts/jp_status.py >"$tmp/jp-status.json"; then
  mv "$tmp/jp-status.json" data/jp-status.json
  echo "Updated data/jp-status.json."
else
  echo "Kept the old data/jp-status.json."
fi

# When each area ran in JP, the international version (WW) and CN (RemyWiki).
# Optional: if the wiki can't be read, the last data/region-dates.json stays.
if python3 scripts/region_dates.py >"$tmp/region-dates.json"; then
  mv "$tmp/region-dates.json" data/region-dates.json
  echo "Updated data/region-dates.json."
else
  echo "Kept the old data/region-dates.json."
fi
