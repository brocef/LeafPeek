# Plan of the epic

On 27 December 2026 the owner asked to start the migration without more testing of the trial, with no limit on agents at once.

**All Rust work meets on the branch `rust-next`.** It goes into `main` beside Python before 0.4.0, once the tests on both computers and a review passed. Players get nothing of it before 0.4.0, and Python leaves `main` with 0.4.1.

## First wave, side by side (Mac)

Thirteen agents, each with files of its own: ground (`types`, `plugin`), engine, helpers and tables, descriptions, inventory, player shop, gain messages and minimap, screens before play with the channels and the Cash Shop, overlay layout, `mac`, Tracker, Debugger and Party Quester, web server with the overlay link. The parts that build on others start with their books of answers, which Python writes, and take the interfaces as soon as they are pushed.

## Side by side on the Windows PC

The Market Analyzer, `windows`, and `host` with settings, the plugin protocol and `host-process`. The small readers went to the Mac, since building Rust on the PC still waits for the owner's answer there. Until then the PC writes the books of its parts, in Python.

## Second wave

Recordings and the developers' tools, the commands, the Development plugin, `web` with the worker, the updated site. Then joining, the owner's trials, and the switch, as the spec says.

## What each part must bring

A book of answers, its faults planted and noticed, its list of the Python tests, a fresh review. The overlay link (`page_link`) is also reviewed by a person before it goes into `main`.
