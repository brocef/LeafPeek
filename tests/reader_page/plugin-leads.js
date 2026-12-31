// Shows a frame whose document leads itself to another address once it is handed something, and tells when the browser refuses it. Where it does not, the test's server hears of it.
import { readerForPlugins, tell } from "/plugins.js";

addEventListener("securitypolicyviolation", ({ effectiveDirective, blockedURI }) => void tell("/told", `${effectiveDirective} ${blockedURI.split("?")[0]}`));
readerForPlugins().does("start", { name: "leads" });
