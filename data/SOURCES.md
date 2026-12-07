# Sources for data/ch_corpus.json

## Primary machine-readable source (the only one found)
- **kaphtor** (T. di Mino, "plasma-ai"), file `data/linear-a/cretan-hieroglyphic/cretan_hieroglyphic_inscriptions.json`,
  https://github.com/plasma-ai/kaphtor (Zenodo record 24847856). Snapshot in `raw/kaphtor/` (2026-12-07; repo HEAD ced06715; inscriptions sha256 e612b621...7ba67).
  - Licence: data folder declared **CC BY 4.0** (repo code Apache-2.0). Attribution is required.
  - Caveat: kaphtor's transcriptions are a derivative of CHIC (Olivier & Godart 1996, (c) EFA/De Boccard), which is copyrighted print.
    Treat the CC BY claim as covering kaphtor's curation only. Its CHIC sign transcriptions are extracted from plates/scans,
    and per-record `extraction_provenance` is `channels_agree` (158), `channel_a_unverified` (116), `channel_a_verified` (52),
    `channel_a_only` (5), or none (64, mostly post-CHIC).
  - Caveat: kaphtor is an advocacy project (a "Linear A as Central Semitic" decipherment). Use only its inscription layer.
    Do NOT use its sign_values, lexicon, or translations files as ground truth. They are speculative.
    Some citations in that repo are dated 2027, which looks impossible for a 2026 snapshot and is unverified.
- Sources that kaphtor cites for the inscriptions: CHIC 1996; Tsipopoulou & Hallager 2010 (Petras); Krzyszkowska 2012;
  Younger 2019 (Palaikastro seal 484); Del Freo 2024 (Rapport 2016-2021); Civitillo, Ferrara & Meissner (eds.) 2024.

## Validation source
- Civitillo, M. 2024, "Annotated index of Cretan Hieroglyphic sequences of two or more signs" (updated to Jan 2023),
  Appendix in Civitillo, Ferrara & Meissner (eds.), *Cretan Hieroglyphic*, CUP, doi:10.1017/9781009490122.
  Licence: **CC BY-NC-ND 4.0**. It is used only for cross-checking and is not redistributed (raw/cup2024/).
  - Audit (`src/audit_kaphtor_vs_appendix.py`, output in `data/audit_vs_civitillo2024_appendix.txt`):
    545 (sequence, CHIC doc) pairs were compared and 527 match (96.7%). Most of the 18 mismatches come from the parser,
    which mis-attributes appendix rows that list several documents. These need manual review: #028, #035, #133, #143, #330.
  - Token totals: 1,661 identified sign tokens in the CHIC layer here, against Civitillo's 1,753 cited in CUP ch. 7 n. 21.
    By support: seals+sealings 861 vs 911, clay 742 vs 773, other 58 vs 51. That is about 95% coverage.

## Schema / token conventions (src/build_ch_corpus.py)
- `id`: "CHIC #nnn", or a post-CHIC label (e.g. "PE Hx 018", "CMS III 236"). `layer`: chic | post_chic.
- `object`: seal | sealing | clay document | other. The mapping comes from CHIC category
  (sceaux, empreintes, archives, autres) or from object_type for post-CHIC items. `object_type` keeps the original text.
- `signs`: `CHnnn` = CHIC sign number (001-096 syllabograms, 1nn logograms, `bis` kept); `X` = initial cross (stiktogram);
  `NUM:n` = numeral; `FRAC:x` = klasmatogram/fraction; `?` = lacuna or unread sign (runs collapsed);
  `|` = boundary between sign groups (space- or line-separated in the source) AND between faces.
  `faces[]` keeps the per-face raw string and tokens, plus `direction_uncertain` (><, >?).
- Excluded: the composite ARCHANES_FORMULA pointer (its seals are present individually) and ARKALOCHORI_AXE (not CH).
- Known limitations: reading direction on seals is often undetermined (><). Word division inside a group is not marked
  (e.g. #328 libation table). Post-CHIC records flagged `default_stats_excluded` should be dropped from default statistics.
