// A certificate for 127.0.0.1 that the tests make themselves, for pages at https. Node can sign and cannot write one, so its few parts are put together here, as RFC 5280 names them. Nobody trusts it: a browser is told its
// key's checksum and takes it from this server alone.
import { createHash, generateKeyPairSync, randomBytes, sign } from "node:crypto";

const DAY = 86_400_000; // milliseconds

/** One value in DER: its kind, its length, and what is in it. */
function der(kind, ...parts) {
  const inside = Buffer.concat(parts), { length } = inside;
  return Buffer.concat([Buffer.from(length < 128 ? [kind, length] : length < 256 ? [kind, 0x81, length] : [kind, 0x82, length >> 8, length & 255]), inside]);
}
const list = (...parts) => der(0x30, ...parts), id = (hex) => der(0x06, Buffer.from(hex, "hex"));
const time = (at) => der(0x17, Buffer.from(`${new Date(at).toISOString().replace(/[-:T]|\.\d+/g, "").slice(2)}`)); // UTCTime, until 2049

/** @returns `key` and `cert` for a server, `spki` for Chromium's `--ignore-certificate-errors-spki-list`, `der` the certificate itself, and `print` its SHA-256 */
export function certificate() {
  const { privateKey, publicKey } = generateKeyPairSync("ec", { namedCurve: "P-256" });
  const spki = publicKey.export({ type: "spki", format: "der" }), signs = list(id("2a8648ce3d040302")); // ECDSA with SHA-256
  const name = list(der(0x31, list(id("550403"), der(0x0c, Buffer.from("LeafPeek's tests")))));
  const others = list(id("551d11"), der(0x04, list(der(0x87, Buffer.from([127, 0, 0, 1]))))); // the address that it is for
  const its = list(der(0xa0, der(0x02, Buffer.from([2]))), der(0x02, Buffer.from([1]), randomBytes(8)), signs, name, list(time(Date.now() - DAY), time(Date.now() + 9 * DAY)), name, spki, der(0xa3, list(others)));
  const whole = list(its, signs, der(0x03, Buffer.from([0]), sign("sha256", its, privateKey)));
  const sum = (data) => createHash("sha256").update(data).digest();
  return {
    key: privateKey.export({ type: "pkcs8", format: "pem" }), cert: `-----BEGIN CERTIFICATE-----\n${whole.toString("base64").match(/.{1,64}/g).join("\n")}\n-----END CERTIFICATE-----\n`,
    der: whole, spki: sum(spki).toString("base64"), print: sum(whole),
  };
}
