"""Cross-check kaphtor CH inscriptions against Civitillo 2024 Appendix (index of multi-sign sequences).
usage: python3 -I audit_kaphtor_vs_appendix.py <kaphtor_inscriptions.json> <appendix.txt>"""
import json, re, sys
ins = json.load(open(sys.argv[1]))['records']
bydoc = {}
for r in ins:
    for c in r.get('chic_numbers', []):
        seqs = []
        for s in r.get('sign_sequences', []):
            seqs.append(re.findall(r'\d{3}', s.get('sequence', '')))
        bydoc.setdefault(c, []).extend(seqs)
def contains(hay, needle):
    n = len(needle)
    return any(hay[i:i+n] == needle for i in range(len(hay)-n+1))
pairs = []
pending = None
for line in open(sys.argv[2], encoding='utf-8'):
    m = re.search(r'(#\d{3})', line)
    pre = line[:m.start()] if m else line
    # transnumeration: tokens like 028-049-041-003
    t = re.findall(r'(?<![\d])\d{3}(?:\s*-\s*\d{3}|-•|-\[|\]\d{3})*', pre)
    seqtok = [x for x in t if '-' in x]
    if m and seqtok:
        sig = re.findall(r'\d{3}', seqtok[-1])
        pairs.append((m.group(1), sig, line.strip()[:90]))
    elif m and not seqtok and pending:
        pairs.append((m.group(1), pending, line.strip()[:90]))
    if seqtok:
        pending = re.findall(r'\d{3}', seqtok[-1])
ok = bad = missing = 0
bads = []
for doc, sig, ln in pairs:
    if len(sig) < 2: continue
    if doc not in bydoc: missing += 1; continue
    hit = any(contains(h, sig) or contains(h, sig[::-1]) for h in bydoc[doc])
    # also allow concatenation across faces (prisms)
    flat = [x for h in bydoc[doc] for x in h]
    hit = hit or contains(flat, sig) or contains(flat, sig[::-1]) or set(sig) <= set(flat)
    if hit: ok += 1
    else: bad += 1; bads.append((doc, '-'.join(sig), bydoc[doc]))
print(f'appendix pairs checked={ok+bad} match={ok} mismatch={bad} doc_not_in_kaphtor={missing}')
for b in bads: print('MISMATCH', b[0], 'appendix:', b[1], 'kaphtor:', ['-'.join(h) for h in b[2]])
