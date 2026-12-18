# Request

Found in the plan review of "The web pages show the level, EXP, HP, MP, name and job…" on 2026-12-18.

The Debugger colours a status-bar label by `visible`, which says that the value was read in the last picture, not that it was
accepted. When EXP is read but not accepted (for example just after a level-up, while the level cannot be read), the label shows the
old EXP in the colour of a current one. Use the rule the web pages' item settles: current only when the value was accepted from the
newest picture. Do it after that item, which adds the time this needs.

## References

- leafpeek/plugins/debugger/main.py, leafpeek/engine/state.py (`observe`, `snapshot`).
