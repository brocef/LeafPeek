@echo off
rem A double click on this file opens a console window and starts LeafPeek with its overlay on the game.
title LeafPeek
echo LeafPeek runs while this window is open. To end it, use Shut down in its settings, not the X of this window.
"%~dp0leafpeek.exe" run --overlay
echo.
echo LeafPeek has ended.
pause
