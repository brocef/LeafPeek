"use client";
// The parts of the reader's files. They are named by the list that lies beside those very files, so that it is always the right one.
import { useEffect, useState } from "react";

/** One entry of the reader's packages.json, as far as it is shown. */
type Part = { name: string; version: string; licence: string; source: string; recipe?: string };

export function Parts({ reader }: { reader: string }) {
  const [parts, setParts] = useState<Part[] | "looks" | "failed">("looks");
  const list = `/reader/${reader}/packages.json`;
  useEffect(() => {
    const left = new AbortController();
    fetch(list, { signal: left.signal })
      .then(async (answer) => {
        if (!answer.ok) throw new Error(`status ${answer.status}`);
        setParts(await answer.json() as Part[]);
      })
      .catch(() => { if (!left.signal.aborted) setParts("failed"); });
    return () => left.abort();
  }, [list]);

  return (
    <>
      <p>LeafPeek&apos;s reader is made of these parts. <a href={`/reader/${reader}/licences.txt`}>The texts of all these licences</a> are in one file, and <a href={list}>the list</a> in another.</p>
      {parts === "failed" && <p>The list of the parts could not be loaded.</p>}
      {Array.isArray(parts) && (
        <div className="lp-table">
          <table>
            <thead><tr><th>Part</th><th>Version</th><th>Licence</th><th>Source</th></tr></thead>
            <tbody>
              {parts.map(({ name, version, licence, source, recipe }, at) => (
                <tr key={at /* the list stays as it came, and one name can stand there twice: another version, or a part inside two others */}>
                  <td>{name}</td><td>{version}</td><td>{licence}</td>
                  <td><a href={source}>Source</a>{recipe && <>, <a href={recipe}>how it was built</a></>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
