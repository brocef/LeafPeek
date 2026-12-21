# Spec: refuse to start on a port that another program already serves, on the Mac

## Capability changes

`tools/plugins-web-page` changes. Its sentence about a taken port says "already serves on that port of 127.0.0.1". After this
change it is true of a program on all addresses of the port as well.

No other record says anything about a taken port, and no taxonomy term changes.

## Problem

On the Mac, LeafPeek's servers set `SO_REUSEADDR`, an option that lets a port be bound again while old connections on it are
still closing. On the Mac it also lets one program bind 127.0.0.1 while another holds all addresses of that port, and the other
way round. Both then run, and each address reaches only one of them.

All numbers here were measured on 2026-12-19 on the owner's Mac (macOS 27.2.1, Python 3.14), on ports picked for it.

### Which starts are affected

The real commands were run in pairs on one port, with two replacements: no game capture, and no browser opened.
`run --overlay` was not run; it opens its port by the same call as `run`.

There are two kinds of start:

- **this computer only** (127.0.0.1): `run`, `run --page`, `browser-app`, `browser-share`, `browser-check`;
- **all addresses** (0.0.0.0): `browser-app --network`, `browser-share --network`.

| Already running | Started second | Today | 127.0.0.1 reaches | The computer's own address reaches |
|---|---|---|---|---|
| this computer only | this computer only | refused | the first | nobody |
| this computer only | all addresses | **starts** | the first | the second |
| all addresses | this computer only | **starts** | the second | the first |
| all addresses | all addresses | refused | the first | the first |
| another program on `''` (0.0.0.0) or `[::]` | this computer only | **starts** | the second | the other program |
| another program on `''` (0.0.0.0) or `[::]` | all addresses | refused | the other program | the other program |

Every pair of one kind did the same: 30 of the 63 pairs start today and should not.

A start that should be refused prints its usual lines and no warning. `browser-app --network`, started second, says "The plugins
are at http://127.0.0.1:PORT", where the first program answers.

`browser-check --shared` and `host-process` open no port. `tools/check_share_page.py` lets the system pick a free one.

### What a plainly taken port does today

The command prints one line, exits with code 1, and has started nothing. It never takes another port by itself:

> LeafPeek cannot show its page on port 19100: Address already in use. Another program, perhaps another LeafPeek, is using it;
> start with --port and another number, for example --port 19101.

- The line is `ports.in_use` (`leafpeek/tools/ports.py:17`).
- Each command prints it when opening its server raises `OSError`: `run.py:157`, `browser_app.py:66`, `browser_share.py:368` and
  `browser_check.py:264`, all in `leafpeek/tools/`.
- Every one of these servers is a `QuietServer`, bound in `QuietServer.server_bind` (`leafpeek/host/quiet_server.py:135`).
- Windows goes through the same code. There the option is not set, and the port is taken for one program alone
  (`leafpeek/platform/__init__.py:162` and `:170`).

`examples/web_page.py` opens its port only after the host has started, and does not catch the error. Read, not run.

### Why `SO_REUSEADDR` is kept

LeafPeek's servers close each connection first, after the answer. The Mac then keeps that connection's end for 30 seconds. Without
the option, the port cannot be bound during that time:

- an immediate restart was refused at the first try;
- a port with one such connection was free again after 30.1 seconds.

## Goals

- A start is refused, with today's line and exit code, when another program already answers at an address the start would use.
- An immediate restart works as today.
- Windows does what it does today.

## Non-goals

- **Two starts at the same moment.** See Risks.
- **A program on IPv6 addresses only** (`[::1]`, or `[::]` without IPv4). LeafPeek answers at the 127.0.0.1 address it prints, so
  the start stays allowed. `http://localhost` may reach the other program, because a browser may try `[::1]` first.
- **A program on the computer's own network address only**, for a start on this computer only. The two do not meet.
- **`examples/web_page.py`'s uncaught error**, which is the same today.
- **Windows**, and anything in `leafpeek/platform/`.

## Design

### The rule

Before binding, where `SO_REUSEADDR` is set, the server tries to connect to its port. A live server accepts. A port that is only
closing refuses.

- **D1. Where.** In `QuietServer.server_bind`, the one place every LeafPeek server goes through. It runs only where
  `allow_reuse_address` is true, so never on Windows, and not for port 0, where the system picks a free port.
- **D2. Which addresses.** 127.0.0.1 always. For a start on all addresses, also the computer's own home-network address, when
  `network_address()` finds one.
- **D3. What counts as taken:**
  - the connection is accepted;
  - it is reset (`ConnectionResetError`): what this Mac answers when a program listens but its queue of waiting connections is full;
  - nothing comes back within 1 second: what this Mac does when a program has bound the port and does not listen.
