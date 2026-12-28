"""Build data/areas.json: the collectibles and songs of each ちほー (area).

Usage: python3 scripts/areas.py DIR > data/areas.json

DIR holds LXNS's public lists (https://maimai.lxns.net/api/v0/maimai/...), saved as
genres.json (collection-genre/list), icons.json, plates.json, frames.json, trophies.json
({type}/list) and songs.json (song/list). LXNS is a CN score site, so this is the CN
version's data; area names are the Japanese ones.

How each thing is put in an area:
- icons: their genre is the area.
- titles (trophies): the area named in the text ("BLACK ROSEちほー3のキャラクターを…");
  else the area of the icons with the same id block (id // 100), since a character's
  title and icon share ids (title 101 "でらっくま 推し", icon 101 "でらっくま").
- plates, frames: the area named in the name or text.
- songs: their map, a Chinese area name, through the genre list's Chinese titles.
Text matches take the longest area name, so "ちほー10" wins over "ちほー1".

Output: {"areas": [{"name", "date", "collab", "songs": [title], "icon": [[id, name, how]],
"plate": [...], "frame": [...], "title": [[name, colour, how]]}]}, newest area first.
"""

import json
import re
import sys
import unicodedata
from pathlib import Path


def norm(s):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', s or '')).lower()


def load(d, name):
    data = json.loads((d / name).read_text())
    return data if isinstance(data, list) else next(iter(data.values()))


def main():
    d = Path(sys.argv[1])
    genres = load(d, 'genres.json')
    icons, plates = load(d, 'icons.json'), load(d, 'plates.json')
    frames, trophies = load(d, 'frames.json'), load(d, 'trophies.json')
    songs = load(d, 'songs.json')

    areas = {}  # genre (JP name) -> area
    zh = {}  # Chinese name -> JP name
    for g in genres:
        if 'ちほー' in g['genre'] or '区域' in g['title']:
            areas[g['genre']] = {'name': g['genre'], 'order': g['id'], 'dates': [], 'genres': set(),
                                 'songs': [], 'icon': [], 'plate': [], 'frame': [], 'title': []}
            zh[g['title']] = g['genre']
    keys = sorted(((norm(a), a) for a in areas), key=lambda k: -len(k[0]))

    def named(*texts):
        t = '|'.join(norm(x) for x in texts)
        return next((a for k, a in keys if k in t), None)

    def add(area, kind, item, row):
        areas[area][kind].append(row)
        if kind != 'icon':  # an icon's genre is the area itself
            areas[area]['genres'].add(item.get('genre', ''))
        if item.get('release_date'):
            areas[area]['dates'].append(item['release_date'])

    block = {}  # id // 100 -> area, from the icons
    for i in icons:
        if i['genre'] in areas:
            add(i['genre'], 'icon', i, [i['id'], i['name'], i.get('description', '')])
            block.setdefault(i['id'] // 100, i['genre'])
    for kind, items in (('plate', plates), ('frame', frames)):
        for p in items:
            area = named(p['name'], p.get('description'))
            if area:
                add(area, kind, p, [p['id'], p['name'], p.get('description', '')])
    for t in trophies:
        if 'ちほー' not in t.get('genre', ''):
            continue
        area = named(t.get('description')) or block.get(t['id'] // 100)
        if area:
            add(area, 'title', t, [t['name'], t.get('color', ''), t.get('description', '')])
    for s in songs:
        # Sub-areas ("大都会区域2 イーシュ襲来") fall back to the area before the space.
        m = s.get('map')
        area = m and (zh.get(m) or zh.get(m.split(' ')[0]) or named(m.replace('区域', 'ちほー')))
        if area:
            areas[area]['songs'].append(s['title'])

    out = []
    for a in areas.values():
        if not (a['icon'] or a['plate'] or a['frame'] or a['title'] or a['songs']):
            continue
        a['date'] = min(a.pop('dates'), default='')
        # Collab areas: LXNS files their plates, frames and titles under イベントちほー only.
        # SEGA's own use オリジナルちほー, or a genre of their own (月面ちほー).
        genres = {g for g in a.pop('genres') if 'ちほー' in g}
        a['collab'] = genres == {'イベントちほー'}
        out.append(a)
    out.sort(key=lambda a: (a['date'], a['order']), reverse=True)
    for a in out:
        del a['order']
    json.dump({'areas': out}, sys.stdout, ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
