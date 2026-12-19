## For plugin authors

- A plugin that is on when LeafPeek starts now gets every event it asked for from the first picture on. Before, a plugin whose program
  started slowly could miss `stint_started`, `game_window_found` and the first values' events. A plugin turned on later, or started
  again after a crash, gets the events from its start on, and reads the state to know where things stand (docs/plugins.md, "Which
  events a plugin gets").
