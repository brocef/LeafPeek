#!/bin/sh
# A double click on this file opens the Terminal and starts LeafPeek with its overlay on the game.
echo "LeafPeek runs while this window is open. To end it, use Shut down in its settings, press Ctrl+C here, or close this window."
exec "$(dirname "$0")/leafpeek" run --overlay
