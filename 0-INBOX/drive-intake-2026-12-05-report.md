---
title: "Intake report — Drive subtitle Docs (zh/en/bo), 2026-12-05"
file_type: report
date: 2026-12-05
---

# Intake report — Drive subtitle Docs, 2026-12-05

## What changed in 1-SOURCES

| Installed | Role |
|---|---|
| `Text/zh-immaculate-jewel.md` | Root (Chinese), 10 tabs as `##` sections, 197 blocks |
| `Translations/en-immaculate-jewel.md` | Transcludes zh, 197 blocks |
| `Translations/bo-immaculate-jewel.md` | Transcludes zh, 186 blocks (no tab 9) |
| `Text/zh-unceasing-melody-of-deathlessness.md` | Root (Chinese), 10 blocks |
| `Translations/en-unceasing-melody-of-deathlessness.md` | Transcludes zh, 10 blocks |
| `Translations/bo-unceasing-melody-of-deathlessness.md` | Transcludes zh, 10 blocks |

Removed from `1-SOURCES/` and kept in `0-INBOX/migration-backups/2026-12-05/`: `Text/en-immaculate-jewel.md`, `Text/en-unceasing-melody-of-deathlessness.md`, `Translations/zh-immaculate-jewel.md`, `Translations/zh-unceasing-melody-of-deathlessness.md`.

Untouched: `melodious-speech-that-gathers-auspiciousness` and `words-of-the-lord-mahasiddha` (en root + zh translation each).

## Sources

`0-INBOX/raw-data/drive-2026-12-05/` — 中文字幕.docx, 英文字幕.docx, 藏文字幕.docx, downloaded by the contributor from the Google Docs (sha1 in each file's `raw_sources`). Supplement for bo ^5-28/^5-29 from the printed edition 《無垢摩尼》 pp. 117–118 (`0-INBOX/temp/drive-intake-2026-12-05/bo-supplement-5-28-5-29.md`).

## Decisions (contributor, 2026-12-05)

- Chinese is the root; en and bo transclude the zh block with the same ID. Chinese is the reference for every difference between the Docs.
- Repetitions written out in the Docs are collapsed into one block with an `[Ed:]` count note. Bodhicitta verse (^4-4): recited 3 times, confirmed by the contributor (the zh Doc writes it once; noted).
- Where the Chinese keeps two items in one paragraph, en/bo are joined to match; where en/bo paragraph breaks differ from the Chinese, they follow the Chinese (tab 1 English Seven-Branch Prayer, tab 8 Tibetan, tab 9 English sentence moved into ^9-6 with `[Ed:]` notes).
- Tab 9 (Wei-Tuo) has no Tibetan; left absent.
- Tibetan headings: Chinese tab names, plus the printed edition's Tibetan names for ^5-0, ^6-0, ^8-0. Tibetan titles: Chinese title + full Tibetan title line.

## Verification (on the installed files)

- zh: every line of the Doc present (925 lines; 266 collapsed repeat lines).
- en: every line present (792; 246 collapsed); the only difference is the intentional sentence move in ^9-6/^9-7, letters identical.
- bo: every line present (755; 78 collapsed); 5 extra lines = the supplement at ^5-28/^5-29.
- Every en/bo block transcludes the zh block with its own ID, in root order.
- No rail or other file cited the old block IDs.

## Still to do (needs a person)

1. **Proofread** the image-read Tibetan: the 無垢摩尼 title line (book p.12) and heading names དངོས་གཞི། (p.77), ཏིང་ངེ་འཛིན། (p.168), རྗེས་ཆོག (p.212). Accepted pending proofreading.
2. **Annex migration log** (`4-SYSTEM/Guidelines/vault-annex.md`, human-only): record that on 2026-12-05 immaculate-jewel and unceasing-melody were re-rooted from English to Chinese with new block IDs; old files in `0-INBOX/migration-backups/2026-12-05/`.
3. **Library re-upload** of both texts with Chinese as root; old ids kept in `previous_library_ids`.
4. Send the consistency PDF to the Doc's author so the Drive Docs can be corrected at source (Tibetan empowerment verse, bodhicitta count, paragraph breaks).

## Publication check (2026-12-05, on copies; nothing uploaded)

Linter and parser from `4-SYSTEM/Skills/translation-upload/scripts/` run on copies of the six installed files: all six **OK** and parsed. Segments: zh/en immaculate-jewel 197, bo 186; unceasing-melody 10 each. No `[Ed:]` text in any payload.

Changes made for it: `[Ed:]` notes moved from the body to frontmatter `editorial_notes` (kept in the vault, not published); `license` zh `unknown`, en `unknown`, bo `public`; `copyright` zh Siddhartha's Intent Taiwan, en Khyentse Vision Project, bo the four `upstream_sources`; `edition_type: critical`.

Remaining warnings (non-blocking): no `alt_titles`; no author/translator with an authority id; en/bo "no text_id to set translation_of" until the zh roots are uploaded.

## Notes for the programmer

1. Upload order: the two **zh roots first** (`root-text-upload`), then the en and bo translations (`translation-upload`), so they can pick up the root `text_id`/`edition_id`.
2. All six are **new texts** (no `text_id`). The old library records are in `previous_library_ids`; decide what to do with them — do not delete an old segmentation without checking what aligns to it.
3. `bo-immaculate-jewel` has 186 segments against the root's 197 (no tab 9), so the default identity-alignment check will fail: upload it with `--alignment transclusion`.
4. The old English root carried `tag_ids` ZPcgMZgVJxAMQ7rpfW72a and FZ5STsdU0eLvo7Nb2CpvH; they were not carried over — add them if they should still apply.
5. The Tibetan title of 無垢摩尼 and the headings ^5-0, ^6-0, ^8-0 were read from page images and are not yet proofread.
