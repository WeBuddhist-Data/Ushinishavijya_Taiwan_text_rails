# Library: subtitle copies deleted (not reviewed yet)

2026-12-10. The subtitle copies of **Melodious Speech** and **Words of the Lord Mahasiddha** were built and
uploaded before their markers were reviewed by Jennifer. They were removed from the vault and, at the developer's
request, deleted from library-testing and library-prod by direct API calls (`DELETE /v2/editions/{id}`, which also
removed each edition's TOC, segmentation and alignment, then `DELETE /v2/texts/{id}`; translations before roots).
The `library-upload` tool itself never deletes texts. Every text and edition below read back 404 afterwards.
The marked source notes stay as they are, for Jennifer's review; their copies will be rebuilt and pushed again
(new texts) afterwards.

## library-prod (https://library-prod.webuddhist.com)

| Note | text_id | edition_id | toc_id |
|---|---|---|---|
| en-melodious-speech-that-gathers-auspiciousness-subtitle | `bZAfIMaNRbV3hrHHqT8o8` | `PtCizrCUcH7YdmhlVLadx` | `JQrFcQFgXe45inacMQ79V` |
| en-words-of-the-lord-mahasiddha-subtitle | `F6khulIlwiWu2F8Kl6LBU` | `U1vJyBwHEB1XCzDmN7L8f` | `W3kyKHJehhz3y6lDfcT6X` |
| zh-melodious-speech-that-gathers-auspiciousness-subtitle (匯聚吉祥悅耳文 (subtitles)) | `7aDbzjaSNaeojdKW92aCG` | `mr9VuwE6wWco9sjygNCno` | `mpwz9wC50RiGJEvsQSnci` |
| zh-words-of-the-lord-mahasiddha-subtitle (大成就者之語 (subtitles)) | `53KBfhfPpvZN09K8HxTHB` | `kINuDPUunWBsJGJq86knr` | `ehUxNVw94RORaN0oFZb3V` |

## library-testing

| Note | text_id | edition_id | toc_id |
|---|---|---|---|
| en-melodious-speech-that-gathers-auspiciousness-subtitle | `lYALxES1ZxdhJt1r1t5Yl` | `AbnI7xbOdyxmeGqjCoAUF` | `FKM0y2j16hxZQGLdh0nJv` |
| en-words-of-the-lord-mahasiddha-subtitle | `qZgDZnvKbGG444PNxkei8` | `8eRihcAyBRQnFl3Mp7Shn` | `QeYqm0E6NiTJZyUy8i8hx` |
| zh-melodious-speech-that-gathers-auspiciousness-subtitle | `jM1ufPPDhIdrXSU9T6fkP` | `ocZQGwYhQaFAYBnSVNr7q` | `O32Tblj4Vv0LSfY5xkSNW` |
| zh-words-of-the-lord-mahasiddha-subtitle | `cm9NlCGguTujZ98MAI0GH` | `X4UTre7ZnDVv8ZmIarbzK` | `ZFgxSuX5yWIlMm05ASEI9` |

In `4-SYSTEM/ledgers/<env>/texts.json` (git-ignored) each of these entries had its ids moved into its `deleted`
history (the ledger's own convention), so a later push of the rebuilt copies creates new texts. The Immaculate
Jewel copies (reviewed) stay.
