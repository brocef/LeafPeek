import type { Metadata } from "next";
import { connection } from "next/server";
import { readerVersion } from "../../shared/version.ts";
import { READER } from "../../shared/which-reader.ts";
import { Card, TextPage } from "../TextPage.tsx";
import { FFMPEG, OPENCV } from "./ffmpeg.ts";
import { Parts } from "./Parts.tsx";
import { WEB } from "./web.ts";

export const metadata: Metadata = { title: "Licences · LeafPeek" };

/** What this site gives out that others made, and under which licences. As the Privacy Policy, it asks neither Supabase nor the database, and not who is signed in. */
export default async function Licences() {
  await connection(); // drawn for each request, as every page (app/not-found.tsx), and with the reader's version of the program that answers
  const reader = readerVersion();
  return (
    <TextPage title="Licences">
      <p>LeafPeek is free software under the MIT licence, and its source is <a href="https://github.com/brocef/LeafPeek">public</a>. It is made with programs and data of others, which your browser gets
        from this site. Here is what they are, and what their makers ask to be said.</p>
      {READER === "python" && <OfOpenCV />}
      <Card title="Data about the game">
        <p>Data from <a href="https://osmsdataexplorer.com">OSMS Data Explorer</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. LeafPeek keeps a part of it, in another form:{" "}
          <a href="https://github.com/brocef/LeafPeek/blob/main/docs/game-data.md">what was changed</a>.</p>
      </Card>
      <Card title="Names and pictures from the game">
        <p>They are © Nexon, and no licence here covers them. LeafPeek is not made or endorsed by Nexon.</p>
      </Card>
      {reader && <Card title="What reads the game in your browser"><Parts reader={reader} /></Card>}
      <Card title="The pages of this site">
        <p>Their scripts hold these programs and pictures by others. Each opens to the text of its licence.</p>
        {WEB.map(({ name, version, address, text }) => (
          <details key={name}>
            <summary>{name}{version && ` ${version}`}</summary>
            <div className="site-text-part"><p><a href={address}>Where it comes from</a></p><pre>{text}</pre></div>
          </details>
        ))}
      </Card>
    </TextPage>
  );
}

/** What the makers of two parts of OpenCV ask to be shown. Only the reader in Python holds it. */
function OfOpenCV() {
  return (
    <>
      <Card title="FFmpeg">
        <p>LeafPeek uses <a href="https://ffmpeg.org">FFmpeg</a> {FFMPEG.version}, which is under the <a href="https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html">GNU Lesser General Public License, version 2.1</a> or
          later. FFmpeg belongs to its own makers, not to LeafPeek&apos;s. It is a part of OpenCV&apos;s one file, and its source was not changed.</p>
        <p>You may change FFmpeg and build that file again. For that there are:</p>
        <ul>
          <li><a href={FFMPEG.source}>FFmpeg&apos;s source</a>, and <a href={FFMPEG.recipe}>how it was built</a></li>
          <li><a href={OPENCV.source}>OpenCV&apos;s source</a>, and <a href={OPENCV.recipe}>how it was built</a></li>
        </ul>
      </Card>
      <Card title="JPEG pictures">
        <p>This software is based in part on the work of the Independent JPEG Group.</p>
      </Card>
    </>
  );
}
