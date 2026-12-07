# Swap root and translation languages on testing: plan

Draft, 2026-12-07. Nothing has been sent. This is scratch, not cited anywhere.

**Goal:** prod has all four texts with **English as the root** and **Chinese as its translation**. The vault now has **Chinese as the root** for all four:

- Immaculate Jewel and Unceasing Melody since 2026-12-05 (Drive intake, which also added Tibetan translations)
- Melodious Speech and Words of the Lord Mahasiddha since 2026-12-07 (re-rooted; backups in `0-INBOX/migration-backups/2026-12-07/`)

The link from a translation to its root (`translation_of`) can't be changed after creation, so we swap the **contents** instead:

- each old English root text becomes the Chinese root
- each old Chinese translation becomes the English translation

The text ids and edition ids stay the same. Rehearse everything on **testing**, a copy of prod with the same ids, before doing anything on prod.

## What is live on testing (read 2026-12-07, GET only)

| Pair | Root R (en now) | Translation T (zh now) | Segments R / T |
|---|---|---|---|
| Immaculate Jewel | `rA4VKr2wNW3S2cut8xnMQ`, ed `yUo0w5hE268IK9rBQ5iNC` | `fm1z8xrrpOTCrfImGwU7F`, ed `maWbtjE3QuINk0nb0j5aQ` | 190 / 191 (old scheme `I-1…I-5, 1-I, 1-1…`) |
| Unceasing Melody | `gg1KdJFKdj87hlYvg6Pzu`, ed `fyJBmNQTznJuPvkgnbNcB` | `Xz7ntf6g7ymBMqnCR7fPO`, ed `4UqlbsIXAIJGBWCJflaQc` | 11 / 11 (`I-1, 1-1…1-9, a-1`) |
| Melodious Speech | `zyPMwVWGJVwtV220IuK62`, ed `bE13t39xQJ6J1BhWbnuCu` | `7xDNI4yKp6ZYk3eHOC2Go`, ed `7CMVvjgHEFyp4g6OFTxeD` | 34 / 35 |
| Words of the Lord | `LlXVQaLZDGKnW3ToDbSMF`, ed `A067O36fZXJdhI0pJguEn` | `bYIEXHpR0XL0Kg1d2jtpI`, ed `yNPXl88OkUPHQPqzGFLmK` | 9 / 9 |

- **Immaculate Jewel and Unceasing Melody:** no alternative titles, audio, recordings or commentaries, so nothing else on the library is attached to them.
- **Melodious Speech and Words of the Lord:** not read in detail yet. Read them the same way before step 1.

Each note's old ids are also kept in its frontmatter as `previous_library_ids`.

## What the vault would send

| Note | Becomes | Title | Segments | Expected route |
|---|---|---|---|---|
| `Text/zh-immaculate-jewel` | R `rA4VK…` (zh) | 無垢摩尼 | 197 (new scheme) | `replace` (re-segment) |
| `Translations/en-immaculate-jewel` | T `fm1z8…` (en) | The Immaculate Jewel | 197 | `replace` |
| `Translations/bo-immaculate-jewel` | new translation of R | 無垢摩尼 འཆི་མེད… | 186 | `push` |
| `Text/zh-unceasing-melody-of-deathlessness` | R `gg1Kd…` (zh) | 無死恆常妙音 | 10 (no `a-1`) | `status` decides: in place or `replace` |
| `Translations/en-unceasing-melody-of-deathlessness` | T `Xz7nt…` (en) | The Melody of Unceasing Deathlessness ⚑ | 10 | same |
| `Translations/bo-unceasing-melody-of-deathlessness` | new translation of R | 無死恆常妙音 ༄༅།… | 10 | `push` |
| `Text/zh-melodious-speech-that-gathers-auspiciousness` | R `zyPMw…` (zh) | 匯聚吉祥悅耳文 | 35 (adds the zh-only `a-2`) | `status` decides |
| `Translations/en-melodious-speech-that-gathers-auspiciousness` | T `7xDNI…` (en) | The Melodious Speech that Gathers Auspiciousness | 34 (no `a-2`); carries the 20 footnotes | `status` decides |
| `Text/zh-words-of-the-lord-mahasiddha` | R `LlXVQ…` (zh) | 大成就者之語 | 9 | same references both sides → whole-line replaces in place (`line_patch.py`), no re-segment |
| `Translations/en-words-of-the-lord-mahasiddha` | T `bYIEX…` (en) | The Words of the Lord Mahasiddha | 9; carries 1 footnote | same |

