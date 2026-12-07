"""Build data/ch_corpus.json from the kaphtor CH inscription layer (CC BY 4.0).
usage: python3 -I build_ch_corpus.py <kaphtor_inscriptions.json> <out.json>
Token scheme: CHnnn = CHIC sign (syllabogram 001-096 or logogram *1nn; 'bis' kept),
'X' = CHIC initial cross, 'NUM:n' numeral, 'FRAC:x' fraction sign, '?' lacuna/unread sign,
'|' = boundary between sign groups (space- or line-separated in CHIC) and between faces."""
import json, re, sys
FRAC = set('ΔΘΠΣΛϘ⋋∧ΓI∆')
DROP = re.compile(r'><|>\?|inf\.\s*mut\.|sup\.\s*mut\.|vestigia|vacat|deest|/')
CLASS = {'sceaux': 'seal', 'empreintes': 'sealing', 'archives': 'clay document', 'autres': 'other'}
def objclass(r):
    if r.get('category') in CLASS: return CLASS[r['category']]
    t = (r.get('object_type') or '').lower()
    if re.search(r'sealing|impression|noduli|nodule|roundel', t): return 'sealing'
    if re.search(r'seal|prism|pr of|cornelian|jasper|steatite|signet|ring', t): return 'seal'
    if re.search(r'bar|medallion|crescent|tablet|label|lame|cone', t): return 'clay document'
    return 'other'
def tokenize(seq):
    toks = []
    def push(t):
        if t == '?' and toks and toks[-1] == '?': return
        toks.append(t)
    s = DROP.sub(' ', seq)
    for group in re.split(r'\s+|\|', s):
        if not group: continue
        if toks and toks[-1] not in ('|', 'X'): toks.append('|')
        for part in group.split('-'):
            for m in re.finditer(r'\*?\d+(?:bis)?|[•\[\]⟦⟧]|Y+|X|[^\s\d\-•\[\]]', part):
                t = m.group(0)
                if re.fullmatch(r'\*\d+(bis)?', t): push('CH' + t[1:])
                elif re.fullmatch(r'0\d\d(bis)?', t) or ('-' in group and re.fullmatch(r'\d{3}', t)): push('CH' + t)
                elif t.isdigit(): push('NUM:' + t)
                elif t in ('•', '[', ']') or t.startswith('Y'): push('?')
                elif t == 'X': push('X')
                elif t in FRAC: push('FRAC:' + t)
                # ⟦⟧ erasure brackets and stray marks dropped
    while toks and toks[-1] == '|': toks.pop()
    # collapse '? | ?' (a single lacuna written as '[ ]')
    i = 0
    while i + 2 < len(toks):
        if toks[i] == '?' and toks[i+1] == '|' and toks[i+2] == '?': del toks[i+1:i+3]
        else: i += 1
    return toks
recs = json.load(open(sys.argv[1]))['records']
out = []
for r in recs:
    if r['id'] in ('ARCHANES_FORMULA', 'ARKALOCHORI_AXE'): continue
    faces = []
    for f in r.get('sign_sequences', []):
        q = f.get('sequence') or ''
        if f.get('state') not in ('signs', 'mixed', 'unknown', None) and not re.search(r'\d', q): continue
        if not re.search(r'\d|•|X|[ΔΘΠΣΛϘ⋋∧Γ∆]', q): continue
        tk = tokenize(q)
        if any(t.startswith(('CH', 'FRAC')) for t in tk) or '?' in tk:
            faces.append({'face': f.get('face'), 'raw': q, 'tokens': tk,
                          'direction_uncertain': '><' in q or '>?' in q})
    signs = []
    for fc in faces:
        if signs: signs.append('|')
        signs.extend(fc['tokens'])
    chic = r.get('chic_numbers') or []
    out.append({
        'id': ('CHIC ' + chic[0]) if chic else r.get('label') or r['id'],
        'source_id': r['id'],
        'layer': r.get('corpus_layer', 'chic'),
        'object': objclass(r),
        'object_type': r.get('object_type'),
        'material': r.get('material'),
        'site': r.get('site') or r.get('site_code'),
        'site_code': r.get('site_code'),
        'date': r.get('date'),
        'signs': signs,
        'faces': faces,
        'n_sign_tokens': sum(t.startswith('CH') for t in signs),
        'transcription_confidence': r.get('transcription_confidence'),
        'extraction_provenance': r.get('extraction_provenance'),
        'default_stats_excluded': r.get('default_stats_excluded', False),
    })
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
import collections
print('records', len(out), 'with_signs', sum(1 for o in out if o['n_sign_tokens']))
print('by object', collections.Counter(o['object'] for o in out))
print('by object (with signs)', collections.Counter(o['object'] for o in out if o['n_sign_tokens']))
print('by layer', collections.Counter(o['layer'] for o in out))
syl = collections.Counter(t for o in out if not o['default_stats_excluded'] for t in o['signs'] if re.fullmatch(r'CH0\d\d', t))
lg = collections.Counter(t for o in out if not o['default_stats_excluded'] for t in o['signs'] if re.fullmatch(r'CH1\d\d(bis)?', t))
print('syllabogram tokens', sum(syl.values()), 'types', len(syl), '| logogram tokens', sum(lg.values()), 'types', len(lg))
print('top', syl.most_common(12))
