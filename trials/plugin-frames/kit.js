// A stand-in for the kit, in the plugin's worker. A hostile plugin goes around it by `kit.port`.
onmessage = async ({ data: { plugin }, ports: [port] }) => {
  let taken = null;
  const kit = {
    port, state: null,
    draw: (text) => port.postMessage("draw " + text),
    /** One at a time: settled when the reader has the file. */
    write: (name, bytes) => new Promise((settle) => {
      taken = settle;
      port.postMessage(`file ${bytes.byteLength} ${name}`);
      port.postMessage(bytes, [bytes]);
    }),
  };
  port.onmessage = ({ data }) => (data === "taken" ? taken?.() : kit.state?.(data));
  const { default: start } = await import(URL.createObjectURL(new Blob([plugin], { type: "text/javascript" })));
  port.postMessage("ready");
  start(kit);
};
