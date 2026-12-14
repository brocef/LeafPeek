As a developer, I can scan my code for forbidden system functions, by their Mac and Windows names, including psutil's
and the Windows Runtime's app diagnostics, and for packages and commands made to break the rules: packages that read
memory, send input or read network traffic (pymem, pyautogui, scapy and others), and commands that list processes or
connections or capture traffic (tasklist, netstat, lsof, tcpdump and others). The scan reads only the `.py` files in the
folder I give it, not packages installed outside that folder. A package or command not on its list, one with an ordinary
name (keyboard, mouse, ps), a name built while my code runs, or a word in other capitals (`NETSTAT`) slips past it.
