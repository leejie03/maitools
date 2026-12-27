"""Build data/info.json: song details for the song list's info panel.

Usage: python3 scripts/song_info.py DXDATA > data/info.json

DXDATA is DXRating's dxdata (https://miruku.dxrating.net/api/v1/dxdata). Utage is left out,
as on the song list.

Output:
{"tags": [[name, group, colour, description], ...],   # DXRating's chart tags, in English
 "songs": [[title, artist, bpm, {"DX" | "STD": [version, release date, servers, charts]}]]}
where charts has one entry per difficulty, basic to re:master, each null or
[designer, [tap, hold, slide, touch, break], [tag index, ...]]. A chart type's version,
release date and servers are those of its basic chart (or its first one).
"""

import json
import sys

DIFFS = ['basic', 'advanced', 'expert', 'master', 'remaster']
TYPES = {'dx': 'DX', 'std': 'STD'}
NOTES = ['tap', 'hold', 'slide', 'touch', 'break']
SERVERS = {'jp': 'JP', 'intl': 'Intl', 'usa': 'USA', 'cn': 'CN'}


def main():
    data = json.load(open(sys.argv[1]))
    groups = {g['id']: g for g in data.get('tagGroups', [])}
    tags, tag_index = [], {}
    for t in data.get('tags', []):
        tag_index[t['id']] = len(tags)
        group = groups.get(t.get('group_id')) or {}
        tags.append([t['localized_name'].get('en', ''),
                     (group.get('localized_name') or {}).get('en', ''),
                     group.get('color', ''),
                     (t.get('localized_description') or {}).get('en', '')])
    sheet_tags = {}
    for ts in data.get('tagSongs', []):
        if ts['tag_id'] in tag_index:
            k = (ts['song_id'], ts['sheet_type'], ts['sheet_difficulty'])
            sheet_tags.setdefault(k, []).append(tag_index[ts['tag_id']])

    songs = []
    for s in data['songs']:
        types = {}
        for t, name in TYPES.items():
            sheets = {h['difficulty']: h for h in s['sheets'] if h['type'] == t}
            if not sheets:
                continue
            first = sheets.get('basic') or next(iter(sheets.values()))
            charts = []
            for d in DIFFS:
                h = sheets.get(d)
                if not h:
                    charts.append(None)
                    continue
                counts = h.get('noteCounts') or {}
                designer = h.get('noteDesigner') or ''
                charts.append([
                    '' if designer == '-' else designer,
                    [counts.get(n) for n in NOTES] if counts.get('total') else None,
                    sorted(set(sheet_tags.get((s['id'], t, d), []))),
                ])
            while charts and charts[-1] is None:
                charts.pop()
            types[name] = [first.get('version') or s.get('version') or '',
                           first.get('releaseDate') or '',
                           [SERVERS[x] for x in SERVERS if x in (first.get('serverIds') or [])],
                           charts]
        if types:
            songs.append([s['title'], s['artist'], s.get('bpm'), types])
    json.dump({'tags': tags, 'songs': songs}, sys.stdout, ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
