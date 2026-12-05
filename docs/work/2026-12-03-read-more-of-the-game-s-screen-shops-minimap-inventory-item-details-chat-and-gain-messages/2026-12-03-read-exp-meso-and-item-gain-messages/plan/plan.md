# Plan: read EXP, meso and item gain messages

Each step starts with a failing test.

1. **Letters.** Punctuation and two corrected letters in `tools/build_letters.py` and `names.json`.
2. **The reader.** `leafpeek/builtin/gain_messages.py`, tested on made pictures.
3. **Values that are not announced.** `leafpeek/extend.py` and `leafpeek/engine/state.py`.
4. **The helper.** `leafpeek/helpers/gains.py`: the riskiest step, since it must count each message once. Tested with made lines and on the recording.
5. **Example, documents and records.** `examples/gains.py`, README, design, capability.

## Documentation Sync

The project declares no documentation entries. Step 5 is the documentation work.

## Verification

Criterion 1 is checked by a test that runs only where the recording is.
