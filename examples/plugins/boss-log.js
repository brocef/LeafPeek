/* leafpeek-plugin
name: boss_log
title: Boss Log
version: 1.0.0
kit: 1
reads: []
database: true
settings:
  days: {type: integer, default: 365, minimum: 1, maximum: 3650, description: "After so many days a kill is only counted, and its time is forgotten."}
*/

// Keeps when the player killed which boss. They type its name after each kill.
const DAY = 86_400;

export default async ({ clock, database, draw, settings }) => {
  // The whole file is checked here. So open it while the plugin starts, when there is the most time for it
  let db = await database.open("bosses.sqlite3");

  // A later version of this plugin changes its tables here, and sets a higher number
  const { user_version: version } = db.ask("pragma user_version")[0];
  if (version > 1) return draw(() => [{ type: "notice", text: "A newer Boss Log wrote these kills. Load that one again" }]);
  if (version === 0) {
    db.whole(() => {
      db.run("create table kills (id integer primary key, boss text not null, at real not null); create index by_time on kills (at)");
      db.run("create table older (boss text primary key, kills integer not null)");
      db.run("pragma user_version = 1");
    });
  }

  // All of the file lies in memory. So what is old becomes one number for each boss, both steps or none
  db.whole(() => {
    const before = clock.seconds() - settings.days * DAY;
    db.change("insert into older select boss, count(*) from kills where at < ? group by boss on conflict (boss) do update set kills = kills + excluded.kills", [before]);
    db.change("delete from kills where at < ?", [before]);
  });

  // Asked when something has changed, and not at each drawing
  let rows = [];
  const look = () => {
    rows = db.ask(`select boss, sum(kills) as kills, max(at) as last from
      (select boss, count(*) as kills, max(at) as at from kills group by boss union all select boss, kills, null from older)
      group by boss order by last desc limit 20`);
  };
  look();

  let wrong = "";
  let newest = null;

  /** Waits until LeafPeek has the changes, and tells the player when it could not take them. The plugin's log says why by itself. */
  let left, later;
  const save = async () => {
    const its = db;
    clearTimeout(later);
    try {
      await its.saved();
      wrong = "";
    } catch ({ kind }) {
      if (its === left) return; // two changes can fail at once
      if (kind === "not saved") { // the change is still in the open database, and the kit tries again by itself. So ask again, for the notice to go
        wrong = "The last change is not saved yet";
        later = setTimeout(save, 10_000);
        return;
      }
      // There is no room even for what was changed already, or the file is another one. So go back to what LeafPeek has
      left = its;
      wrong = await its.close().then(() => "", () => (kind === "full" ? "There is no room for more kills" : "The last change could not be saved"));
      db = await database.open("bosses.sqlite3");
      newest = null;
      look();
    }
  };
  /** Changes something, all of it or nothing. */
  const keep = async (changes) => {
    try {
      changes();
      look();
    } catch (error) {
      wrong = error.kind === "full" ? "There is no room for more kills" : "The last change could not be saved";
      if (error.kind !== "full") throw error; // into the plugin's log
      return;
    }
    await save();
  };
  const add = (text) => {
    const boss = text.trim().slice(0, 40);
    if (boss) return keep(() => { newest = db.change("insert into kills (boss, at) values (?, ?)", [boss, clock.seconds()]).last; });
  };
  const takeBack = () => keep(() => {
    db.change("delete from kills where id = ?", [newest]);
    newest = null;
  });

  draw(() => [
    { type: "input", id: "add", button: "Killed", placeholder: "The name of a boss", action: add },
    wrong && { type: "notice", text: wrong, tone: "bad" },
    newest !== null && { type: "row", pieces: [{ button: "Take the last one back", id: "back", action: takeBack }] },
    rows.length > 0 && {
      type: "table",
      columns: ["Boss", "Kills", "Last"],
      rows: rows.map(({ boss, kills, last }) => ({ cells: [boss, { number: kills }, last === null ? "long ago" : { time: last }] })),
    },
  ]);
};
