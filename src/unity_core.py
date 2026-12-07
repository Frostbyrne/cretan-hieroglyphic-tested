"""CM1: Are CM1, CM2 and CM3 one population of sign use?  Calibrated against known cases.

Statistic: Jensen-Shannon divergence between the syllabogram frequency distributions of two groups.
Null: contiguous within-document chunks (C signs) pooled and reassigned between the groups (keeps formulaic
repetition inside documents in both arms) -> z = (JSD_obs - mean_null) / sd_null.
Calibration panel, each subsampled (chunks) to EXACTLY the token sizes of the CM pair being compared, 20 draws:
  same-random     one population split at random (Linear B Knossos)                       -> z ~ 0 expected
  LB KN vs PY     same language & script, different site/scribes/archive
  LA tab vs non   same language & script, different medium/genre (tablets vs nodules/roundels/vessels...)
  LA vs LB        different language, cognate script (shared AB sign IDs only)
Reading: a CM pair whose z sits inside the same-language ranges is consistent with one script/one usage;
one that exceeds them and reaches the LA-vs-LB range supports a difference of language/system.
"""
import sys, os, re, json, math, random, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from la_corpus import LB as LBVAL
SEED = 20261207
C = 20
NPERM = int(os.environ.get('NPERM', 300))
DRAWS = int(os.environ.get('DRAWS', 20))
DEDUP = int(os.environ.get('DEDUP', 0))
SHARED = int(os.environ.get('SHARED', 0))   # restrict to signs attested in both groups (immune to allograph renumbering)
MERGE = {}
DOMERGE = int(os.environ.get('MERGE', 0))


def dedup(docs_words):
    seen = set(); out = []
    for d in docs_words:
        keep = []
        for w in d:
            t = tuple(w)
            if t and t not in seen: seen.add(t); keep.extend(w)
        if keep: out.append(keep)
    return out


def chunks(docs):
    out = []
    for d in docs:
        for i in range(0, len(d), C):
            ch = d[i:i + C]
            if len(ch) >= 5: out.append(ch)
    return out


def jsd(a, b):
    ca, cb = collections.Counter(a), collections.Counter(b)
    V = set(ca) | set(cb); na, nb = len(a), len(b)
    j = 0.0
    for v in V:
        p = ca[v] / na; q = cb[v] / nb; m = (p + q) / 2
        if p: j += 0.5 * p * math.log(p / m)
        if q: j += 0.5 * q * math.log(q / m)
    return j


def take(chs, n, rng):
    chs = chs[:]; rng.shuffle(chs); out, t = [], 0
    for c in chs:
        if t >= n: break
        out.append(c); t += len(c)
    return out


def ztest(A, B, rng):
    if SHARED:
        keep = {x for c in A for x in c} & {x for c in B for x in c}
        A = [[x for x in c if x in keep] for c in A]; B = [[x for x in c if x in keep] for c in B]
        A = [c for c in A if c]; B = [c for c in B if c]
    a = [x for c in A for x in c]; b = [x for c in B for x in c]
    obs = jsd(a, b); pool = A + B; nA = len(A); null = []
    for _ in range(NPERM):
        rng.shuffle(pool)
        null.append(jsd([x for c in pool[:nA] for x in c], [x for c in pool[nA:] for x in c]))
    mu = sum(null) / NPERM; sd = (sum((x - mu) ** 2 for x in null) / NPERM) ** .5
    return obs, (obs - mu) / sd if sd else 0.0, (sum(1 for x in null if x >= obs) + 1) / (NPERM + 1)


