## What happens

`browser_share.latest` treats any answer other than 200 or 204, a 403 included, as "the share is not running": it prints
"Nothing answers at …". `SharedInput` then retries without end. A reader given a wrong address form, such as a name the share
refuses, is told nothing useful.

## What is asked

A refusal says the share refused the reader, with the address it used, and is not retried as if the share were absent.

## Where it came from

The plan review of the localhost item (2026-12-17), finding 7; older than that item.
