# Spec: every reading's value names sorted into "the player's own" or "withheld"

## Capability changes

None. Only a test is added; what a report saves does not change.

## What was checked first

No field that holds another player's words is saved as text today. The built-in readers' values hold:

- the player's own name, job and numbers;
- item, map and job names, which are the game's;
- NPC shops' stock;
- a player shop's title and seller, which are withheld.

A description has no owner field: `Description` holds the item's name, its (+N), gender, ID, equipment and place, and the
reader does not read an owner line. Nothing needed withholding.

## Decisions

- **D1. The list lives in the test** (`tests/test_reading_privacy.py`, `VALUES`), and `WITHHELD` is checked against it, not
  built from it. `readings_file.py` stays as it is, the code that runs stays the smallest, and the test is where whoever adds a
  reader or a field must choose.
- **D2. Shapes.** A value is OWN or WITHHELD when it is plain, and otherwise the dataclasses it can hold (directly or in a tuple),
  each with every field sorted the same way, nested ones included.
  - The test reads each dataclass's fields and their types: a field missing from the list or extra fails it.
  - So does a field whose type holds other dataclasses than its shape names.
  - The value names come from the readers' `produces`.
  - The dataclasses a top-level value holds are named by hand, since a reader's value has no declared type; a reader that
    starts returning another dataclass is not caught. That is the limit of this check.
- **D3. Only top-level fields may be withheld**, because `_withhold` withholds only those. A nested field, or a plain value,
  marked WITHHELD fails the test with that reason, so `_withhold` is changed first.

## Criteria

1. Every value of every built-in reader is in `VALUES`, and every value in `VALUES` is produced.
2. Every field of every dataclass in it, nested ones included, is sorted, and none is extra.
3. `WITHHELD` equals the fields marked WITHHELD.
4. Each check is seen failing: seller not withheld, and a new field in `GainLine`.
