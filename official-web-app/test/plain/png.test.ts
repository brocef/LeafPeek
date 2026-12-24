// Which files count as a picture (shared/png.ts), with files made here.
import { crc32, deflateSync } from "node:zlib";
import { describe, expect, it } from "vitest";
import { MOST, readPicture } from "../../shared/png.ts";

const SIGNATURE = Buffer.from("\x89PNG\r\n\x1a\n", "latin1");
const number = (value: number) => { const four = Buffer.alloc(4); four.writeUInt32BE(value); return four; };
const part = (name: string, data: Buffer = Buffer.alloc(0)) => {
  const named = Buffer.concat([Buffer.from(name, "latin1"), data]);
  return Buffer.concat([number(data.length), named, number(crc32(named))]);
};
const header = (width: number, height: number, rest = [8, 2, 0, 0, 0]) => part("IHDR", Buffer.concat([number(width), number(height), Buffer.from(rest)]));
/** The rows of a picture, each with the way in which it is written in front. */
const rows = (width: number, height: number, way = 0) => Buffer.concat(Array.from({ length: height }, (_, y) => Buffer.from([way, ...Array.from({ length: 3 * width }, (_, x) => (x + 7 * y) % 256)])));
const file = (...parts: Buffer[]) => Buffer.concat([SIGNATURE, ...parts]);
const PACKED = deflateSync(rows(5, 4)), DATA = part("IDAT", PACKED), END = part("IEND"), GOOD = file(header(5, 4), DATA, END);

describe("a picture that is taken", () => {
  it("is what a canvas writes, and comes out as it was", () => {
    expect(readPicture(GOOD)).toEqual({ width: 5, height: 4, png: GOOD });
    expect(readPicture(new Uint8Array([1, 2, ...GOOD, 3]).subarray(2, 2 + GOOD.length))?.png).toEqual(GOOD);
  });

  it("may have its data in several parts, which become one", () => {
    expect(readPicture(file(header(5, 4), part("IDAT", PACKED.subarray(0, 9)), part("IDAT"), part("IDAT", PACKED.subarray(9)), END))?.png).toEqual(GOOD);
  });

  it("loses every part that no picture needs, wherever it stands", () => {
    const more = ["tEXt", "eXIf", "iTXt", "zTXt", "tIME", "acTL", "fdAT", "prIv"].map((name) => part(name, Buffer.from("MARKER")));
    const read = readPicture(file(header(5, 4), ...more, DATA, ...more, END));
    expect(read?.png).toEqual(GOOD);
  });

  it("has at most 8,192 pixels on a side, and 10,000,000 in all", () => {
    const flat = (width: number, height: number) => readPicture(file(header(width, height), part("IDAT", deflateSync(Buffer.alloc((1 + 3 * width) * height))), END));
    expect(flat(MOST.side, 1)).toMatchObject({ width: 8192, height: 1 });
    expect(flat(4000, 2500)).toMatchObject({ width: 4000, height: 2500 });
    expect([flat(MOST.side + 1, 1), flat(1, MOST.side + 1), flat(4000, 2501)]).toEqual([undefined, undefined, undefined]);
  });
});

describe("no picture", () => {
  const broken = (at: number) => { const copy = Buffer.from(GOOD); copy[at]! ^= 1; return copy; };
  const withRows = (data: Buffer) => file(header(5, 4), part("IDAT", deflateSync(data)), END);

  it.each<[string, Buffer]>([
    ["nothing", Buffer.alloc(0)], ["another kind of file", Buffer.from("\xff\xd8\xff\xe0 JFIF", "latin1")], ["the signature alone", SIGNATURE], ["a page", Buffer.from("<!doctype html><p>")],
    ["no data", file(header(5, 4), END)], ["no end", file(header(5, 4), DATA)], ["no header", file(DATA, END)], ["something before the header", file(part("tEXt"), header(5, 4), DATA, END)],
    ["two headers", file(header(5, 4), header(5, 4), DATA, END)], ["two ends", file(header(5, 4), DATA, END, END)], ["something behind the end", Buffer.concat([GOOD, Buffer.from("MARKER")])], ["a part behind the end", file(header(5, 4), DATA, END, part("tEXt"))],
    ["an end that holds something", file(header(5, 4), DATA, part("IEND", Buffer.from("MARKER")))], ["a header that is too long", file(part("IHDR", Buffer.concat([number(5), number(4), Buffer.from([8, 2, 0, 0, 0, 0])])), DATA, END)],
    ["a palette", file(header(5, 4), part("PLTE", Buffer.alloc(3)), DATA, END)], ["a needed part that nobody knows", file(header(5, 4), part("NEWs"), DATA, END)],
    ["a file cut short", GOOD.subarray(0, -1)], ["a length beyond the file", file(header(5, 4), Buffer.concat([number(2 ** 32 - 1), Buffer.from("IDAT"), PACKED]), END)],
    ["another width than its check sum's", broken(17)], ["other data than their check sum's", broken(45)],
    ["a wrong check sum of the header", broken(29)], ["a wrong check sum of the data", broken(GOOD.length - 16)], ["a wrong check sum of the end", broken(GOOD.length - 1)],
    ["16 bits", file(header(5, 4, [16, 2, 0, 0, 0]), DATA, END)], ["see-through pixels", file(header(5, 4, [8, 6, 0, 0, 0]), DATA, END)], ["grey pixels", file(header(5, 4, [8, 0, 0, 0, 0]), DATA, END)], ["an interlaced one", file(header(5, 4, [8, 2, 0, 0, 1]), DATA, END)],
    ["no width", file(header(0, 4), DATA, END)], ["no height", file(header(5, 0), DATA, END)],
    ["data that are not packed", file(header(5, 4), part("IDAT", rows(5, 4)), END)], ["data cut short", file(header(5, 4), part("IDAT", PACKED.subarray(0, -3)), END)], ["something behind the packed data", file(header(5, 4), part("IDAT", Buffer.concat([PACKED, Buffer.from("MARKER")])), END)],
    ["a row too few", withRows(rows(5, 3))], ["a row too many", withRows(rows(5, 5))], ["a row in a way that there is not", withRows(rows(5, 4, 5))],
  ])("%s", (_, bytes) => {
    expect(readPicture(bytes)).toBeUndefined();
  });

  it("a small file that would unpack to 200 MB is not unpacked further than its size says", () => {
    const bomb = file(header(5, 4), part("IDAT", deflateSync(Buffer.alloc(200_000_000))), END);
    expect(bomb.length).toBeLessThan(250_000);
    const before = process.memoryUsage().arrayBuffers;
    expect(readPicture(bomb)).toBeUndefined();
    expect(process.memoryUsage().arrayBuffers - before).toBeLessThan(20_000_000);
  });
});
