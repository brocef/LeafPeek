// Written by `cargo dev look` from leafpeek/look/look.json. Never edit this by hand: change that file and run the command.

/** The colours of LeafPeek's look. */
export const LOOK = {
  colours: {
    /** the surface */
    canopy: "#17211E",
    /** a raised surface */
    understory: "#1F2C28",
    /** borders and dividers */
    bark: "#34463F",
    /** main text */
    vellum: "#ECE7D8",
    /** secondary text */
    lichen: "#A8B3A5",
    /** faint text, at caption size or larger */
    moss: "#6E7C72",
    /** the accent: what can be clicked, what is chosen, the player's own */
    lantern: "#9FB7FF",
    /** the web app's ground under its cards; text fields and tiles */
    loam: "#121A17",
  },
  /** What LeafPeek draws for each `tone`: its colour on a dark surface, its marks, and its chip, a label with a colour behind the text. `strengths` are the chips for `strength` 1 to 3. */
  tones: {
    /** read well; a good deal */
    good: {
      colour: "#7FD68A",
      mark: "✓",
      price_mark: "▼",
      chip: { fill: "#7FD68A", text: "#17211E" },
      strengths: { 1: { fill: "#3E6A47", text: "#ECE7D8" }, 2: { fill: "#5EA56A", text: "#17211E" }, 3: { fill: "#7FD68A", text: "#17211E" } },
    },
    /** failed; a bad deal; a problem */
    bad: {
      colour: "#FF7A66",
      mark: "✕",
      price_mark: "▲",
      chip: { fill: "#FF7A66", text: "#17211E" },
      strengths: { 1: { fill: "#7A4038", text: "#ECE7D8" }, 2: { fill: "#C56F61", text: "#17211E" }, 3: { fill: "#FF7A66", text: "#17211E" } },
    },
    /** needs attention but works */
    warning: {
      colour: "#F2C14E",
      mark: "!",
      price_mark: null,
      chip: { fill: "#F2C14E", text: "#17211E" },
      strengths: null,
    },
    /** not read, not known */
    unknown: {
      colour: "#97A09A",
      mark: "?",
      price_mark: null,
      chip: { fill: "#97A09A", text: "#17211E" },
      strengths: null,
    },
    /** shown from memory, not read now */
    remembered: {
      colour: "#C9A6F5",
      mark: null,
      price_mark: null,
      chip: { fill: "#C9A6F5", text: "#17211E" },
      strengths: null,
    },
    /** neutral news; the player's own */
    info: {
      colour: "#9FB7FF",
      mark: null,
      price_mark: null,
      chip: { fill: "#9FB7FF", text: "#17211E" },
      strengths: null,
    },
    /** the default */
    neutral: {
      colour: "#ECE7D8",
      mark: null,
      price_mark: null,
      chip: { fill: "#A8B3A5", text: "#17211E" },
      strengths: null,
    },
  },
} as const;
