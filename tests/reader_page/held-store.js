/** Has every save into the first copy wait, until the function that it gives is called. */
export async function holdTheStore(part) {
  const asked = indexedDB.open(`leafpeek:${part}`);
  await new Promise((done, fail) => Object.assign(asked, { onsuccess: done, onerror: fail }));
  const files = asked.result.transaction("files", "readwrite").objectStore("files");
  let holds = true;
  await new Promise((done) => {
    const again = () => { // a transaction lasts for as long as something is asked of it
      done();
      if (holds) files.count().onsuccess = again;
      else asked.result.close();
    };
    files.count().onsuccess = again;
  });
  return () => { holds = false; };
}
