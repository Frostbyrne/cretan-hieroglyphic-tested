# Cretan Hieroglyphic, tested

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25011801.svg)](https://doi.org/10.5281/zenodo.25011801)

Cretan Hieroglyphic (CH; Middle Minoan Crete, c. 2000–1650 BCE) is undeciphered and related to Linear A. About 61 CH signs have Linear A counterparts (Ferrara, Montecchi & Valério 2022), and two questions remain open:
1. Do CH sign groups, read through those counterparts, recur as Linear A words? FMV 2022 report "no shared sequences" of three or more signs, but without a chance model.
2. Are seals and clay documents one script? Meissner & Salgarella (2024) raise this but do not test it.

**Corpus.** 393 records: CHIC #001–331 plus 62 later finds, with 1,709 syllabogram tokens. This is the inscription layer of plasma-ai/kaphtor (CC BY 4.0 curation of CHIC). We audited it against Civitillo 2024's index of sign sequences: 96.7% of (sequence, document) pairs agree. Only the inscription and published-correspondence layers are used; none of kaphtor's sign values or readings are.

## H1: shared sequences with Linear A under a chance model (`src/ch_tests.py`)

**Method.**
- Take the CH sign groups whose signs all have a HIGH or MEDIUM published Linear A counterpart (FMV 2022 App. 1; Davis 2024 Table 8.2): 33 signs, 71 readable group types.
- Read them as Linear A sign sequences and count exact matches with attested Linear A word types.
- **Null:** the counterparts permuted among the mapped CH signs within frequency strata (10,000 permutations).
- **Positive control (same language):** Linear A word types from sites other than Haghia Triada, with the same length profile and restricted to the mapped signs, matched against Haghia Triada words.

| | observed | chance (null mean) | same-language control (mean; share with 0) |
|---|---|---|---|
| ≥2 signs | 6 | 3.5 (p = 0.13) | 3.9 |
| ≥3 signs | **0** | 0.06 | 0.86; zero in 14% of draws |

**Reading.** Two conclusions follow:
- "No shared sequences of three or more signs" is what chance predicts, and it is also common under continuity: same-language Linear A shows zero 14% of the time at this sample size. The observation is therefore close to uninformative.
- The two-sign matches sit at the same-language level but are not significant against chance.

**CH–Linear A lexical continuity can be neither confirmed nor refuted with the surviving corpus.** One caveat: the same-language pools are small (21 two-sign and 20 three-sign Linear A words use only mapped signs).

## H2: seals vs clay documents (`src/unity_core.py`, as in [Cypro-Minoan, tested](https://github.com/Frostbyrne/cypro-minoan-tested))

**Method.** Jensen–Shannon divergence between the two groups' sign distributions, with a chunk-permutation null. It is calibrated against Linear A and Linear B controls for same language at a different site, in a different medium, or in a single narrow archive, and for different language, all at matched sizes.

| configuration | seals vs clay z | same-language controls (max) | different language (range) |
|---|---|---|---|
| tokens, shared signs | 12.5 | medium 13.5 · single archive 22.9 | 10.2–19.9 |
| distinct words, shared signs | **1.3** (p = 0.12) | medium 3.1 · archive 4.7 | 1.6–6.8 |

**Reading.** The raw difference comes from formula repetition: seal formulas such as the "Archanes formula" recur many times. Counting each word once, seals and clay documents use their shared signs indistinguishably. There is no evidence of two scripts, though at this size the test could not exclude a modest difference.

## Credits

- Corpus: CHIC (Olivier & Godart 1996) via plasma-ai/kaphtor, audited against Civitillo 2024.
- Correspondences: Ferrara, Montecchi & Valério 2022 and Davis 2024.
- Linear A: lineara.xyz. Linear B: DĀMOS.

Built with AI assistance (Claude). Code MIT; data under source licences.
