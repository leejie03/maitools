"""Build data/region-dates.json: when each area ran in Japan, the international version and China.

Usage: python3 scripts/region_dates.py > data/region-dates.json

Reads the per-version "Areas" pages of SilentBlue.RemyWiki (https://silentblue.remywiki.com/,
a community wiki), e.g. maimai_DX:PRiSM_PLUS/Areas. Each area there has "Date added" (a
regular area: one date) or "Dates available" (a time-limited area: from ~ to), per region:
Japan, Asia (the international version) and China. It reads the page HTML, so a change in
the wiki's layout can break it; update-data.sh then keeps the last file.

Output: {name: {"jp"|"ww"|"cn": [[start, end], ...]}}. Dates are "YYYY-MM-DD"; end is ""
for a regular area.
"""

import html
import json
import re
import sys
import time
import urllib.request

WIKI = 'https://silentblue.remywiki.com/'
FIRST = 'maimai_DX:1st/Areas'
REGION = {'Japan': 'jp', 'Asia': 'ww', 'China': 'cn'}
DATE = r'(\d{4})/(\d{1,2})/(\d{1,2})'
LINE = re.compile(DATE + r'(?:\s*[~～〜-]\s*' + DATE + r')?\s*\((Japan|Asia|China)\)')


def get(page):
    req = urllib.request.Request(WIKI + page, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=60) as res:
        return res.read().decode('utf-8', 'replace')


def text(fragment):
    fragment = re.sub(r'<br\s*/?>|</?(p|div|li|ul|tr|td|th)\b[^>]*>', '\n', fragment)
    return html.unescape(re.sub(r'<[^>]+>', '', fragment))


def ymd(y, m, d):
    return f'{y}-{int(m):02}-{int(d):02}' if y else ''


def areas(page):
    """(name, {region: [[start, end]]}) for each <h3> area with dates."""
    heads = list(re.finditer(r'<h([23])\b[^>]*>(.*?)</h\1>', page, flags=re.S))
    for i, m in enumerate(heads):
        if m.group(1) != '3':
            continue
        end = heads[i + 1].start() if i + 1 < len(heads) else len(page)
        body = text(page[m.end():end])
        # Only the date list, not the reward table under it
        body = body.split('No.')[0]
        dates = {}
        for y1, m1, d1, y2, m2, d2, region in LINE.findall(body):
            dates.setdefault(REGION[region], []).append([ymd(y1, m1, d1), ymd(y2, m2, d2)])
        if dates:
            yield text(m.group(2)).strip(), dates


def main():
    first = get(FIRST)
    # The version list at the top of each page; pages that don't exist yet are red links.
    pages = [FIRST] + [
        p for p in dict.fromkeys(re.findall(r'<a [^>]*href="' + re.escape(WIKI) + r'(maimai_DX:[^"#]+/Areas)"', first))
        if p != FIRST
    ]
    if not 0 < len(pages) <= 30:
        raise SystemExit(f'Found {len(pages)} area pages: the wiki layout may have changed.')
    out = {}
    for page in pages:
        time.sleep(1)  # one page a second: be gentle with the wiki
        try:
            got = get(page) if page != FIRST else first
        except Exception as e:  # one missing page shouldn't lose the rest
            print(f'{page}: {e}', file=sys.stderr)
            continue
        for name, dates in areas(got):
            for region, periods in dates.items():
                out.setdefault(name, {}).setdefault(region, []).extend(periods)
    if len(out) < 50:
        raise SystemExit(f'Found only {len(out)} areas: the wiki layout may have changed.')
    json.dump(out, sys.stdout, ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
