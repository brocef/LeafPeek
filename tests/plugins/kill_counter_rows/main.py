from leafpeek.plugin import Box, Button, Plugin, Row

plugin, kills = Plugin(), []

@plugin.on("exp_received")
def gained(event):
    kills.append(event.data["amount"])

@plugin.draw                     # several times a second
def draw(state):
    place = state.areas.get("exp_text")
    recent = sum(kills[-plugin.settings["kills_counted"]:])
    return [Row(f"{len(kills)} kills, {recent} EXP from the last ones"), Row(Button("Reset", kills.clear)),
            *([Box(place.x, place.y, place.width, place.height)] if place else [])]

plugin.run()
