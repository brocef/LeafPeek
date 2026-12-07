Found in review round 3 of `2026-12-06-never-read-a-count-short-when-the-pointer-s-hand-covers-its-next-digit`.

`_tinted` in `leafpeek/builtin/slots.py` (the Mac) loses 7 of 2,321 synthetic counts, all beside one real item picture,
`64870f3ae5e55b1e`, whose pixels next to the count have the digits' exact tinted colours. That is 0.3%, under the
request's 1% limit, and no recorded count is lost. The reviewer's script, which may be cleared, is
`/private/tmp/claude-501/s/974008623165/scratchpad/review-r3/artloss.py`. A fix could require the tinted pixels to sit
where some digit's fill would be. It must keep 0 short reads in the every-place sweep over one slot.
