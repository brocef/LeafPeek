// Starts doors.js, and tells the test's server what it found.
const { worker, ways, beside } = await (await fetch("/doors.json")).json();
const doors = new Worker(worker, { type: "module" });
doors.onmessage = ({ data }) => fetch("/told", { method: "POST", body: JSON.stringify(data) });
doors.onerror = ({ message }) => fetch("/failed", { method: "POST", body: JSON.stringify(message ?? "doors.js could not be loaded") });
doors.postMessage({ ways, beside });
