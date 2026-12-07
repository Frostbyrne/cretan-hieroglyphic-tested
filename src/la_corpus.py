"""Canonical Linear A corpus builder.

Input : data/lineara.json (parsed from lineara.xyz, public domain; transcriptions follow GORILA)
Output: data/corpus.jsonl  - one inscription per line with typed tokens
        data/words.tsv     - every phonetic word token (inscription, position, signs, LB-value transliteration)

Sign identity comes from the Unicode character name (LINEAR A SIGN ABnnn / Annn), so no reading is
taken from any editor's transliteration.  Linear B phonetic values are attached ONLY as a separate field.
"""
import json, re, sys, unicodedata as ud, collections, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# Standard Linear B values of the AB (shared) syllabograms.  (Ventris-Chadwick grid, Docs2)
LB = {1:'da',2:'ro',3:'pa',4:'te',5:'to',6:'na',7:'di',8:'a',9:'se',10:'u',11:'po',12:'so',13:'me',
      14:'do',15:'mo',16:'qa',17:'za',20:'zo',21:'qi',23:'mu',24:'ne',25:'a2',26:'ru',27:'re',28:'i',
      29:'pu2',30:'ni',31:'sa',32:'qo',33:'ra3',36:'jo',37:'ti',38:'e',39:'pi',40:'wi',41:'si',42:'wo',
      43:'ai',44:'ke',45:'de',46:'je',48:'nwa',50:'pu',51:'du',52:'no',53:'ri',54:'wa',55:'nu',56:'pa3',
      57:'ja',58:'su',59:'ta',60:'ra',61:'o',62:'pte',64:'swi',65:'ju',66:'ta2',67:'ki',68:'ro2',
      69:'tu',70:'ko',71:'dwe',72:'pe',73:'mi',74:'ze',75:'we',76:'ra2',77:'ka',78:'qe',80:'ma',81:'ku',
      85:'au',87:'twe',90:'dwo',91:'two'}

FRAC = {'A701':'A','A702':'B','A703':'D','A704':'E','A705':'F','A706':'H','A707':'J','A708':'K',
        'A709':'L','A709-2':'L2','A709-3':'L3','A709-4':'L4','A709-6':'L6','A710':'W','A711':'X',
        'A712':'Y','A713':'OMEGA','A714':'ABB','A715':'BB','A717':'DD','A726':'EYYY','A732':'JE'}

NUMWORDS = {'ONE':1,'TWO':2,'THREE':3,'FOUR':4,'FIVE':5,'SIX':6,'SEVEN':7,'EIGHT':8,'NINE':9,
            'TEN':10,'TWENTY':20,'THIRTY':30,'FORTY':40,'FIFTY':50,'SIXTY':60,'SEVENTY':70,'EIGHTY':80,
            'NINETY':90,'ONE HUNDRED':100,'TWO HUNDRED':200,'THREE HUNDRED':300,'FOUR HUNDRED':400,
            'FIVE HUNDRED':500,'SIX HUNDRED':600,'SEVEN HUNDRED':700,'EIGHT HUNDRED':800,
            'NINE HUNDRED':900,'ONE THOUSAND':1000,'TWO THOUSAND':2000,'THREE THOUSAND':3000,
            'FOUR THOUSAND':4000,'FIVE THOUSAND':5000,'SIX THOUSAND':6000,'SEVEN THOUSAND':7000,
            'EIGHT THOUSAND':8000,'NINE THOUSAND':9000,'TEN THOUSAND':10000}

LACUNA = '\U0001076b'   # lineara.xyz private marker for a damaged / illegible sign


def classify(ch):
    """Return (kind, sign_id, extra) for a single code point."""
    if ch == LACUNA:
        return ('lac', '?', None)
    try:
        n = ud.name(ch)
    except ValueError:
        return ('other', 'U+%X' % ord(ch), None)
    if n.startswith('AEGEAN NUMBER '):
        return ('num', None, NUMWORDS.get(n[len('AEGEAN NUMBER '):]))
    if n.startswith('AEGEAN WORD SEPARATOR'):
        return ('sep', None, None)
    if n.startswith('LINEAR A SIGN '):
        sid = n[len('LINEAR A SIGN '):].split(' ')[0]
        if sid in FRAC:
            return ('frac', FRAC[sid], None)
        m = re.fullmatch(r'AB0*(\d+)([A-Z]?)', sid)
        if m and m.group(2) in ('F', 'M'):
            return ('logo', sid, None)                    # sexed animal logograms (*21F OVISf, *22M CAPm ...)
        if m and int(m.group(1)) <= 91:
            k = int(m.group(1))
            return ('syl', 'AB%02d' % k, LB.get(k))       # LB value may be None (*18, *34 ...)
        if re.fullmatch(r'A3\d\d[A-Z]?', sid):
            return ('syl', sid, None)                     # unvalued Linear-A-only syllabogram/sign
        return ('logo', sid, None)                        # logograms, vessels, ligatures, A8xx
    return ('other', n, None)


