"""Cut the symbols font (fonts/symbols-*.woff2) that song titles and artists use for ☆♥♪✪ and
the like, so they look the same on every device.

Usage: python3 scripts/symbols_font.py NotoSansJP[wght].ttf NotoSansSymbols2-Regular.ttf

Needs fonttools and brotli (pip install fonttools brotli). The two fonts are from
https://github.com/google/fonts (ofl/notosansjp, ofl/notosanssymbols2), SIL Open Font License.
Only the symbols in the song data (data/*.json) and a few likely ones (EXTRA) go in, to keep
the files small: run it again when a new song brings a new symbol. Noto Sans JP gives each
symbol it has, in all weights; Noto Sans Symbols 2 the rest (✪…), in one. Prints the
unicode-range of each file, for the @font-face rules in shared.css.
"""

import glob
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

# Symbol blocks, not letters: † ‡ ※ ⁂, arrows, maths, circled numbers, shapes, misc symbols,
# dingbats, ⤴ ⤵.
WANTED = [
    (0x2020, 0x2021), (0x203B, 0x203B), (0x2042, 0x2042), (0x2190, 0x21FF), (0x2200, 0x22FF),
    (0x2460, 0x24FF), (0x25A0, 0x25FF), (0x2600, 0x26FF), (0x2700, 0x27BF), (0x2934, 0x2935),
]


EXTRA = '←↓♀♠♤♢♦♧♫♬♯◇●□■▲▼※✿❤'


def ranges(codes):
    """Code points as a CSS unicode-range: U+2190-2199, U+21D2, ..."""
    out, codes = [], sorted(codes)
    start = prev = codes[0]
    for c in codes[1:] + [None]:
        if c is not None and c == prev + 1:
            prev = c
            continue
        out.append(f'U+{start:X}' if start == prev else f'U+{start:X}-{prev:X}')
        if c is not None:
            start = prev = c
    return ', '.join(out)


def main(jp_path, sym_path):
    root = Path(__file__).resolve().parent.parent
    text = EXTRA + ''.join(Path(f).read_text(encoding='utf-8') for f in glob.glob(str(root / 'data/*.json')))
    wanted = {ord(ch) for ch in text if any(a <= ord(ch) <= b for a, b in WANTED)}
    out_dir = root / 'fonts'
    out_dir.mkdir(exist_ok=True)
    left = set(wanted)
    for path, name in ((jp_path, 'symbols-jp'), (sym_path, 'symbols-2')):
        have = set(TTFont(path).getBestCmap()) & left
        if not have:
            continue
        left -= have
        options = subset.Options()
        options.flavor = 'woff2'
        options.layout_features = ['*']  # palt, so they set like the text around them
        options.name_IDs = ['*']
        options.notdef_outline = True
        font = subset.load_font(path, options)
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=have)
        subsetter.subset(font)
        out = out_dir / f'{name}.woff2'
        subset.save_font(font, str(out), options)
        print(f'{out.name}: {"".join(map(chr, sorted(have)))}, {out.stat().st_size} bytes')
        print(f'  unicode-range: {ranges(have)};')
    if left:
        print('In neither font:', ''.join(map(chr, sorted(left))))


if __name__ == '__main__':
    main(*sys.argv[1:3])
