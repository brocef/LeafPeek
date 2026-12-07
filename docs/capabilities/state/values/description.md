As a developer, I can read the current accepted value of anything the engine knows, when it was read and whether it is visible, with one-frame misreads filtered out.
A value counts as visible only when it was accepted in the last picture: while the engine checks whether the character is the same one, the old values are kept but shown as not visible.