The Tibetan titles start with the Chinese title on purpose: it was the contributor's decision recorded in the 2026-12-05 intake report.

## Steps on testing (for each pair: root R, translation T)

1. **Point the notes at the old ids, on testing only.** Add testing ledger entries (`4-SYSTEM/ledgers/testing/texts.json`):
   - zh root note → R's `text_id` and `edition_id`
   - en translation note → T's

   The frontmatter stays as it is. This is a by-hand id assignment: **developer's call**, since the skill's Rule 11 forbids it otherwise.
2. **Run `status --env testing` on the notes.** Expect `details-changed` (language and title), a content state, `toc-differs` and `alignment-differs`. Read it out before going on.
3. **Change language and title, in an order that avoids a title clash.** Titles are unique per language. For example, for Immaculate Jewel:
   1. T: `language: en`, title `{"en": "The Immaculate Jewel (swap)"}` (temporary title)
   2. R: `language: zh`, title `{"zh": "無垢摩尼"}`
   3. T: title `{"en": "The Immaculate Jewel"}`

   Read each one back and check whether the old-language key in the title map is **replaced or kept**. That's the first thing testing has to settle. If the server allows the direct swap, skip the temporary title and use `update --only details`.
4. **Replace the content**, by the route `status` gives:
   - **Same references and line count** (expected for Words of the Lord): `scripts/line_patch.py` sends whole-line replaces. Nothing is re-segmented, and segment ids and the alignment survive.
   - **Segments changed** (Immaculate Jewel, probably Melodious Speech and Unceasing Melody): `replace --dev` on R, then T. This runs the skill's fixed re-segmentation sequence: snapshot, delete the segmentation, replace the content, post the new segmentation, then send the table of contents and annotations again. Text ids and edition ids don't change.
   - **Segment map:** it doesn't work on testing, so use `--no-map` there and `--map` on prod (your decision, 2026-12-07).
5. **Send the alignment:** `translation push --only alignment` on T, which sends T → R in the right direction. This also replaces the reversed alignments Melodious Speech and Words of the Lord have now.
6. **Send the annotations:** `push --only footnotes` (and the table of contents) where `status` still lists them missing. The English footnotes now go on T.
7. **Send the Tibetan:** `translation push` on the bo notes (Immaculate Jewel and Unceasing Melody), as new translations of R.
8. **Check:** `status` and `verify --env testing` → everything `ok`. Read back each text's language, title, translations list and alignment pair count.

## Afterwards on prod

Repeat steps 2–8 with `--env prod --confirm prod`, only after you say "prod" for that action. For prod, step 1 fills the empty frontmatter id fields:

- zh root note ← R's ids
- en translation note ← T's ids

## Decisions

1. **Developer?** Open: you have to confirm you're a library developer. It's needed for `--dev` and for the by-hand id assignment.
2. **English title (⚑):** open. *Unceasing Melody* changes from "The Unceasing Melody of Deathlessness" to "The Melody of Unceasing Deathlessness". OK?
3. **Segment map:** decided. `--no-map` on testing, `--map` on prod.
4. **Re-rooting Melodious Speech and Words of the Lord:** decided 2026-12-07. The zh colophon of Melodious Speech says it was translated *from* the English; Chinese is the root anyway, as the reference text.
