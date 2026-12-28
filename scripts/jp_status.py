"""Build data/jp-status.json: which event (collab) areas are running, rerunning or over in JP.

Usage: python3 scripts/jp_status.py > data/jp-status.json

Reads the gamerch maimai wiki (https://gamerch.com/maimai/533627, "ちほー"), a community
wiki: the areas running now (with their 開催期間), the reruns, and the pages of ended event
areas it links to (one per version, each area with its 出現期間). It reads the page HTML, so
a change in the wiki's layout can break it; update-data.sh then keeps the last file.

Output: {"running": [[name, start, end]], "rerun": [[name, start, end]],
"ended": [[name, [[start, end], ...]]]}. Dates are "YYYY-MM-DD", or "" when the wiki gives
none.
"""

import html
import json
import re
import sys
import time
import urllib.request

MAIN = 'https://gamerch.com/maimai/533627'
PERIOD = re.compile(r'(\d{4})/(\d{1,2})/(\d{1,2})\s*[～~〜]\s*(?:(\d{4})/)?(\d{1,2})/(\d{1,2})')


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=60) as res:
        return res.read().decode('utf-8', 'replace')


def text(fragment):
    fragment = re.sub(r'<(script|style)\b.*?</\1>', '', fragment, flags=re.S)
    fragment = re.sub(r'<br\s*/?>|</?(p|div|li|tr|td|th)\b[^>]*>', '\n', fragment)
    return html.unescape(re.sub(r'<[^>]+>', '', fragment))


def periods(s):
    out = []
    for y1, m1, d1, y2, m2, d2 in PERIOD.findall(s):
        out.append([f'{y1}-{int(m1):02}-{int(d1):02}', f'{y2 or y1}-{int(m2):02}-{int(d2):02}'])
    return out


def sections(page, level):
    """(heading text, start, end) for each <hN> of this level, up to the next one."""
    heads = [(m.start(), m.end(), text(m.group(2)).strip())
             for m in re.finditer(rf'<h({level})\b[^>]*>(.*?)</h\1>', page, flags=re.S)]
    return [(t, e, heads[i + 1][0] if i + 1 < len(heads) else len(page))
            for i, (_, e, t) in enumerate(heads)]


def h2_section(page, title):
    for t, start, end in sections(page, 2):
        if t.startswith(title):
            return page[start:end]
    raise SystemExit(f'No "{title}" section on {MAIN}: the wiki layout may have changed.')


def areas_with_periods(fragment):
    """Each <h3> naming an area (…ちほー…), with the periods written under it."""
    out = []
    for name, start, end in sections(fragment, 3):
        if 'ちほー' in name:
            out.append([name, periods(text(fragment[start:end])[:400])])
    return out


def main():
    page = get(MAIN)
    running = [[n, *(p[0] if p else ['', ''])]
               for n, p in areas_with_periods(h2_section(page, 'イベントちほー(開催中)'))]

    rerun = []
    for line in text(h2_section(page, 'イベントちほー(復刻開催)')).splitlines():
        line = line.strip()
        if 'ちほー' not in line or line.startswith('現在'):
            continue
        p = periods(line)
        rerun.append([re.sub(r'\s*[(（].*$', '', line), *(p[0] if p else ['', ''])])

    # The section is the page's last, so it runs on into the footnotes and the side menu:
    # stop at the footnotes, and read at most 20 pages.
    ended = {}
    part = h2_section(page, '終了イベントちほー一覧').split('脚注')[0]
    links = list(dict.fromkeys(re.findall(r'href="(https://gamerch\.com/maimai/\d+)"', part)))
    if not 0 < len(links) <= 20:
        raise SystemExit(f'Found {len(links)} ended-area pages: the wiki layout may have changed.')
    for url in links:
        time.sleep(1)  # one page a second: be gentle with the wiki
        for name, p in areas_with_periods(get(url)):
            ended.setdefault(name, []).extend(p)

    if not running and not ended:
        raise SystemExit('Found no areas: the wiki layout may have changed.')
    json.dump({'running': running, 'rerun': rerun, 'ended': [[n, p] for n, p in ended.items()]},
              sys.stdout, ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
