"""Cretan Hieroglyphic (CH) tests.
H1  Shared sequences with Linear A / Linear B under a chance model.  CH sign groups (between dividers; all signs
    with a published CH->Linear A correspondence, HIGH/MEDIUM primary readings: Ferrara, Montecchi & Valerio 2022
    App. 1; Davis 2024 Table 8.2) are read as AB-sign sequences; statistic = number of distinct CH group types
    equal to an attested Linear A word type (and, separately, Linear B word type), for length >= 2 and >= 3.
    Null: the AB targets permuted among the mapped CH signs within CH-frequency quintiles (N perms).
H2  Seals (+ sealings) vs clay documents: the calibrated sign-distribution unity test used for Cypro-Minoan
    (unity_core.py: Linear A/B controls for site, medium, single archive, different language)."""
import sys, os, json, random, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from la_corpus import LB as LBVAL
SEED = 20261207
N = int(os.environ.get('N_PERM', 10000))


def ch_groups():
    C = json.load(open(os.path.join(ROOT, 'data', 'ch_corpus.json')))
    groups = []
    for r in C:
        for f in r.get('faces', []):
            cur = []
            for t in f['tokens'] + ['|']:
                if t.startswith('CH'): cur.append(t)
                else:
                    if cur: groups.append((r['id'], r['object'], tuple(cur)))
                    cur = []
    return C, groups


def mapping():
    d = json.load(open(os.path.join(ROOT, 'data', 'cretan_hieroglyphic_ch_la_correspondences.json')))
    m = {}
    for r in d['records']:
        if r['confidence'] in ('HIGH', 'MEDIUM') and not r['id'].endswith('_alt'):
            m.setdefault('CH' + r['ch_number'], r['linear_a_sign'])
    return m


def targets():
    la = [json.loads(l) for l in open(os.path.join(ROOT, 'data', 'la_corpus.jsonl'))]
    la_w = {tuple(t['s']) for r in la for t in r['tokens'] if t['t'] == 'word' and '?' not in t['s']}
    inv = {v: 'AB%02d' % k for k, v in LBVAL.items()}
    lb = json.load(open(os.path.join(ROOT, 'data', 'lb_docs.json')))
    lb_w = {tuple(inv[s] for s in w) for d in lb for w in d['words'] if all(s in inv for s in w)}
    return la_w, lb_w


def h1():
    rng = random.Random(SEED)
    C, G = ch_groups(); m = mapping(); la_w, lb_w = targets()
    types = collections.Counter(g for _, _, g in G if all(s in m for s in g) and len(g) >= 2)
    freq = collections.Counter(s for g, n in types.items() for s in g for _ in range(n))
    signs = sorted(m, key=lambda s: -freq[s]); k = 5
    strata = [signs[i * len(signs) // k:(i + 1) * len(signs) // k] for i in range(k)]

    def count(mp, target, minlen):
        hits = [g for g in types if len(g) >= minlen and tuple(mp[s] for s in g) in target]
        return len(hits), hits
    res = {'n_mapped_signs': len(m), 'n_group_types_readable': len(types), 'tests': {}}
    for tname, target in [('LinearA', la_w), ('LinearB', lb_w)]:
        for minlen in (2, 3):
            obs, hits = count(m, target, minlen)
            null = []
            for _ in range(N):
                mp = {}
                for st in strata:
                    v = [m[s] for s in st]; rng.shuffle(v); mp.update(zip(st, v))
                null.append(count(mp, target, minlen)[0])
            mu = sum(null) / N
            res['tests'][f'{tname}_len{minlen}'] = {'obs': obs, 'null_mean': mu, 'null_max': max(null),
                'p': (sum(1 for x in null if x >= obs) + 1) / (N + 1),
                'matches': ['-'.join(g) + ' = ' + '-'.join(m[s] for s in g) for g in hits]}
            print(tname, minlen, 'obs', obs, 'null', round(mu, 2), 'p', res['tests'][f'{tname}_len{minlen}']['p'], hits[:6], flush=True)
    return res


def h2():
    import unity_core as U
    rng = random.Random(SEED)
    C = json.load(open(os.path.join(ROOT, 'data', 'ch_corpus.json')))
    grp = {'seal': [], 'clay': []}; grpw = {'seal': [], 'clay': []}
    for r in C:
        key = 'seal' if r['object'] in ('seal', 'sealing') else ('clay' if r['object'] == 'clay document' else None)
        if not key: continue
        toks = [t for t in r['signs'] if t.startswith('CH')]
        if not toks: continue
        words, cur = [], []
        for t in r['signs'] + ['|']:
            if t.startswith('CH'): cur.append(t)
            else:
                if cur: words.append(cur)
                cur = []
        grp[key].append(toks); grpw[key].append(words)
    g, lbd, la_tab, la_non, la_all, lbser = U.load_panel() if hasattr(U, 'load_panel') else (None,) * 6
    return grp, grpw


if __name__ == '__main__' and not os.environ.get('POWER'):
    r = h1()
    os.makedirs(os.path.join(ROOT, 'results'), exist_ok=True)
    json.dump(r, open(os.path.join(ROOT, 'results', 'h1_shared_sequences.json'), 'w'), indent=1)


def h1_power():
    """Positive control: same language, different site.  Draw as many Linear A word types (from non-Haghia-Triada
    sites) as there are readable CH group types, with the CH length profile; count exact matches with Haghia Triada
    Linear A word types.  The CH sign mapping covers only part of the inventory, so restrict the LA draws to words
    whose signs are all among the AB targets of the CH mapping."""
    rng = random.Random(SEED + 3)
    C, G = ch_groups(); m = mapping()
    types = [g for g in {g for _, _, g in G if all(s in m for s in g) and len(g) >= 2}]
    lens = collections.Counter(len(g) for g in types)
    allowed = set(m.values())
    la = [json.loads(l) for l in open(os.path.join(ROOT, 'data', 'la_corpus.jsonl'))]
    ht = {tuple(t['s']) for r in la if r['site'] == 'Haghia Triada' for t in r['tokens'] if t['t'] == 'word' and '?' not in t['s']}
    other = sorted({tuple(t['s']) for r in la if r['site'] != 'Haghia Triada' for t in r['tokens']
                    if t['t'] == 'word' and '?' not in t['s'] and len(t['s']) >= 2 and all(s in allowed for s in t['s'])})
    bylen = collections.defaultdict(list)
    for w in other: bylen[len(w)].append(w)
    out = {}
    for minlen in (2, 3):
        hits = []
        for _ in range(2000):
            samp = []
            for L, n in lens.items():
                pool = bylen.get(L) or bylen[max(bylen)]
                samp += rng.sample(pool, min(n, len(pool)))
            hits.append(sum(1 for w in samp if len(w) >= minlen and w in ht))
        hits.sort()
        out[f'len{minlen}'] = {'mean': sum(hits) / len(hits), 'p05': hits[100], 'p95': hits[1900],
                               'share_zero': sum(1 for h in hits if h == 0) / len(hits)}
    out['n_types_drawn'] = len(types); out['length_profile'] = dict(lens); out['pool_sizes'] = {k: len(v) for k, v in bylen.items()}
    print('positive control (LA other sites vs HT):', out)
    return out


if __name__ == '__main__' and os.environ.get('POWER'):
    r = json.load(open(os.path.join(ROOT, 'results', 'h1_shared_sequences.json')))
    r['positive_control_same_language'] = h1_power()
    json.dump(r, open(os.path.join(ROOT, 'results', 'h1_shared_sequences.json'), 'w'), indent=1)
