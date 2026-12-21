As the owner, I can play the game and share it from my browser on one computer, and run LeafPeek and its plugins on another
computer on my home network: `leafpeek browser-share --network` with the reading computer's address lets that computer read the
shared pictures, and `leafpeek browser-app --share <address> --network` lets the share's computer open the plugins' page and use
it. A third program, `leafpeek overlay --app` with the address `browser-app` printed, draws the plugins on the game itself on
the game's computer. Only the computers I name can connect, for that run only, and the share's page stays on the game's computer.
