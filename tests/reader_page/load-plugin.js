// Plays the player on the small page of the reader, on its page "Manage plugins", for tests/browser/load-plugin.test.mjs. It is loaded before the page's own script, so that it hears when LeafPeek has saved and when it starts a plugin. A canvas
// stands in for the game's window, so nothing of a screen is taken, and what the player would choose in the browser's window for files is put into the page's field.
(async () => {
  const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
  const LIMIT = 90_000; // milliseconds, in which the browser loads LeafPeek too
  let savedAt = 0;
  /** The titles of the plugins that were started shut in, in their order, since a player's file can have the name of LeafPeek's own. */
  const started = [];
  /** Whoever runs a test's file outside of its frame, in the page or in a worker of it, is heard here. */
  let ran = 0;
  const signs = new EventTarget();
  new BroadcastChannel("ran").onmessage = () => {
    ran += 1;
    signs.dispatchEvent(new Event("ran"));
  };
  const saves = new EventTarget();
  globalThis.Worker = class extends Worker {
    constructor(...given) {
      super(...given);
      this.addEventListener("message", ({ data }) => {
        if (data?.type === "start_plugin" && data.handed.plugin) started.push(/^title: (.*)$/m.exec(data.handed.plugin.given.file)[1]);
        if (data?.type !== "keeping" || data.savedAt === null) return;
        savedAt = data.savedAt;
        saves.dispatchEvent(new Event("saved"));
      });
    }
  };
  /** Settles once `found` gives something, looked at after each change of the page. */
  const shown = (what, found) => new Promise((done, fail) => {
    const look = () => {
      const its = found();
      if (!its) return;
      clearTimeout(late);
      watching.disconnect();
      done(its);
    };
    const watching = new MutationObserver(look), late = setTimeout(() => fail(new Error(`${what} did not come. The page shows: ${document.body.textContent}`)), LIMIT);
    watching.observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
    look();
  });
  /** All that was done until now is on the disk. LeafPeek saves only when something has changed, and what came before may be saved already; so the Debugger is turned on or off, and the save that begins after that is waited
   * for. A game has to be shared, for its switch. */
  const saved = async () => {
    goes("#/plugin/debugger");
    const its = await shown("the Debugger's switch", () => document.querySelector("h1")?.textContent === "Debugger" && document.querySelector("main button[role=switch]:enabled"));
    const from = Date.now(); // before the press: what it changes can be saved before the page hears of it
    its.click();
    await new Promise((done, fail) => {
      const late = setTimeout(() => fail(new Error("LeafPeek saved nothing")), LIMIT);
      const look = () => {
        if (savedAt < from) return;
        clearTimeout(late);
        done();
      };
      saves.addEventListener("saved", look);
      look();
    });
  };
  const main = () => document.querySelector("main")?.textContent ?? "";
  const says = (words) => shown(words, () => main().includes(words));
  const button = (words) => shown(`the button ${words}`, () => [...document.querySelectorAll("main button:enabled")].find((one) => one.textContent === words && !one.closest("[hidden]")));
  const press = async (words) => (await button(words)).click();
  /** The button of one plugin in the list. */
  const pressOf = async (title, words) => (await shown(`the button ${words} of ${title}`, () => [...document.querySelectorAll(".lp-kept > li")].find((one) => one.querySelector("h3").textContent.includes(title))?.querySelectorAll("button:enabled").values().find((one) => one.textContent === words && !one.closest("[hidden]")))).click();
  const goes = (hash) => { location.hash = hash; };
  const chooses = async (name) => {
    await button("Load a plugin from a file");
    const content = await (await fetch(`/${name}`)).blob(), given = new DataTransfer(), field = document.querySelector("main input[type=file]");
    given.items.add(new File([content], name));
    field.files = given.files;
    field.dispatchEvent(new Event("change", { bubbles: true }));
  };
  const refused = async (name) => {
    await chooses(name);
    return shown(`the refusal of ${name}`, () => { const its = document.querySelector("main [role=alert]")?.textContent; return its?.includes(name) && its; });
  };
  const question = (version) => shown("the question", () => { const its = document.querySelector("main .lp-honest")?.closest("section"); return its?.textContent.includes(version) && its; });
  const drawn = (words) => shown(`the drawing ${words}`, () => document.querySelector("h1")?.textContent.includes("Progression Tracker") && main().includes(words));
  const shares = async () => {
    const picture = new Image();
    picture.src = "/picture.png";
    await picture.decode();
    const canvas = Object.assign(document.createElement("canvas"), { width: picture.width, height: picture.height }), pen = canvas.getContext("2d"), draw = () => pen.drawImage(picture, 0, 0);
    draw();
    setInterval(draw, 100);
    navigator.mediaDevices.getDisplayMedia = async () => canvas.captureStream();
    (await shown("the button to share", () => document.querySelector("#share:enabled"))).click();
  };

  const VISITS = {
    async "picks, looks, loads, and it draws"() {
      const seen = { refused: [] };
      goes("#/plugins");
      await says("You have loaded none.");
      void step("the refusals");
      for (const name of ["large.js", "no-plugin.js", "newer.js", "steers.js"]) seen.refused.push(await refused(name));
      void step("the question");
      await chooses("mine.js");
      seen.asked = (await question("1.0.0")).textContent;
      await shares(); // from now on LeafPeek starts what it has: first its own, and those from files once its own have drawn
      await shown("that LeafPeek's own plugin has drawn ten times", () => started.length > 0 && document.querySelector(".lp-own")?.textContent.includes("Needs about"));
      if (ran > 0 || started.includes("My Tracker") || document.querySelector(".lp-kept")) throw new Error(`Its code ran, or it was loaded, before "Load": ${JSON.stringify({ ran, started })}`);
      const pressed = Date.now();
      await press("Load");
      await says("“My Tracker” was loaded.");
      goes("#/plugin/progression_tracker");
      await drawn("Mine, version 1.0.0, run 1");
      seen.after = { began: Number(/began at (\d+)/.exec(main())[1]) >= pressed, started: [...started], ran };
      void step("one that fails at its start");
      goes("#/plugins");
      await chooses("fails.js");
      await question("1.0.0");
      await press("Load");
      seen.fails = await shown("why it does not run", () => [...document.querySelectorAll(".lp-kept > li")].map((one) => one.textContent).find((text) => text.includes("could not start")));
      await says("Market Analyzer: runs.");
      goes("#/plugins");
      seen.list = await shown("its time", () => { const its = document.querySelector(".lp-kept")?.textContent; return its?.includes("Needs about") && its; });
      await saved();
      return seen;
    },
    async "is there again, goes back, returns, is updated and removed"() {
      const seen = {};
      goes("#/plugins");
      await says("“My Tracker”");
      await shares();
      goes("#/plugin/progression_tracker");
      await drawn("Mine, version 1.0.0, run 2");
      void step("back to LeafPeek's own");
      goes("#/plugins");
      await press("Go back to LeafPeek's own Progression Tracker");
      await says("Progression Tracker: runs.");
      goes("#/plugin/progression_tracker");
      await shown("LeafPeek's own", () => document.querySelector("h1")?.textContent === "Progression Tracker" && !main().includes("Mine, version"));
      void step("the other one again");
      goes("#/plugins");
      await pressOf("My Tracker", "Use this one again");
      goes("#/plugin/progression_tracker");
      await drawn("Mine, version 1.0.0, run 3");
      void step("the update");
      goes("#/plugins");
      await chooses("newer-version.js");
      const its = await question("1.1.0");
      seen.fresh = [...its.querySelectorAll(":scope > div li")].map((one) => one.textContent);
      await press("Load");
      await says("Version 1.1.0.");
      goes("#/plugin/progression_tracker");
      await drawn("Mine, version 1.1.0, run 4");
      void step("the removal without its data");
      goes("#/plugins");
      await pressOf("My Tracker", "Remove…");
      await press("Remove it, but keep its data");
      await says("Removed. What it has kept is still in this browser.");
      await says("Progression Tracker: runs.");
      await saved();
      return seen;
    },
    async "has only its data, gets them back, and is removed with them"() {
      const seen = {};
      goes("#/plugins");
      await says("Removed. What it has kept is still in this browser.");
      await shares();
      await chooses("mine.js");
      seen.warned = (await question("1.0.0")).querySelector(".lp-warned")?.textContent;
      await press("Load");
      goes("#/plugin/progression_tracker");
      await drawn("Mine, version 1.0.0, run 5");
      void step("the removal with its data");
      goes("#/plugins");
      await pressOf("My Tracker", "Remove…");
      await press("Remove it and delete its data…");
      seen.question = document.querySelector("main .lp-question").textContent;
      await press("Delete for good");
      await says("“My Tracker” was removed, and what it had kept was deleted.");
      await pressOf("Fails", "Remove…");
      await press("Remove it and delete its data…");
      await press("Delete for good");
      await says("You have loaded none.");
      await says("Progression Tracker: runs.");
      await saved();
      return seen;
    },
    async "is gone"() {
      goes("#/plugins");
      await says("You have loaded none.");
      const own = await says("Progression Tracker: is on, and runs while a game is shared."), heard = new Promise((settle) => signs.addEventListener("ran", settle, { once: true }));
      await import("/mine.js"); // the control: the file's code, run where it must not be, is heard
      await heard;
      return { own, ran };
    },
    async "is the first of two tabs"() {
      goes("#/plugins");
      await chooses("mine.js");
      await question("1.0.0");
      await press("Load");
      await shares();
      goes("#/plugin/progression_tracker");
      await drawn("Mine, version 1.0.0, run 1");
      await saved();
      return { started };
    },
    async "is the second of two tabs"() {
      goes("#/plugins");
      await says("LeafPeek is open in another tab of this browser. Load and change your plugins there, or close that tab.");
      const button = [...document.querySelectorAll("main button")].find((one) => one.textContent === "Load a plugin from a file");
      await shares();
      await tell("/waits", { started: [...started], frames: document.querySelectorAll("iframe").length, asleep: button.disabled, listed: document.querySelector(".lp-kept") !== null });
      await says("“My Tracker”"); // once the first tab is closed
      goes("#/plugin/progression_tracker");
      await drawn("Mine, version 1.0.0, run 2");
      return { started };
    },
  };

  try {
    const { visit } = await (await fetch("/visit.json")).json();
    await tell("/told", await VISITS[visit]());
  } catch (error) {
    await tell("/failed", String(error?.stack ?? error));
  }
})();
