// A picture as a page's canvas writes it, made here.
import { crc32, deflateSync } from "node:zlib";

export const SIGNATURE = Buffer.from("\x89PNG\r\n\x1a\n", "latin1");
export const number = (value: number) => { const four = Buffer.alloc(4); four.writeUInt32BE(value); return four; };
export const part = (name: string, data: Buffer = Buffer.alloc(0)) => {
  const named = Buffer.concat([Buffer.from(name, "latin1"), data]);
  return Buffer.concat([number(data.length), named, number(crc32(named))]);
};
export const header = (width: number, height: number, rest = [8, 2, 0, 0, 0]) => part("IHDR", Buffer.concat([number(width), number(height), Buffer.from(rest)]));

/** @param grey of every pixel, or the bytes of all rows, each with the way in which it is written in front
 * @param level how well it is packed; 0 makes a file about as large as its pixels */
export const pngOf = (width: number, height: number, grey: number | Buffer = 120, level = 6) =>
  Buffer.concat([SIGNATURE, header(width, height), part("IDAT", deflateSync(typeof grey === "number" ? Buffer.alloc((1 + 3 * width) * height, grey).map((value, at) => (at % (1 + 3 * width) === 0 ? 0 : value)) : grey, { level })), part("IEND")]);
