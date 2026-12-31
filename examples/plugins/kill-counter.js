/* leafpeek-plugin
name: kill_counter
title: Kill Counter
version: 1.2.0
kit: 1
events: [exp_received]
reads: []
*/

// LeafPeek calls this function once, when the plugin starts.
export default (leafpeek) => {
  let kills = 0;

  // The game told of EXP that the character received.
  leafpeek.on("exp_received", () => {
    kills += 1;
  });

  // What the plugin shows. LeafPeek asks for it several times a second.
  leafpeek.draw(() => [{ type: "stat", label: "Kills", value: { number: kills } }]);
};
