# About puja-timelines-2026-12

Line-by-line timelines of how the 13th Ushnishavijaya Thousand-Offering Puja actually unfolded on 25 and 26 December 2026, measured from the Siddhartha's Intent Taiwan live streams. Each row says when one line of the puja text was chanted.

These files are machine-made measurements, not sources and not rails. They sit in `0-INBOX/` for review and are not to be cited from elsewhere until a human has checked and placed them.

## Files

| File | Day | Source video | Length |
|---|---|---|---|
| `2026-12-25-day-1-lines.csv` | Day 1, 25 Dec 2026 | https://youtu.be/dzcij_Yyrhg | 9 h 09 min |
| `2026-12-26-day-2-lines.csv` | Day 2, 26 Dec 2026 | https://youtu.be/jaXGTh6blAs (Chinese-subtitle stream) | 6 h 57 min |

Block IDs and line text are those of `1-SOURCES/Text/Siddhartha's Intent Ushnishavijaya Puja Text (Chinese).md`. Dharani lines (blocks `^8-1-…` with a "dharani cycle" note) carry the romanised text of `1-SOURCES/Translations/Siddhartha's Intent Ushnishavijaya Puja Text (English).md`.

## Columns

| Column | Meaning |
|---|---|
| `video_time` | Position in the video, h:mm:ss, at which the line starts |
| `taipei_time` | Clock time in Taipei (UTC+8), from the stream's start time |
| `seconds` | The same position in seconds |
| `section` | Section heading of the block in the puja text |
| `block` | Block ID in the Chinese puja text (empty for breaks and passages not in the text) |
| `occurrence_of_block` | 1 for the first time this block is chanted that day, 2 for the second, and so on |
| `line_no` | Number of the line inside its block |
| `line` | Text of the line |
| `status` | How the time was obtained, see below |
| `note` | For the dharani: cycle and recitation number |
| `link` | The video opened at that moment |

## Status: which times are measured and which are estimated

| Status | Meaning | Reliability |
|---|---|---|
| `heard` | The line was recognised by speech recognition and matched to the text; the time was then refined by forced alignment | Measured. Two independent methods agree within 1 s for about 86% of these lines and within 3 s for 97% |
| `aligned` | Not recognised as words, but the known text was force-aligned to the audio of its passage | Measured, less certain than `heard`; weakest inside the dharani and in mantras |
| `overlay` | Day 2 only. Not found in the audio; placed where the on-screen subtitle showed the block. The subtitle is operated by hand | Approximate, typically within 5 to 10 s, and the line times inside the block are spread evenly |
| `interpolated` | Estimated between neighbouring lines by syllable count | Estimated |
| `not in text` | Something was going on that is not in the puja text: teaching, announcements, dedications, unscripted prayers | Start time only |
| `break` | The hall was silent for two minutes or more | Start time only |

Counts: Day 1 has 2,221 heard, 2,251 aligned and 245 interpolated lines. Day 2 has 1,990 heard, 2,278 aligned, 168 overlay and 390 interpolated lines.

## Known limits

- The dharani is reconstructed as 11 cycles of 5 recitations on each day. Recitation boundaries rest on the lines recognised inside each cycle; Day 1 cycles 6 and 7 have few of them and are the least certain.
- Blocks with identical wording (the ten-offerings stanzas in the morning and evening, the praise stanzas) are told apart by their position in the sequence, not by their sound.
- A block missing from a day was either not chanted aloud or not detected. Day 1 has no overlay cross-check yet, so more may be missing there than on Day 2.
- Repetitions of short mantras are given one row per detected pass; the number of repetitions is not reliable.

## Method

Audio of the streams, local speech recognition (Whisper large-v3) in Chinese and in romanised Sanskrit, fuzzy matching of toneless pinyin against the puja text, forced alignment of the known text to the audio (MMS), and for Day 2 a cross-check against the on-screen subtitle read from one video frame every 5 seconds. Where the subtitle and the timeline both name a block, they name the same block in 80% of frames and the same or a neighbouring block in 94%.
