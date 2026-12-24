"""Tries the counting rule of the program (`bag.py`) on made-up grinds and prints how often it was right. From the repository's top folder,
`PYTHONPATH=.:tests python <this file> 400` for 400 grinds a scene, which takes 8 minutes on four processors. `--apart` never joins the top and the
end of a larger tab. Further words choose the scenes whose name holds one of them, and print the first counts that were wrong."""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import replace
from functools import partial
from multiprocessing import Pool

from leafpeek.plugins.progression_tracker.bag import Bag
from made_up_grinds import ARROWS, EQUIPMENT, PLAY, SCENES, Scene, grind


class Apart(Bag):
    """Never joins the top and the end of a larger tab."""

    def _join(self, time: float, part: float | str) -> None:
        pass


def one(seed: int, scene: Scene, bag_of: type[Bag]) -> tuple[int, list]:
    return seed, grind(seed, scene, bag_of)


def score(scene: Scene, grinds: int, bag_of: type[Bag], pool) -> tuple[Counter, list]:
    c, wrong = Counter(), []
    for seed, results in pool.imap_unordered(partial(one, scene=scene, bag_of=bag_of), range(5000, 5000 + grinds), 10):
        for r in results:
            over, used_over = r.gained - r.truth, r.used - r.truly_used
            c.update({"counts": 1, "right": over == 0, "high": over > 0, "low": over < 0, "shown": r.gained, "truth": r.truth, "by messages": r.by_messages,
                      "marked": r.checked, "marked right": r.checked and over == 0, "marked high": r.checked and over > 0, "used": r.used, "truly used": r.truly_used,
                      "used high": used_over > 0, "below": r.gained < r.by_messages, "ever high": r.highest > 0, "ever high by over 3": r.highest > 3})
            c["most"], c["used most"], c["ever most"] = max(c["most"], over), max(c["used most"], used_over), max(c["ever most"], r.highest)
            if over > 0 or used_over > 0 and scene.tab == "use" or r.checked and over:
                wrong.append((seed, r))
    return c, sorted(wrong, key=lambda found: found[0])


def line(name: str, c: Counter) -> str:
    def share(what: str, of: str = "counts") -> str:
        return f"{100 * c[what] / max(1, c[of]):5.1f}%"
    return (f"{name:32} right {share('right')} high {share('high')} (most {c['most']:2}) low {share('low')} | {share('shown', 'truth')} of the truth, messages {share('by messages', 'truth')} | "
            f"marked {share('marked')}, right {share('marked right', 'marked')}, high {share('marked high', 'marked')} | used {share('used', 'truly used')} high {share('used high')} (most {c['used most']}) | "
            f"ever high {share('ever high')}, by over 3 {share('ever high by over 3')} (most {c['ever most']})"
            f" | below the messages {share('below')}")


if __name__ == "__main__":
    words = sys.argv[2:]
    bag_of = Apart if "--apart" in words else Bag
    words = [word for word in words if word != "--apart"]
    with Pool(4) as pool:
        for tab in ("etc", "use", "equip"):
            print("==", tab, flush=True)
            for name, scene in {"etc": SCENES | PLAY, "use": SCENES | PLAY | ARROWS, "equip": EQUIPMENT}[tab].items():
                if words and not any(word in name for word in words):
                    continue
                counts, wrong = score(replace(scene, tab=tab), int(sys.argv[1]), bag_of, pool)
                print(line(name, counts), flush=True)
                for found in wrong[:6] if words else ():
                    print("   ", *found)
