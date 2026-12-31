import { pluginIn } from "./worker.js";

pluginIn(globalThis as never, (address) => import(/* @vite-ignore */ address));
