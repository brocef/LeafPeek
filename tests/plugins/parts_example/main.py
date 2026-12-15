from leafpeek.plugin import Button, Cell, Input, Notice, Outline, Plugin, Row, Stat, Table

plugin, kills, shown = Plugin(), [], {"first": 0, "note": ""}

@plugin.on("exp_received")
def gained(event):
    kills.append(event.data["amount"])

def reset():
    kills.clear()
    shown["first"] = 0

@plugin.draw                     # several times a second
def draw(state):
    place = state.areas.get("exp_text")
    recent = sum(kills[-plugin.settings["kills_counted"]:])
    newest = kills[::-1][shown["first"]:shown["first"] + 5]     # the page of the table shown now
    return [Stat("Kills", Cell(number=len(kills), note=f"{recent:,} EXP from the last ones"), tone="good"),
            Row(Button("Reset", reset), tone="bad"),
            Table(["Kill", "EXP"], [[len(kills) - shown["first"] - n, amount] for n, amount in enumerate(newest)], title="Latest kills",
                  id="latest", total=len(kills), offset=shown["first"], page=lambda first: shown.update(first=min(first, len(kills)))),
            Input("note", "Save", lambda text: shown.update(note=text), placeholder="A note for this session"),
            Notice(f"Note: {shown['note']}" if shown["note"] else "Gain some EXP to count kills."),
            *([Outline(place.x, place.y, place.width, place.height, tone="good")] if place else [])]

plugin.run()
