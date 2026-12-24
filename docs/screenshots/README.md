# The README's pictures

They show LeafPeek's own web page and overlay, with invented data: the shops, their sellers, the prices and the character do not exist. `tools/readme_pictures.py` makes them. A real host reads a made game window, and nothing is captured from a screen.

| Picture | What it shows |
|---|---|
| `overlay.png` | The overlay beside a shop. A plain sketch stands in the place of the game |
| `overview.png` | The web page's Overview, with an open shop and a running session |
| `market-analyzer.png` | The Market Analyzer's page, with an open shop |

## Names

**No name of a real player may be readable in a picture here:** no seller, character, shop title or chat.

- **Use the invented data.** Its names say themselves that they are invented: `ShopOne`, `YourName`.
- **Should a picture ever show a real game window,** cover every name and the whole chat before the picture is saved, with a full block of one colour. Do not blur them: a blur can be undone.

None of the game's own drawings may be in them either.

## Making them again

After a page or the overlay has changed, at the repository's root:

```sh
.venv/bin/python tools/readme_pictures.py            # all of them
.venv/bin/python tools/readme_pictures.py overlay    # only this one
```

- **It needs** the `dev` extra ([CONTRIBUTING.md](../../CONTRIBUTING.md#setting-up)) and a Chromium, Chrome or Edge, which it runs without a window. The overlay's picture needs a Mac or Windows.
- **Look at each picture** before you commit it. `--to FOLDER` writes them somewhere else first.
- **To show another picture in the README,** add it to `PICTURES` and its name to `IN_README` in the script.
- **The README links to them by their full address on GitHub,** so that they show elsewhere too. A new picture therefore shows there only once it is in `main`.
- **A picture has at most 300 KB.** The script stops when one has more: give it a smaller size in `PICTURES`.
- **Each picture in the README** has an `alt` text that says what it shows. Change it when the picture shows something else.
