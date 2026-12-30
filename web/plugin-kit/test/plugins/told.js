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
// Uses a panel that its manifest does not name, for the tests of what the kit says of that.
export default ({ on, draw, settings }) => {
  let count = 0;
  on("died", () => { count += 1; });
  draw(({ values }) => [values.shop && { type: "notice", text: "a shop" }, { type: "notice", text: `${count} of ${settings.goal} at ${values.level?.value}` }]);
};
