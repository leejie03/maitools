# maitools

maimai DX tools: a searchable list of every chart and its levels, and a DX rating calculator.
https://leejie03.github.io/maitools/

- Song data comes from SEGA's official Japanese song list. Utage charts are left out.
- "CN" shows whether a chart is on the Chinese server, based on the diving-fish song list.
- Each level shows its internal level underneath (e.g. 14+ → 14.8). It is left blank when it isn't known.
- Internal levels come from [DXRating](https://dxrating.net) (JP): Data from DXRating (dxrating.net). DXRating fills unknown ones with the lowest value the level allows, so such a value is kept only when [arcade-songs](https://arcade-songs.zetaraku.dev/maimai/) or diving-fish agrees (`scripts/jp_levels.py` builds `data/jp.json`). Charts DXRating doesn't know use the diving-fish (CN) value where the CN level matches JP's.
- The level range filter shows charts that have one difficulty in each range. With a mouse, levels are picked from dropdowns you can type into (Combobox); on touch screens, on wheels (Popover, Listbox and `bindScrollPicker`). Both are built with [ui-sdk](https://ui-sdk.dev). The funnel button next to the ranges switches their filtering off and on: off, every chart shows, and the ones in the ranges keep their dots.
- Search matches titles, artists and SEGA's sort reading, also in romaji or kana (`hanato`, `tizyou` = `chijou`). Artists match in romaji too (`kameria` finds かめりあ and Camellia).
- Cover images load from SEGA's maimai DX NET site (they are not stored in this repo).
- Bookmarks, level selections, the CN filter and the ranges' on/off switch are saved in your browser. Bookmarks mode shows every bookmark; ones outside the level ranges show without range dots.
- Tap a song's cover or title for its details: BPM, version, release date, category, servers (JP/Intl/USA/CN), and for each chart its designer, note counts and DXRating's community chart tags (hover a tag for what it means). In card view a double tap still bookmarks. `scripts/song_info.py` builds `data/info.json` from DXRating's data; the page loads it the first time a song is opened.
- `rating.html` (the bar-chart icon under each song's star) shows the DX rating each rank (AAA to SSS+) gives on a chart: internal level × achievement × rank factor, rounded down. Charts without a known internal level show the range their shown level allows.
- `areas.html` lists every ちほー (area), newest first. Collab areas carry a "Collab" tag, and All / SEGA / Collab picks which to show (remembered per browser). An area counts as collab when LXNS files all its plates, frames and titles under イベントちほー. Each card has the area's frame picture as a faded backdrop (a small WebP from LXNS's image server). Open one to see its icons, name plates, frames, titles (with how to get each) and songs. Search finds areas by a character, collectible or song in them. The data comes from [LXNS](https://maimai.lxns.net/) (the CN version, 舞萌DX), grouped by area by `scripts/areas.py` into `data/areas.json`; the pictures load from LXNS's image server. LXNS lists no songs for some of the newest areas.
  Pick a difficulty to see its curve (rating against achievement, animated when switching) and its value at each rank. A second card works the other way round: enter a target rating to see the lowest achievement each internal level needs for it, and the lowest level at each rank. Choosing a song starts it at what that chart gives at 97%. The page also explains the formula at the bottom (math drawn with [KaTeX](https://katex.org), loaded only when that part is scrolled to).

`shared.js` and `shared.css` hold the code and styles both pages use.

A GitHub Actions workflow (`.github/workflows/update-data.yml`) publishes the site to GitHub Pages on every push and once a day (only the page files and `data/`, not this README or the scripts). Each run downloads the song data fresh (`scripts/update-data.sh`), including `data/jp.json` from DXRating and arcade-songs, and writes the time of the check to `data/checked.json`, which the song list shows as "checked". The data is committed only when it really changed; `checked.json` is never committed. To update the data locally, run `sh scripts/update-data.sh`.

To preview locally: `python3 -m http.server`, then open http://localhost:8000.
