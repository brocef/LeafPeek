// Testing Library unmounts what a test drew only when Vitest's globals are on; they are off here, so it is done by hand.
import { afterEach } from "vitest";

afterEach(async () => {
  if (typeof document === "undefined") return;
  const { cleanup } = await import("@testing-library/react");
  cleanup();
  for (const style of document.head.querySelectorAll("style[data-lp-test]")) style.remove();
});
