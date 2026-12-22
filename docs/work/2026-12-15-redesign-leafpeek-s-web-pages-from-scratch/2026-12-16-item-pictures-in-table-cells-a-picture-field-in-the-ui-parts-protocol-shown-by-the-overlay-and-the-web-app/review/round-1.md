---
verdict: rejected
judges: 3
---

# Review round 1

It judges steps 1 to 7 (the host and the web page) at b83a1f82.

**Who reviewed:** an independent, read-only reviewer who ran its own cases; the orchestrator read the code and looked at the picture. The owner saw the picture on 2026-12-22 and said that it looks great.

**To put right**
1. **One slow answer can stop every download until LeafPeek restarts** (ran; `item_icons.py:319`, `:385`, `:412`). The 10 seconds are looked at only once the body arrives. A server that sends its head a byte at a time holds the thread; after any failure nothing starts while another download is open. A timer for each download shuts its connection after `WHOLE` seconds, whatever has arrived. Test with a slow head.
2. **A proxy's text reaches the log** (ran; `:406`): 60,147 letters in one line. Log the kind of error, and a text only for certificate errors.
3. **Icons turned off and on within 0.2 seconds, or one `/send` that fails,** leave icons unasked (`:234`, `icons.tsx:24`). The page asks again after a minute for an ID still missing. Criterion 15 changes with it.
4. **The guard's gaps:** what follows a UDP `connect`, and plain http from programs that tests start (`tests/conftest.py:274`). Set `http_proxy` for those programs too, and name the rest in the docstring.
5. A crash while writing leaves a `.new` file that nothing deletes (read). Small: remove old ones when the folder is first read, or say why not.

**Accepted as it is:** the host does not check that an ID asked for is in a table now drawn. Only a program on this computer, or a computer let in with `--network`, could use that, and only for items' icons.

**Found right:** no other address can be asked, no redirect followed; links, pipes and odd files in the folder are harmless; no lock is held during network or disk work; eight rules broken on purpose each made a test fail.

**Not checked:** a real browser beyond the picture, hours of use, a full disk, Windows, a real certificate.
