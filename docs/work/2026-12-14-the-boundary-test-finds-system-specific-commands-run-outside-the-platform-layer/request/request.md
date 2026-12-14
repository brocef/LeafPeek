The boundary test (tests/test_os_boundary.py) does not look at which program a subprocess runs. Code outside
leafpeek/platform/ can run a system-specific command, for example `subprocess.run(["open", "-R", path], timeout=5)`, and
pass both of the test's checks today: `subprocess.run` is allowed when it has a timeout, and the command word is only a
string. leafpeek/desktop.py did exactly this (`["open", "-R", ...]`) before commit 96aee2e.

The test should report a system-specific command word used as the first item of the argument list given to a subprocess
function (`subprocess.run`, `Popen`, `call`, `check_call`, `check_output`, and `processes().start`) outside
leafpeek/platform/. At least: `open`, `explorer`, `xdg-open`, `osascript`, `cmd`, `powershell`, `start` (and their `.exe`
forms where they have one). A command given as one string with `shell=True` could be checked by its first word.

Done when: each of those forms is a `NEW_SITES` entry with its expected count, a list whose first item is a variable or an
ordinary program (`sys.executable`) is not a site, and leafpeek/ outside platform/ stays clean.
