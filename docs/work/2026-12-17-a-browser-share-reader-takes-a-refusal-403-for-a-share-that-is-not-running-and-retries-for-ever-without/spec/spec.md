# Spec: a reader that the share refuses says so, and stops asking

## Capability changes

None. `tools/browser-check` and `tools/browser-share` stay true as written.

## Problem

Part of the request was already done on main by the home-network item: `latest` raises `Answered` with the status, and `why` says
"it refused this reader (403)" with the address (`leafpeek/tools/browser_share.py`). Two faults were left:

- `leafpeek browser-check --shared` prints "Nothing answers at …" for a refusal, because `_from_share` treats every error alike
  (`leafpeek/tools/browser_check.py`).
- `SharedInput` tells the refusal once, then asks again every second without end.

## Goals

- Every reader says that the share refused it, with the address it used.
- A refusal is not asked again: the same address would be refused again.

## Non-goals

- What the share refuses. Its rule for names stays.
- Other answers, such as 500: `SharedInput` still asks again, since another answer may follow.

## Design

- `SharedInput` ends its thread at a 403, after telling the reason and adding "It is not asked again until this program is started
  again." Opening the input again asks again.
- `browser-check --shared` prints the line `why` gives for any status other than 200 and 204, and ends with 1. "Nothing answers"
  stays for a share that is not running.
- `browser-app` keeps running after a refusal, so its page and the plugins' records stay open. Ending the program would be a larger
  change than the request asks for.

## Acceptance criteria

1. `browser-check --shared` with a name the share refuses prints "Reading the share at <address>: it refused this reader (403)."
   and not "Nothing answers", and returns 1.
2. `SharedInput` tells the refusal once, with the address, and its thread ends.
3. After an answer of 500 it asks again; opened again after a refusal, it asks again.
4. `docs/displays.md` says what each reader does at a refusal.

## Risks

- Another program on that port may answer 403 and later give way to the share. The reader then has to be started again, which
  the line says.

## QA plan (for the orchestrator to post)

- Start `leafpeek browser-share`, then `leafpeek browser-app --share NAME:8772`, where NAME is a name for this computer other than
  localhost. Expected: one line says the share refused the reader, with that address, and that it is not asked again.
- The same with `leafpeek browser-check --shared --share NAME:8772`. Expected: the same reason, and the command ends.
- Not tested: a program other than LeafPeek on that port.
