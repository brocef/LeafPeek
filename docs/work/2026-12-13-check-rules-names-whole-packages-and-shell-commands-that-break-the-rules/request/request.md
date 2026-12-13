# check-rules names whole packages and shell commands that break the rules

`leafpeek check-rules` reports forbidden function names, but not packages whose whole purpose breaks a rule of design section
2, nor shell commands a plugin might run. It should also report, by their module word: pymem, ReadWriteMemory and frida
(reading memory); pyautogui, pynput, pydirectinput and pywinauto (sending input); scapy, pyshark and pydivert (network
traffic); and the commands netstat, lsof, tasklist, Get-NetTCPConnection and Get-Process. The scan reads strings too, so these
cost little. The Mac session's reviewer checked that pymem, pyautogui and netstat are not reported today.

## Origin

Review of leafpeek.work/2026-12-12-check-rules-forbids-psutil-s-process-and-connection-functions-and-winrt-appdiagnosticinfo
(the Mac session, 2026-12-13), which left it out of that item's scope.
