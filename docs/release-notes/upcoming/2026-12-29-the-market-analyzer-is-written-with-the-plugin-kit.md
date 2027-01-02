## For plugin authors

- What your plugin deletes from its database, or changes there, is overwritten in the file. So a name that you remove, such as another player's, is no longer in it after the next save. In a file that another program made, text that was deleted there can still stand in free room until that room is used again.
- `playBookInTurn` also plays an answer book of a plugin with a database: it lays the rows that the book lays, and compares all tables after each message. A book can also say how far the computer's clock is ahead of LeafPeek's own (docs/plugins.md, "Trying it without the game").
- A text or a row of more than 1,000,000 bytes is refused with a sentence that says so, and that it has to be divided into several rows.
