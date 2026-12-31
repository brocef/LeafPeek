As a developer with LeafPeek built from its source, I can scan my code for forbidden system functions, by their Mac and Windows names, including psutil's
and the Windows Runtime's app diagnostics, and for packages and commands made to break the rules: packages that read
memory, send input or read network traffic (pymem, pyautogui, scapy and others), and commands that list processes or
connections or capture traffic (tasklist, netstat, lsof, tcpdump and others). The scan reads only the Rust and Python files in the
folder I give it, not packages installed outside that folder. Packages and commands with ordinary names are found only
where they can mean nothing else: keyboard, mouse, wmi and ahk where an import names them, and ps where it is run. Command
words are found in any capitals (`NETSTAT`, `get-process`, PowerShell's `gps`). A package or command not on its list, a name
built while my code runs, `ps` as the first item of a tuple, or an import split over two lines slips past it.
