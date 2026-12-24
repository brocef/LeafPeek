// Reads a picture that somebody sent, before it is kept: a PNG as a page's canvas writes it, and nothing else. What is kept is written anew from its header, its data and its end, so nothing goes along that no one sees in the
// picture: no text, no place, no second picture, nothing behind the end.
import { crc32, inflateSync } from "node:zlib";

export type Picture = { width: number; height: number; png: Buffer };

/** No game's window is larger. Together they bound what is unpacked: 30 MB. */
export const MOST = { side: 8192, pixels: 10_000_000 } as const;

const SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

/** Each part of the file has its length, its name, its data and a check sum of the last two. Undefined unless the file is a row of whole parts that are right. */
function partsOf(file: Buffer): { name: string; data: Buffer }[] | undefined {
  if (!file.subarray(0, 8).equals(SIGNATURE)) return undefined;
  const parts = [];
  for (let at = 8; at < file.length;) {
    if (file.length - at < 12) return undefined;
    const length = file.readUInt32BE(at), end = at + 8 + length;
    if (length > file.length - at - 12 || crc32(file.subarray(at + 4, end)) !== file.readUInt32BE(end)) return undefined;
    parts.push({ name: file.toString("latin1", at + 4, at + 8), data: file.subarray(at + 8, end) });
    at = end + 4;
  }
  return parts;
}

function part(name: string, data: Buffer): Buffer {
  const whole = Buffer.alloc(12 + data.length);
  whole.writeUInt32BE(data.length, 0);
  whole.write(name, 4, "latin1");
  data.copy(whole, 8);
  whole.writeUInt32BE(crc32(whole.subarray(4, 8 + data.length)), 8 + data.length);
  return whole;
}

/** Whether the packed data are exactly the rows of such a picture, with nothing behind them. */
function fits(data: Buffer, width: number, height: number): boolean {
  const row = 1 + 3 * width;
  try {
    // It never unpacks more than the size allows, however much a small file claims to hold.
    const { buffer, engine } = inflateSync(data, { maxOutputLength: row * height, info: true }) as unknown as { buffer: Buffer; engine: { bytesWritten: number } };
    if (buffer.length !== row * height || engine.bytesWritten !== data.length) return false;
    for (let at = 0; at < buffer.length; at += row) if (buffer[at]! > 4) return false; // each row begins with one of five ways to write it
    return true;
  } catch {
    return false;
  }
}

/** The picture, or undefined when it is none that we take: 8 bits for each of red, green and blue, not interlaced, no larger than `MOST`. How many bytes a file may have is for whoever calls. */
export function readPicture(bytes: Uint8Array): Picture | undefined {
  const parts = partsOf(Buffer.from(bytes.buffer, bytes.byteOffset, bytes.byteLength));
  if (!parts) return undefined;
  // A name that begins with a small letter says that a picture can be shown without this part. Those are left out.
  const needed = parts.filter(({ name }) => !/^[a-z]/.test(name));
  const [header, end, data] = [needed[0], needed.at(-1), needed.slice(1, -1)];
  if (parts[0]?.name !== "IHDR" || header?.data.length !== 13 || parts.at(-1)?.name !== "IEND" || end?.data.length !== 0 || data.length === 0 || data.some(({ name }) => name !== "IDAT")) return undefined;
  const [width, height] = [header.data.readUInt32BE(0), header.data.readUInt32BE(4)];
  if (width < 1 || height < 1 || width > MOST.side || height > MOST.side || width * height > MOST.pixels) return undefined;
  if (!header.data.subarray(8).equals(Buffer.from([8, 2, 0, 0, 0]))) return undefined;
  const packed = Buffer.concat(data.map(({ data }) => data));
  if (!fits(packed, width, height)) return undefined;
  return { width, height, png: Buffer.concat([SIGNATURE, part("IHDR", header.data), part("IDAT", packed), part("IEND", end.data)]) };
}
