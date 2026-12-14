# Requirement digits: add the 9, so a requirement of 90 or 9 is read

`leafpeek/builtin/templates/requirements.json` has no "9", so a description's requirement with a 9 in it (REQ LEV 90, a
stat requirement of 9 or 19) is never read, on any computer. Found by a survey of Windows descriptions on 2026-12-13; not
specific to Windows.

## Origin

The survey for leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-learn-the-bold-description-letters-from-windows-pictures.

## References

- leafpeek/builtin/templates/requirements.json; leafpeek/builtin/descriptions.py `_requirement`.
