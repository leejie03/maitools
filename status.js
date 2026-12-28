// The data sources and how they are doing, from data/status.json (written by the daily
// update, scripts/status.py). Shared by the home page (one summary line) and status.html.

export const FILES = [
  { file: 'sega.json', what: 'Song list (JP)', source: 'SEGA', url: 'https://maimai.sega.jp/', page: 'Songs' },
  {
    file: 'cn.json',
    what: 'Song list (CN)',
    source: 'diving-fish',
    url: 'https://www.diving-fish.com/maimaidx/prober/',
    page: 'Songs',
  },
  {
    file: 'jp.json',
    what: 'JP internal levels',
    source: 'DXRating, checked against arcade-songs',
    url: 'https://dxrating.net/',
    page: 'Songs, DX rating',
  },
  { file: 'info.json', what: 'Song details', source: 'DXRating', url: 'https://dxrating.net/', page: 'Songs' },
  {
    file: 'areas.json',
    what: 'Areas and collectibles',
    source: 'LXNS',
    url: 'https://maimai.lxns.net/',
    page: 'Areas',
  },
  {
    file: 'jp-status.json',
    what: 'JP status of collab areas',
    source: 'gamerch maimai wiki',
    url: 'https://gamerch.com/maimai/533627',
    page: 'Areas',
  },
  {
    file: 'region-dates.json',
    what: 'Area dates (JP, WW, CN)',
    source: 'SilentBlue.RemyWiki',
    url: 'https://silentblue.remywiki.com/maimai_DX:Area',
    page: 'Areas',
    // It blocks GitHub's servers, so the daily run can't read it: refreshed by hand.
    byHand: true,
  },
];

const DAY = 864e5;

// "3 hours ago", "2 days ago"
export function ago(iso, now = Date.now()) {
  if (!iso) return 'never';
  const s = Math.max(0, (now - new Date(iso)) / 1000);
  if (s < 90) return 'just now';
  if (s < 5400) return `${Math.round(s / 60)} minutes ago`;
  if (s < 129600) return `${Math.round(s / 3600)} hours ago`;
  return `${Math.round(s / 86400)} days ago`;
}
export const ymd = (iso) => (iso ? iso.slice(0, 10).replaceAll('-', '.') : '–');

// One file's state: { level: 'ok' | 'warn' | 'bad' | 'info', label }.
export function state(meta, info, now = Date.now()) {
  if (!info) return { level: 'info', label: 'Not checked yet' };
  const okAge = info.lastOk ? (now - new Date(info.lastOk)) / DAY : Infinity;
  if (info.result !== 'kept') return { level: 'ok', label: info.result === 'updated' ? 'Working, updated' : 'Working' };
  if (meta.byHand) return { level: okAge > 90 ? 'warn' : 'info', label: 'Refreshed by hand' };
  return okAge > 7
    ? { level: 'bad', label: 'Failing, showing old data' }
    : { level: 'warn', label: 'Failed, showing older data' };
}

// The whole picture in one line, for the home page and the top of the status page.
export function summary(status, now = Date.now()) {
  const states = FILES.map((m) => state(m, status.files?.[m.file], now));
  const bad = states.filter((s) => s.level === 'bad').length;
  const warn = states.filter((s) => s.level === 'warn').length;
  const stale = !status.checked || now - new Date(status.checked) > 2 * DAY;
  const when = `checked ${ago(status.checked, now)}`;
  if (stale) return { level: 'bad', text: `The daily update hasn't run lately: ${when}` };
  if (bad) return { level: 'bad', text: `${bad} ${bad > 1 ? 'sources are' : 'source is'} failing · ${when}` };
  if (warn) return { level: 'warn', text: `${warn} ${warn > 1 ? 'sources' : 'source'} failed on the last run · ${when}` };
  return { level: 'ok', text: `All sources working · ${when}` };
}
