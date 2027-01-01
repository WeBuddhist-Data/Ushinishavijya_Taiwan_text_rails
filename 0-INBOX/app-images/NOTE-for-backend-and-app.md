# Visualization pictures by verse: note for the backend and app teams

`image-verse-map.json` says which picture to show beside which verse of the Ushnishavijaya puja text. The `about` block inside the file describes every field; this is the short version.

## What is in the file
- `segments`: the lookup you will use most. One entry per verse, in text order: `segment_id` and the `image_ids` to show there, in display order.
- `images`: one entry per picture: `id`, `file`, `status`, `media`, versions, and `showings` (the verses where it appears).
- `segment_id` is the block id of the puja text without the leading `^` (`6-1-1` is `^6-1-1`). It is the same in the Tibetan, Chinese and English text.
- Full address of a file = `base_url` + `path`. For now the files are on GitHub:
  - JSON: https://raw.githubusercontent.com/WeBuddhist-Data/Ushinishavijya_Taiwan_text_rails/main/0-INBOX/app-images/image-verse-map.json
  - Folder: https://github.com/WeBuddhist-Data/Ushinishavijya_Taiwan_text_rails/tree/main/0-INBOX/app-images
  This is temporary hosting. Please copy the files to your own storage when you can; GitHub's raw addresses are not meant for heavy app traffic.

## Picking the picture for a verse
1. Look the verse up in `segments`.
2. Several `image_ids`: show them one after another during that verse, in the order given. Equal time each is a fair default.
3. Verse not listed: keep the last picture on screen. Before `6-1-1` and after `8-2-7` there are no pictures yet.
4. `status` = `missing` (`file` is null): skip it and keep the previous picture.
5. `status` = `placeholder`: an older picture standing in. Show it; it will be replaced.
6. The same picture can come back later in the text (`repeat: true` in its `showings`). During the dharani (`8-1-1` to `8-1-27`) pictures 16 to 19 cycle as a group for as long as the recitation lasts.

## Animated pictures
- `media` = `animated` means the picture moves, for example the mantra turning around the seed syllable (`06-3`) and the light and nectar steps (`07-1` to `08-2`).
- `animated_file.path` is an animated WebP: 720 x 720, loops forever, 0.2 to 1.1 MB. It loads like any image, so no video player is needed.
- `file` is always a still JPEG (1080 x 1080) of the same picture. Use it if animated WebP is a problem today; nothing else changes.
- `video_file` is the same loop as a silent MP4, optional.
- More pictures will become animated later. Their ids stay the same; only `media` and `animated_file` change.

## The pictures will keep changing
- Pictures are being repainted until at least 2 January 2027. Ids and file names never change; the content does.
- Every file has a `version` (changes when its content changes) and an `updated` time. `content_version` at the top changes when anything changes.
- GitHub serves an old copy of a raw file for up to about 5 minutes after a change. Adding `?v=<version>` to the address fetches the new file at once.
- Please do not cache by file name alone. Use the version, for example `images/05-3.jpg?v=<version>`, and refetch the JSON regularly.
- Where things stand is in the JSON itself: `counts.by_status` and each image's `status`. On 1 January 2027, pictures 1 to 12 were new (2 approved, the rest drafts), 13 to 20 older stand-ins, and 6 steps had no picture yet.

## Status of this folder
Draft pictures and a draft verse mapping, made by machine and not yet reviewed. Not a source and not to be cited from elsewhere in the vault.
