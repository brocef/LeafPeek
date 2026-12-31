#!/bin/sh
# A double click on this file opens the Terminal and starts LeafPeek's overlay.
echo "The overlay runs while this window is open. To end it, use Close overlay in its settings, press Ctrl+C here, or close this window."
exec "$(dirname "$0")/leafpeek-overlay"
