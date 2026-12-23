// Runs while the image is built, over the folder with the reader's files: it looks whether the proxy would give out each of them, and puts a compressed
// one, ending in .br, beside each that becomes at least 5% smaller. The proxy sends that one to a browser that takes it.
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { brotliCompressSync, constants } from "node:zlib";
import { isFile, isVersion } from "../shared/reader-files.ts";

const folder = process.argv[2];

function stop(what) {
  console.log(`The reader's files cannot be given out as they are. ${what}`);
  process.exit(1);
}

const versions = readdirSync(folder, { withFileTypes: true });
for (const entry of versions) {
  if (!entry.isDirectory()) stop(`${entry.name}: it is no folder, and only a version's folder may stand here.`);
  if (!isVersion(entry.name)) stop(`${entry.name}: its name must hold only letters, digits, ".", "_" and "-", and begin with a letter or digit.`);
}
if (versions.length > 1) stop(`${versions.map(({ name }) => name).sort().join(", ")}: there must be one version.`);

for (const { name: version } of versions) {
  const files = readdirSync(join(folder, version), { withFileTypes: true });
  for (const entry of files) {
    if (!entry.isFile()) stop(`${version}/${entry.name}: it is no file, and a version holds nothing else.`);
    if (!isFile(entry.name) || entry.name.endsWith(".br")) stop(`${version}/${entry.name}: its name must hold only letters, digits, ".", "_" and "-", and must not begin with "." or end in ".br".`);
  }
  if (!files.some(({ name }) => name === "worker.js")) stop(`${version}: it has no worker.js.`);
  for (const { name } of files) {
    const content = readFileSync(join(folder, version, name));
    const packed = brotliCompressSync(content, { params: { [constants.BROTLI_PARAM_QUALITY]: constants.BROTLI_MAX_QUALITY, [constants.BROTLI_PARAM_SIZE_HINT]: content.length } });
    if (packed.length <= content.length * 0.95) writeFileSync(join(folder, version, `${name}.br`), packed);
  }
}
