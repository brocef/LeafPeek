"""A one-off investigation of how the game's window looks to macOS (milestone 0, plan step 6).

Run with the game open: `python -m leafpeek.platform.mac.probe [--save folder]`. It prints what the window
list and ScreenCaptureKit report for every window that could be the game, then captures the largest one with
ScreenCaptureKit and with the older CGWindowListCreateImage, and prints the sizes. It only reads the window list
and takes pictures.
"""

from __future__ import annotations

import argparse
import platform
from pathlib import Path

import AppKit
import Quartz
import ScreenCaptureKit as SCK

from leafpeek.frames import pictures
from leafpeek.platform.mac._bridge import Timeout, cgimage_to_bgr, wait_for

KEYWORDS = ("maplestory", "wine", "crossover")  # owner names only: titles matched a Discord window once


def candidates() -> list[dict]:
    options = Quartz.kCGWindowListOptionAll | Quartz.kCGWindowListExcludeDesktopElements
    found = []
    for info in Quartz.CGWindowListCopyWindowInfo(options, Quartz.kCGNullWindowID) or []:
        owner = str(info.get(Quartz.kCGWindowOwnerName, "") or "")
        if any(k in owner.lower() for k in KEYWORDS):
            found.append(dict(info))
    return found


def screens() -> list[str]:
    lines = []
    for screen in AppKit.NSScreen.screens():
        f = screen.frame()
        lines.append(f"  screen {screen.localizedName()}: origin ({f.origin.x:.0f}, {f.origin.y:.0f}) "
                     f"size {f.size.width:.0f} × {f.size.height:.0f} points, backing scale {screen.backingScaleFactor()}")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--save", type=Path, help="a folder to save the captured pictures in (PNG)")
    args = parser.parse_args()

    print(f"macOS {platform.mac_ver()[0]}")
    print(f"screen recording permitted (preflight): {Quartz.CGPreflightScreenCaptureAccess()}")
    print("screens (AppKit coordinates, origin bottom-left):")
    print("\n".join(screens()))

    windows = candidates()
    print(f"\nwindow list: {len(windows)} candidate window(s)")
    for info in windows:
        b = info.get(Quartz.kCGWindowBounds, {})
        print(f"  id {info.get(Quartz.kCGWindowNumber)}  owner {info.get(Quartz.kCGWindowOwnerName)!r}  "
              f"pid {info.get(Quartz.kCGWindowOwnerPID)}  title {info.get(Quartz.kCGWindowName)!r}  "
              f"layer {info.get(Quartz.kCGWindowLayer)}  on screen {info.get(Quartz.kCGWindowIsOnscreen)}  "
              f"bounds ({b.get('X')}, {b.get('Y')}) {b.get('Width')} × {b.get('Height')}")

    try:
        content, error = wait_for(
            lambda h: SCK.SCShareableContent.getShareableContentExcludingDesktopWindows_onScreenWindowsOnly_completionHandler_(
                False, False, h), timeout=10)
    except Timeout as error:
        print(f"\nScreenCaptureKit: no shareable content ({error})")
        return 1
    if content is None:
        print(f"\nScreenCaptureKit: no shareable content: {error}")
        return 1
    ids = {info.get(Quartz.kCGWindowNumber) for info in windows}
    sck_windows = [w for w in content.windows() if w.windowID() in ids]
    print(f"\nScreenCaptureKit: {len(sck_windows)} of those windows are shareable")
    for w in sck_windows:
        f = w.frame()
        app = w.owningApplication()
        print(f"  id {w.windowID()}  app {app.applicationName() if app else None!r} ({app.bundleIdentifier() if app else None})  "
              f"title {w.title()!r}  on screen {w.isOnScreen()}  layer {w.windowLayer()}  "
              f"frame ({f.origin.x:.0f}, {f.origin.y:.0f}) {f.size.width:.0f} × {f.size.height:.0f}")

    if not sck_windows:
        return 1
    from leafpeek.platform.mac import windows as game_windows

    game = game_windows.MacWindowFinder().find_game_window()
    if game is None:
        print("\nno window matches the game rule")
        return 1
    target = next((w for w in sck_windows if w.windowID() == game.id), None)
    if target is None:
        print(f"\nScreenCaptureKit does not list the game window {game.id}")
        return 1
    print(f"\nlargest: id {target.windowID()}")
    content_filter = SCK.SCContentFilter.alloc().initWithDesktopIndependentWindow_(target)
    rect = content_filter.contentRect()
    print(f"  filter content rect ({rect.origin.x:.0f}, {rect.origin.y:.0f}) {rect.size.width:.0f} × {rect.size.height:.0f}, "
          f"point-to-pixel scale {content_filter.pointPixelScale()}")

    for label, width, height in (("at point size", rect.size.width, rect.size.height),
                                 ("at pixel size", rect.size.width * content_filter.pointPixelScale(),
                                  rect.size.height * content_filter.pointPixelScale())):
        config = SCK.SCStreamConfiguration.alloc().init()
        config.setWidth_(int(width))
        config.setHeight_(int(height))
        config.setShowsCursor_(False)
        try:
            image, error = wait_for(
                lambda h: SCK.SCScreenshotManager.captureImageWithFilter_configuration_completionHandler_(content_filter, config, h),
                timeout=5)
        except Timeout as error:
            print(f"  ScreenCaptureKit capture {label}: no answer ({error})")
            continue
        if image is None:
            print(f"  ScreenCaptureKit capture {label}: failed: {error}")
            continue
        pixels = cgimage_to_bgr(image)
        print(f"  ScreenCaptureKit capture {label}: {pixels.shape[1]} × {pixels.shape[0]} pixels")
        if args.save:
            args.save.mkdir(parents=True, exist_ok=True)
            pictures.write(args.save / f"sck-{label.replace(' ', '-')}.png", pixels)

    legacy = Quartz.CGWindowListCreateImage(
        Quartz.CGRectNull, Quartz.kCGWindowListOptionIncludingWindow, target.windowID(),
        Quartz.kCGWindowImageBoundsIgnoreFraming | Quartz.kCGWindowImageNominalResolution)
    if legacy is None:
        print("  CGWindowListCreateImage: no picture")
    else:
        pixels = cgimage_to_bgr(legacy)
        print(f"  CGWindowListCreateImage (nominal resolution): {pixels.shape[1]} × {pixels.shape[0]} pixels")
        if args.save:
            pictures.write(args.save / "legacy-nominal.png", pixels)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
