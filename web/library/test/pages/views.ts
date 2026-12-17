// Views built for the page tests, as the host's view() gives them (leafpeek/host/host.py, `view` and `_plugin_view`).

export function pluginEntry(name: string, fields: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    name, title: name, short_title: name, on: true, problem: "", started: true, shown: true,
    settings: { started: true, shown: true }, own_page: false, panel: [], shapes: [], ...fields,
  };
}

export function view(fields: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    picture: [1366, 768], scale: 1, status_bar: null, areas: {}, minimap_right: null, notices: [], notice: "",
    settings: {}, reading: { state: "reading", reason: null, per_second: 4 }, declarations: { core: [] }, plugins: [],
    ...fields,
  };
}

/** Three plugins: on; off; on with a problem. */
export function threePlugins(): Record<string, unknown> {
  return view({
    plugins: [
      pluginEntry("kills", { title: "Kill Counter", panel: [{ type: "stat", label: "Kills", value: 12 }] }),
      pluginEntry("debugger", { title: "Debugger", on: false, started: false }),
      pluginEntry("market", { title: "Market Analyzer", problem: "It stopped: no prices." }),
    ],
  });
}
