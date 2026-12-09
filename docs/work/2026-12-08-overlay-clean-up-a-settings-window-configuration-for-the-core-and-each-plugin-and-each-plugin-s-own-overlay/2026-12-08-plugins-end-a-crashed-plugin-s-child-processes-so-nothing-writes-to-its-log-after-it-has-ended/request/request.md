From review round 1 of the logs item (2026-12-09). When a plugin crashes, the host sees it has already ended and does
not end its process group, so any child process it started keeps running. Such a child keeps the plugin's standard
error pipe open. So the host's reader thread for that plugin stays alive (6 threads were left for the test plugin
`forks` until its children's sleep ended), and it can write to the plugin's log after "ended (shut down)", even reopening
a log file already closed. End the whole process group on a crash too, as the host already does on stop, and make a
reader that outlives its plugin write nothing more. Consider the Windows equivalent (a job object) at milestone 6.
Scripts that showed it: the review's threads.py (scratchpad logs-r1).