- **D4. Anything else is left to the bind**, as today. That covers a refused connection, and errors that say nothing about the port.
- **D5. The refusal** is `OSError` with `EADDRINUSE`, the error the bind itself gives. The commands then print today's line
  unchanged, so no command changes.

### What was measured with the rule

The rule was put on `QuietServer` from outside, in a scratch script.

- **Pairs:** all 63 were refused, with exit code 1 and the one line. The program already running printed nothing about the check.
- **Restarts:** 80 of 80 immediate restarts of a small `QuietServer` server worked, half of them on all addresses.
  - It was stopped by turns at once (SIGKILL) and in order (SIGTERM).
  - Each time there were finished answers, two unfinished event streams and an idle connection, often still open on the browser's side.
- **Restarts of the real commands:** 36 of 36 worked, 6 for each of `run`, `browser-app` and `browser-share` (the last two with and
  without `--network`) and `browser-check`.

The pairs ran before a reset was added to D3. That can only refuse more, so the restarts were run again afterwards; the numbers
above are from then.

| Time added to a start | Median | 99 of 100 below |
|---|---|---|
| nothing listens | 0.02 ms | 0.2 ms |
| nothing listens, all addresses | 0.17 ms | 0.5 ms |
| a LeafPeek server listens (refused) | 0.25 ms | 1.2 ms |
| a program listens and never answers (refused) | 0.06 ms | 0.2 ms |
| the same, its queue full (refused; 3 tries) | 0.03 ms | |
| a program bound all addresses and does not listen (refused; 3 tries) | 1002 ms | |

### Other ways considered

- **Never set the option.** The smallest change, and it refuses the same pairs. But every restart within 30 seconds of the last
  answer fails. Not taken.
- **Bind without the option first; when that fails, connect; when nothing answers, bind with the option.** 80 of 80 restarts
  worked. After a failed bind the connection still decides, so it refuses nothing more, and it needs a second bind. Not taken.

The rule above is the smallest that gets both cases right: one check before today's bind, in one file.

## Acceptance criteria

1. On the Mac, with a listener on 0.0.0.0, and again with one on `[::]` that takes IPv4 too, each of `run`, `browser-app`,
   `browser-share` and `browser-check` on that port prints the one line, returns 1 and starts nothing.
2. On the Mac, with a server on 127.0.0.1, `browser-app --network` and `browser-share --network` on that port do the same.
3. On the Mac, a start on all addresses is refused while a listener holds only the address `network_address()` gives. The test
   gives its own `network_address`, 127.0.0.1 being made to refuse, so that it needs no network.
4. A server that closed its connections first, with one connection still open on the other side, can be bound again at once.
5. A connection that is reset, or not answered in time, refuses the start. A refused one, or any other error, leaves it to the bind.
   The test gives each outcome, with a short limit, and waits for nothing.
6. With `allow_reuse_address` false (Windows), and for port 0, no connection is tried.
7. The tests of 1, 2, 3 and 5 fail without the change.
8. The capability's sentence and `QuietServer`'s docstring say what is refused.
9. The full suite passes, `check-rules` exits 0, and `tcw validate` reports no errors.

## Risks

- **Two starts at one moment.** Both can find the port free. With one start on this computer only and one on all addresses, both
  ran in 6 of 30 tries. Two starts of one kind never did (0 of 60), since the bind refuses the second.
- **The other program sees one connection that asks nothing.** LeafPeek's servers say nothing about it. Another program may log it.
- **A port used on purpose by both kinds at once**, such as `run` and `browser-app --network` both on 8770, is now refused. The
  line names `--port`.
- **Windows was not checked.** It keeps its own way. The check must not be turned on there as it stands: Windows is known to try a
  refused connection again for about 2 seconds, so the 1-second limit would call every free port taken (known, not measured here).
  Whether Windows refuses each pair above is a question for the Windows PC.
- **Not checked on the Mac:** a port held by another user's program, and whether macOS asks for Local Network permission for a
  connection to the computer's own address. It did not stop the check here. A denial would be one of D4's other errors.
- **Two comments in `leafpeek/platform/__init__.py` (lines 163 and 172) are not exact:** they say that on a Mac the option only
  helps with closing ports, and that binding fails there anyway. A change there waits for the owner, so this item leaves them.

## QA plan

1. Run `leafpeek run`. In a second terminal, run `leafpeek browser-app --network 192.168.1.30`. The second prints one line
   saying that port 8770 is in use, naming `--port`, and stops. The first still works.
2. The other way round: start the `browser-app` command first, then `leafpeek run`. The second is refused in the same way.
3. With `leafpeek run` running and its page open in the browser, press Ctrl+C and start it again at once. It starts, and the page
   recovers by itself.

Needed: the Mac, two terminals and a browser. No game is needed for 1 and 2. Not tested: Windows, and two starts at the same moment.
