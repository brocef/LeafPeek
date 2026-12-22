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

import coreDeclarations from "./core-declarations.json" with { type: "json" };

/** The core's settings' values as a new local host has them. */
export const CORE_VALUES = {
  data_folder: "", text_size: 1.0, capture_delay: 0, font_set: "auto", record_moments: true, debug_pictures: true,
  log_file_kb: 1024, log_files_kept: 3, screenshots_kept: 1000, debug_pictures_kept: 100,
};

/** tests/plugins/settings' declarations, as the view gives them (started and shown first, as the core adds them). */
export const SETTINGS_PLUGIN = [
  { name: "started", type: "boolean", default: true, description: "Whether LeafPeek starts this plugin.", minimum: null, maximum: null, restart: false },
  { name: "shown", type: "boolean", default: true, description: "Whether its drawings on the game are shown. It keeps running when they are not.", minimum: null, maximum: null, restart: false },
  { name: "rows_shown", type: "integer", default: 7, description: "Rows shown.", minimum: 1, maximum: 30, restart: false },
  { name: "scale", type: "number", default: 1.5, description: "How large.", minimum: 0.5, maximum: null, restart: false },
  { name: "enabled", type: "boolean", default: true, description: "Whether it works.", minimum: null, maximum: null, restart: false },
  { name: "greeting", type: "text", default: "hello", description: "What it says.", minimum: null, maximum: null, restart: false },
  { name: "lookback_days", type: "integer", default: 7, description: "Days of prices.", minimum: 1, maximum: 30, restart: false },
  { name: "show_deals", type: "boolean", default: true, description: "Whether deals are shown.", minimum: null, maximum: null, restart: false },
];

export const SETTINGS_VALUES = {
  started: true, shown: true, rows_shown: 7, scale: 1.5, enabled: true, greeting: "hello", lookback_days: 7, show_deals: true,
};

/** A view with the core's settings and tests/plugins/settings, with values changed as given. */
export function settingsView(core: Record<string, unknown> = {}, plugin: Record<string, unknown> = {}): Record<string, unknown> {
  const values = { ...SETTINGS_VALUES, ...plugin };
  return view({
    settings: { ...CORE_VALUES, ...core },
    declarations: { core: coreDeclarations, settings: SETTINGS_PLUGIN },
    plugins: [pluginEntry("settings", { title: "Settings", settings: values, started: values.started, shown: values.shown })],
  });
}

/** The view's `controls` as `leafpeek run` gives them to a page on its own computer. */
export function controls(fields: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    here: true, can: ["capture", "screenshots", "configure", "logs", "shut_down"], started_with: "leafpeek run", version: "0.1.0",
    report: "https://github.com/brocef/LeafPeek/issues", captures_in: "~/LeafPeekData/recordings", capture: null, told: [], stopping: false,
    ...fields,
  };
}

/** The same for a page on another computer, which only `leafpeek browser-app --network` lets in. */
export function controlsElsewhere(fields: Record<string, unknown> = {}): Record<string, unknown> {
  return controls({ here: false, can: [], started_with: "leafpeek browser-app", captures_in: null, ...fields });
}