def load():
    cm = json.load(open(os.path.join(ROOT, 'data', 'ch_corpus.json')))
    for r in cm:
        r['subgroup'] = {'seal': 'SEAL', 'sealing': 'SEAL', 'clay document': 'CLAY'}.get(r['object'])
    cm = [r for r in cm if r['subgroup']]
    g = collections.defaultdict(list); gw = collections.defaultdict(list)
    for r in cm:
        sig = [MERGE.get(s, s) if DOMERGE else s for s in r['signs']]
        g[r['subgroup']].append([s for s in sig if s.startswith('CH')])
        words, cur = [], []
        for s in sig + ['|']:
            if s.startswith('CH'): cur.append(s)
            else:
                if cur: words.append(cur)
                cur = []
        gw[r['subgroup']].append(words)
    lb = json.load(open(os.path.join(ROOT, 'data', 'lb_docs.json')))
    inv = {v: 'AB%02d' % k for k, v in LBVAL.items()}
    lbd = collections.defaultdict(list); lbser = collections.defaultdict(list)
    for d in lb:
        ws = [[inv[s] for s in w if s in inv] for w in d['words']]
        toks = [x for w in ws for x in w]
        lbd[d['site']].append(ws if DEDUP else toks)
        m = re.match(r'(\w+)\s+([A-Z][a-z]?)', d.get('heading') or '')
        if m: lbser[m.group(1) + ' ' + m.group(2)].append(ws if DEDUP else toks)
    la = [json.loads(l) for l in open(os.path.join(ROOT, 'data', 'la_corpus.jsonl'))]
    shared = set(inv.values())
    la_tab, la_non, la_all = [], [], []
    for r in la:
        ws = [[s for s in t['s'] if s in shared] for t in r['tokens'] if t['t'] == 'word']
        toks = [x for w in ws for x in w]
        if not toks: continue
        item = ws if DEDUP else toks
        (la_tab if (r['support'] or '').lower() == 'tablet' else la_non).append(item); la_all.append(item)
    if DEDUP:
        g = {k: dedup(v) for k, v in gw.items()}
        lbd = {k: dedup(v) for k, v in lbd.items()}
        lbser = {k: dedup(v) for k, v in lbser.items()}
        la_tab, la_non, la_all = dedup(la_tab), dedup(la_non), dedup(la_all)
    return g, lbd, la_tab, la_non, la_all, lbser


def main():
    rng = random.Random(SEED)
    g, lbd, la_tab, la_non, la_all, lbser = load()
    ndoc = {k: len(v) for k, v in g.items()}
    CH = {k: chunks(v) for k, v in g.items()}
    sizes = {k: sum(map(len, v)) for k, v in CH.items()}
    lb_all = [d for s in lbd for d in lbd[s]]
    panel_src = {
        'same-random (LB KN)': (chunks(lbd['KN']), None),
        'LB KN vs PY (same language, other site)': (chunks(lbd['KN']), chunks(lbd['PY'])),
        'LA tablets vs non-tablets (same language, other medium)': (chunks(la_tab), chunks(la_non)),
        'LA vs LB (different language, cognate script)': (chunks(la_all), chunks(lb_all)),
    }
    res = {'C': C, 'NPERM': NPERM, 'DRAWS': DRAWS, 'sizes': sizes, 'pairs': {}}
    for a, b in [('SEAL', 'CLAY')]:
        obs, z, p = ztest(CH[a], CH[b], rng)
        row = {'cm': {'jsd': obs, 'z': z, 'p': p, 'tokens': (sizes[a], sizes[b])}, 'panel': {}}
        for name, (X, Y) in panel_src.items():
            zs = []
            for _ in range(DRAWS):
                if Y is None:
                    pool = X[:]; rng.shuffle(pool); A = take(pool, sizes[a], rng)
                    rest = [c for c in pool if c not in A]; B = take(rest, sizes[b], rng)
                else:
                    A = take(X, sizes[a], rng); B = take(Y, sizes[b], rng)
                zs.append(ztest(A, B, rng)[1])
            zs.sort()
            row['panel'][name] = {'z_median': zs[len(zs) // 2], 'z_min': zs[0], 'z_max': zs[-1]}
        # narrow-archive control: the side with fewer documents is replaced by one LB series block
        small, big = (a, b) if ndoc[a] <= ndoc[b] else (b, a)
        bigser = [k for k, v in lbser.items() if sum(map(len, v)) >= sizes[small]]
        zs = []
        for _ in range(DRAWS):
            k = rng.choice(bigser)
            A = take(chunks(lbser[k]), sizes[small], rng)
            other = [d for kk, v in lbser.items() if kk != k for d in v]
            B = take(chunks(other), sizes[big], rng)
            zs.append(ztest(A, B, rng)[1])
        zs.sort()
        row['panel']['LB one series vs other LB (same language, narrow archive/genre)'] = {'z_median': zs[len(zs) // 2], 'z_min': zs[0], 'z_max': zs[-1], 'series': bigser}
        res['pairs'][f'{a} vs {b}'] = row
        print(f'{a} vs {b}: z={z:.2f} p={p:.3f}', {k: (round(v['z_min'], 1), round(v['z_median'], 1), round(v['z_max'], 1)) for k, v in row['panel'].items()}, flush=True)
    os.makedirs(os.path.join(ROOT, 'results'), exist_ok=True)
    res['dedup'] = DEDUP
    json.dump(res, open(os.path.join(ROOT, 'results', f'h2_seal_clay_d{DEDUP}_s{SHARED}.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
