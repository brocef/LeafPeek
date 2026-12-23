"use client";
import { useEffect } from "react";
import { tellTabs } from "../tabs.ts";

/** Tells the browser's other tabs that nobody is signed in. When somebody signs in in one of them, this page asks the server again, which leads on to the player's page. */
export function Tabs() {
  useEffect(() => tellTabs(null, () => location.reload()), []);
  return null;
}
