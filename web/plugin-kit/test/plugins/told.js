/* leafpeek-plugin
name: told
title: Told
version: 1.0.0
kit: 1
events: [died]
reads: []
settings:
  goal: {type: number, default: 5, description: "What it counts to."}
*/
// Counts, for the tests of a file with a manifest.
export default ({ on, draw, settings }) => {
  let count = 0;
  on("died", () => { count += 1; });
  draw(({ values }) => [{ type: "notice", text: `${count} of ${settings.goal} at ${values.level?.value}` }]);
};
