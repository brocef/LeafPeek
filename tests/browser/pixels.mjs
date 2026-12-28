// Reads a PNG as its pixels, without a package: 8 bits for each part of a colour, not interlaced, which is what the tests' pictures and a browser's canvas have. https://www.w3.org/TR/png-3/ says how it is packed.
import assert from "node:assert/strict";
import { inflateSync } from "node:zlib";

const PARTS = { 2: 3, 6: 4 }; // red, green and blue, and with 6 how see-through it is

/** `data`: red, green, blue and how see-through, for each pixel, row after row, as a canvas has them. */
export function pixelsOf(png) {
  assert.equal(png.subarray(1, 4).toString("latin1"), "PNG");
  const packed = [];
  let width, height, parts;
  for (let at = 8; at < png.length;) {
    const size = png.readUInt32BE(at), kind = png.toString("latin1", at + 4, at + 8), inside = png.subarray(at + 8, at + 8 + size);
    if (kind === "IHDR") {
      [width, height, parts] = [inside.readUInt32BE(0), inside.readUInt32BE(4), PARTS[inside[9]]];
      assert.ok(inside[8] === 8 && parts && inside[12] === 0, "a kind of PNG that this does not read");
    } else if (kind === "IDAT") {
      packed.push(inside);
    }
    at += size + 12;
  }
  const rows = inflateSync(Buffer.concat(packed)), long = width * parts, data = new Uint8ClampedArray(width * height * 4).fill(255);
  assert.equal(rows.length, (long + 1) * height);
  let above = new Uint8Array(long);
  for (let y = 0; y < height; y += 1) {
    const how = rows[y * (long + 1)], row = rows.subarray(y * (long + 1) + 1, (y + 1) * (long + 1));
    for (let n = 0; n < long; n += 1) {
      const left = n < parts ? 0 : row[n - parts], up = above[n], corner = n < parts ? 0 : above[n - parts];
      if (how === 1) row[n] += left;
      else if (how === 2) row[n] += up;
      else if (how === 3) row[n] += (left + up) >> 1;
      else if (how === 4) {
        const guess = left + up - corner, [byLeft, byUp, byCorner] = [left, up, corner].map((one) => Math.abs(guess - one));
        row[n] += byLeft <= byUp && byLeft <= byCorner ? left : byUp <= byCorner ? up : corner;
      }
    }
    for (let x = 0; x < width; x += 1) for (let part = 0; part < parts; part += 1) data[(y * width + x) * 4 + part] = row[x * parts + part];
    above = row;
  }
  return { data, width, height };
}
