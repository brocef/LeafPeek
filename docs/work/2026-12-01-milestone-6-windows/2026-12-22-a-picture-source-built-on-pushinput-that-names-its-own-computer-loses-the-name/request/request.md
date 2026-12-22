A program can build its own picture source on `PushInput` and name the computer as a class attribute (`pictures_from = "windows"`). Since the merge of 2026-12-22 (8a139b5b) `PushInput.__init__` always sets
`pictures_from`, to None when nothing is given, so the instance hides the class's own value. The pictures are then read with the wrong letters, and the Development plugin does not know the computer.

`tests/test_clips.py::test_the_pictures_come_from_the_computer_of_the_input` fails on main because of it. Nothing that ships with LeafPeek builds a source that way.

**Wanted:** a name given by the class stays unless the program says another. The new property and its check stay.

Origin: found by the full run of the item that added `B`, whose failure the orchestrator overlooked before merging.
