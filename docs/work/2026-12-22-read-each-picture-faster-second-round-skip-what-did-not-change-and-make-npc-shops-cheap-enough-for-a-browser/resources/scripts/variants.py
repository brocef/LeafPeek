"""python variants.py WORKTREE FOLDER: takes one part of step 9 out of each of four copies of the code (FOLDER/no_lookup, no_channels, no_corners, no_counts), to time each part alone."""
from __future__ import annotations
import subprocess, sys
W, V = sys.argv[1:3]
def show(commit, path): return subprocess.run(["git", "-C", W, "show", f"{commit}:{path}"], capture_output=True, text=True, check=True).stdout
def edit(path, *pairs):
    s = open(path).read()
    for a, b in pairs:
        assert s.count(a) == 1, (path, s.count(a), a[:80]); s = s.replace(a, b)
    open(path, "w").write(s)
# each picture's colours tested one after another, as before the look-up
edit(V + "/no_lookup/leafpeek/engine/find.py", ('''    global _looked_for, _fits
    if pixels.flags''', '''    return cv2.inRange(pixels[piece] if piece[0].step is None else np.ascontiguousarray(pixels[piece]), *colours)
    global _looked_for, _fits
    if pixels.flags'''.replace("    global _looked_for, _fits\n", "")))
# brightness and channels worked out for every pixel, and colours compared with NumPy
old = show("e1a3ed3a^", "leafpeek/engine/colours.py")
old += '''

def within(area, colour, limit=0):
    if not limit: return (area == colour).all(axis=-1)
    return (np.abs(area.astype(np.int16) - np.array(colour, np.int16)) <= limit).all(axis=-1)
'''
open(V + "/no_channels/leafpeek/engine/colours.py", "w").write(old)
# a place whose four corners may be the dot's too is not left out, and the whole picture is tested from 1,500 places, as before
edit(V + "/no_corners/leafpeek/builtin/descriptions.py", ("MOST_COLOURED = 6000", "MOST_COLOURED = 1500"), ("_shapes_may_be_dots(pixels, ys, xs, alone=True)", "_shapes_may_be_dots(pixels, ys, xs)"))
# each digit's place worked out for itself
open(V + "/no_counts/leafpeek/builtin/slots.py", "w").write(show("ef0dfdba^", "leafpeek/builtin/slots.py"))