# Tsirkas 2026 (corpus-validation-for-undeciphered-scripts-linear-a, item D4): the Douros tabulation
# behind lineara.xyz inverts AB21 (OVIS) and AB22 (CAP) in these documents; SigLA agrees with Younger
# at 15/15 checkable sites.  PH(?)31a/b are not in SigLA and are left as published (flagged).
AB21_22_SWAP = {'HT132', 'HT136a', 'HT20', 'HT38', 'HT64', 'KH6', 'KN28a', 'KNWc29', 'ZA22', 'ZA26a',
                'ZA26b', 'ZA9'}
_SWAP = {}
for _c in range(0x10600, 0x10780):
    _n = ud.name(chr(_c), '')
    for _a, _b in (('AB021', 'AB022'), ('AB022', 'AB021')):
        if _n.startswith('LINEAR A SIGN ' + _a):
            _t = _n.replace(_a, _b)
            try: _SWAP[chr(_c)] = ud.lookup(_t)
            except KeyError: pass


def tokenize(rec):
    toks = []
    items = rec['words'] or []
    if rec['name'] in AB21_22_SWAP:
        items = [''.join(_SWAP.get(c, c) for c in it) for it in items]
    for item in items:
        if item == '\n':
            toks.append({'t': 'nl'}); continue
        chars = [classify(c) for c in item if not c.isspace()]
        if not chars:
            continue
        kinds = {k for k, _, _ in chars}
        if kinds <= {'num'}:
            toks.append({'t': 'num', 'v': sum(x or 0 for _, _, x in chars)}); continue
        if kinds <= {'frac'}:
            toks.append({'t': 'frac', 'v': '+'.join(s for _, s, _ in chars)}); continue
        if kinds <= {'sep'}:
            toks.append({'t': 'sep'}); continue
        if kinds <= {'syl', 'lac'} and 'syl' in kinds:
            signs = [s for _, s, _ in chars]
            vals = [(v if v else s) if k == 'syl' else '?' for k, s, v in chars]
            toks.append({'t': 'word', 's': signs, 'tr': '-'.join(vals).lower(),
                         'damaged': 'lac' in kinds})
            continue
        # mixed: logograms possibly with numerals/fractions/syllabic adjuncts
        toks.append({'t': 'logo', 's': [s if s else k for k, s, _ in chars],
                     'kinds': [k for k, _, _ in chars]})
    return toks


def main():
    recs = json.load(open(os.path.join(ROOT, 'data', 'lineara.json'), encoding='utf-8'))
    out = open(os.path.join(ROOT, 'data', 'corpus.jsonl'), 'w', encoding='utf-8')
    wout = open(os.path.join(ROOT, 'data', 'words.tsv'), 'w', encoding='utf-8')
    wout.write('inscription\tsite\tsupport\tpos\tsigns\ttranslit\tdamaged\n')
    stats = collections.Counter()
    for r in recs:
        toks = tokenize(r)
        meta = {k: r.get(k) for k in ['name', 'site', 'support', 'context', 'scribe', 'findspot']}
        out.write(json.dumps({**meta, 'tokens': toks}, ensure_ascii=False) + '\n')
        for i, t in enumerate(toks):
            stats[t['t']] += 1
            if t['t'] == 'word':
                stats['syl_tokens'] += len(t['s'])
                wout.write('\t'.join([r['name'], r['site'] or '', r['support'] or '', str(i),
                                      ' '.join(t['s']), t['tr'], str(int(t['damaged']))]) + '\n')
    print(len(recs), 'inscriptions;', dict(stats))


if __name__ == '__main__':
    main()
