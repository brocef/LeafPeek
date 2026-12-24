"""A trial of the counting rule, not part of LeafPeek (../plan.md, step 2). The counting rule for one tab: count = the messages + a correction that the bag gives. It has no clock of its own.
A place reads "" (empty), "?" (in plain view, without a name), (name, count), or None (not read)."""
from collections import Counter
LATE = 2.0  # a message is first read at most this long after its item lay in the bag; a first sight settles in it too
ASK = 60.0
def named(c): return type(c) is tuple
class View:
    """What one part of the tab showed since comparing began in it."""
    def __init__(s, t, visit): s.begun, s.visit, s.settled, s.first, s.newest, s.places, s.start, s.at = t, visit, False, {}, {}, None, t, t
class Bag:
    def __init__(s, collected, off=()):
        s.collected, s.off = collected, set(off)     # `off`: parts of the rule left out, to see what each is worth; "J": never join two parts
        s.total, s.kept, s.used, s.unsure = Counter(), Counter(), Counter(), set()   # `unsure`: names that something left, or that began anew
        s.messages, s.rises, s.views = [], [], {}
        s.part = s.before = None; s.places = [None] * 30; s.visit = 0; s.first_stretch = True; s.first_message = None
    def told(s, t, x, n):
        s.total[x] += n
        if s.first_message is None: s.first_message = t
        for r in s.rises:       # the bag showed this gain already, a moment before its message was read
            if r[1] == x and r[2] > 0 and t - LATE <= r[0] <= t and n:
                k = min(n, r[2]); r[2] -= k; n -= k; s.messages.append((r[0], x, k))
        if n: s.messages.append((t, x, n))
    def between(s, x, a, b): return sum(n for t, y, n in s.messages if y == x and a < t <= b)
    def closed(s): s.part = s.before = None; s.places = [None] * 30
    def look(s, t, part, cells):
        """One new picture with the tab in it. `part`: where the scroll bar stands, None when that is covered."""
        if part is None: s.before = None; return
        if part != s.part: s.closed(); s.part = part; s.visit += 1
        changed = []
        for i, c in enumerate(cells):
            if c is None or s.before is None or s.before[i] != c: continue   # two pictures in a row must agree
            old = s.places[i]
            if c == "?" and old and named(old[0]): continue                  # it lost its name: the item stays, with its old time
            if old and old[0] != c: changed.append((old[0], c))
            s.places[i] = (c, t)
        s.before = cells
        if changed and "G" not in s.off:   # what is remembered under the hand ends once a stack may have been moved
            moved = any(not (named(a) and named(b) and a[0] == b[0] and b[1] >= a[1]) for a, b in changed)
            touched = {c[0] for pair in changed for c in pair if named(c)}
            for i, p in enumerate(s.places):
                if p and p[1] < t and (moved or named(p[0]) and p[0][0] in touched and cells[i] in (None, "?")): s.places[i] = None
        if all(s.places):
            s.sight(t, part, list(s.places))
            if "J" not in s.off and part != "whole":
                a, b = s.views.get("top"), s.views.get("end")
                if a and b and a.at >= t - 10 and b.at >= t - 10:
                    top, end = a.places, b.places
                    if any(named(p[0]) != named(q[0]) or named(p[0]) and p[0][0] != q[0][0] for p, q in zip(top[10:], end[:20])): return   # something moved in between
                    s.sight(t, "whole", [*top[:10], *[max(p, q, key=lambda c: c[1]) for p, q in zip(top[10:], end[:20])], *end[20:]])
    def sight(s, t, part, places):
        now, times = Counter(), {}
        free = min([at for c, at in places if c == ""], default=t)
        for c, at in places:
            if named(c): now[c[0]] += c[1]; times[c[0]] = min(times.get(c[0], at), at)
        blank = sum(c == "?" for c, _ in places)
        v = s.views.get(part)
        if v is None: v = s.views[part] = View(t, s.visit)
        if v.visit != s.visit or t > v.begun + LATE: v.settled = True
        came = Counter()    # what lies in places where it did not lie before, and is no gain: it gained its name, or was carried here
        had_blank = bool(v.places) and any(c == "?" for c, _ in v.places)
        if v.places:
            for (a, _), (b, _) in zip(v.places, places):
                if named(b) and (a == "?" or part != "whole" and "V" not in s.off and not (named(a) and a[0] == b[0])): came[b[0]] += b[1]
        for x in set(now) | set(v.newest):
            at, n, old = times.get(x, free), now[x], v.newest.get(x)
            before = old[:2] if old else (v.start, 0) if v.places else None
            naming = 0 if "E" in s.off or not before else min(came[x], max(0, n - before[1])) if old else n if had_blank else came[x]
            if before and at - before[0] <= LATE:
                rise = n - naming - before[1] - s.between(x, before[0], at)
                if rise > 0: s.rises.append([at, x, rise])
            if not v.settled: v.first[x] = (at, n)
            elif not old: v.first[x] = (at, n) if naming else (v.start, 0)
            elif n < old[1] and blank > old[2] and "N" not in s.off: continue    # it may only have lost its name
            else:
                if naming: v.first[x] = (v.first[x][0], v.first[x][1] + naming)
                if n < old[1] or naming: s.unsure.add(x)
            v.newest[x] = (at, n, blank)
        if not v.settled: v.start = free
        v.places, v.at = places, t
    def compared(s, v, x):
        """(difference, what the messages told in between), or None."""
        if v is None or x not in v.newest or not (v.first[x][1] or v.newest[x][1]): return None
        return v.newest[x][1] - v.first[x][1], s.between(x, v.first[x][0], v.newest[x][0])
    def correction(s, x):
        w = s.compared(s.views.get("whole"), x)
        parts = [p for k, v in s.views.items() if k != "whole" and (w is None or v.at > s.views["whole"].at) for p in [s.compared(v, x)] if p]
        got = [(max(0, d - m), max(0, -d)) for d, m in parts]
        if w: d, m = w; got.append((max(0, d) - m, 0) if s.collected else (max(0, d - m), max(m, d) - d))
        return max([g for g, _ in got], default=0), 0 if s.collected else max([u for _, u in got], default=0)
    def names(s): return set(s.total) | set(s.kept) | {x for v in s.views.values() for x in v.newest}
    def forget(s):
        """A shop, a pause or a restart: what was compared so far stays, and a new stretch begins."""
        for x in s.names():
            c, u = s.correction(x); s.kept[x] += c; s.used[x] += u
        s.views, s.messages, s.first_stretch = {}, [], False; s.closed()
    def count(s, x):
        c, u = s.correction(x); return s.total[x] + s.kept[x] + c, s.used[x] + u
    def checked(s, x):
        """Everything since Start lies between two sights of the whole tab, and nothing of it left the bag."""
        w = s.views.get("whole")
        if not (s.first_stretch and s.collected and w and w.settled and x in w.newest and w.begun <= ASK) or x in s.unsure: return False
        return (s.first_message is None or s.first_message > w.start) and w.first[x][0] <= w.start and not s.between(x, w.newest[x][0], 1e9)
