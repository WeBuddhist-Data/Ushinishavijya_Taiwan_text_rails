# Visualization pictures by verse

`image-verse-map.json` says which picture to show beside which verse of the Ushnishavijaya puja text.

- `rows`: one row per showing. Show `image` from `start_verse` to `end_verse`, inclusive.
- Rows are in display order (`order`). When several rows have the same verses, show them one after another in that order while those verses are on screen. Where no row covers a verse, keep the last picture.
- `seconds` is about how long to show the row at the usual chanting pace, measured on the pujas of 25 and 26 December 2026 (a verse's time is shared equally between the rows that cover it). Use it to step through rows that share a verse, with a short cross-fade. Follow the verse: move on when the verse changes even if the seconds have not run out, and hold the last row if they have. One exception: no picture is shown for less than `min_seconds` (3). If a verse ends sooner, finish its pictures at 3 seconds each and catch up during the next verse. `null` means no measurement.
- Verse ids are the block ids of the puja text without the leading `^` (`6-1-1` is `^6-1-1`), the same in Tibetan, Chinese and English.
- Full address of a picture = `base_url` + `image`. Pictures are square WebP, 720 x 720.
- For now every picture is a gray sketch (`kind: sketch`). Final pictures will be added later: the row keeps its `image_id`, `kind` becomes `final` and `image` gets the new path. Some final pictures will be animated WebP (for example the mantra turning around the seed syllable); they load like any image.
- `version` changes whenever the list changes. GitHub may serve an old copy of a file for about 5 minutes after an update.
- The same picture can appear in more than one row (for example four pictures repeat as a group during the dharani, verses `8-1-1` to `8-1-27`).

The verse mapping and the sketches were made by machine and are being reviewed; final pictures will replace the sketches in this folder.

This folder replaces `0-INBOX/app-images/`, which stays in place for now so the earlier address keeps working.
