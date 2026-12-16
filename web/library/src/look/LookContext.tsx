"use client";
// How the parts get the look the app was given. Empty by default, so with no look a tone's own mark is drawn as none.
import { createContext } from "react";
import type { Look } from "./look.js";

export const LookContext = createContext<Look>({});
