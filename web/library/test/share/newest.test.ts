// The worker's half of the share kit. Each test waits for what the kit tells, never for a time.
import { describe, expect, it, vi } from "vitest";
import { NewestPicture } from "../../src/share/newest.js";

/** A picture that counts how often it was closed. */
const picture = (name: string) => ({ name, close: vi.fn() });
type FakePicture = ReturnType<typeof picture>;

function following() {
  let source!: ReadableStreamDefaultController<unknown>;
  const cancelled = vi.fn();
  const pictures = new ReadableStream<unknown>({ start: (controller) => void (source = controller), cancel: cancelled });
  let count = 0;
  let waiting: [number, () => void][] = [];
  const ended = vi.fn();
  let over!: () => void;
  const end = new Promise<void>((done) => (over = done));
  const newest = new NewestPicture(pictures as ReadableStream<VideoFrame>, {
    arrived: () => {
      count += 1;
      waiting = waiting.filter(([wanted, done]) => (count >= wanted ? (done(), false) : true));
    },
    ended: (error) => {
      ended(error);
      over();
    },
  });
  return {
    newest, ended, end, cancelled,
    give: (...given: FakePicture[]) => given.forEach((one) => source.enqueue(one)),
    arrived: (wanted: number) => new Promise<void>((done) => (count >= wanted ? done() : waiting.push([wanted, done]))),
    count: () => count,
    finish: () => source.close(),
    fail: (error: unknown) => source.error(error),
  };
}

describe("NewestPicture", () => {
  it("gives the newest picture once, and closes those it passed over", async () => {
    const share = following();
    const [a, b, c] = [picture("a"), picture("b"), picture("c")];
    expect(share.newest.take()).toBeNull();
    share.give(a, b, c);
    await share.arrived(3);
    expect(share.newest.take()).toBe(c);
    expect(share.newest.take()).toBeNull();
    expect([a, b, c].map((one) => one.close.mock.calls.length)).toEqual([1, 1, 0]); // whoever took c closes it
  });

  it("calls a reader that is an object of a class on that object", async () => {
    class Reader {
      told: unknown[] = [];
      newest: NewestPicture;
      over!: () => void;
      end = new Promise<void>((done) => (this.over = done));
      constructor(pictures: ReadableStream<VideoFrame>) {
        this.newest = new NewestPicture(pictures, this);
      }
      arrived() {
        this.told.push(this.newest.take());
      }
      ended(error: unknown) {
        this.told.push(error);
        this.over();
      }
    }
    const a = picture("a");
    const reader = new Reader(new ReadableStream<unknown>({ start: (source) => (source.enqueue(a), source.close()) }) as ReadableStream<VideoFrame>);
    await reader.end;
    expect(reader.told).toEqual([a, null]);
  });

  it("goes on after a picture was taken", async () => {
    const share = following();
    const [a, b] = [picture("a"), picture("b")];
    share.give(a);
    await share.arrived(1);
    expect(share.newest.take()).toBe(a);
    share.give(b);
    await share.arrived(2);
    expect(share.newest.take()).toBe(b);
    expect(a.close).not.toHaveBeenCalled();
  });

  it("tells the share's end once, and gives nothing after it", async () => {
    const share = following();
    const a = picture("a");
    share.give(a);
    await share.arrived(1);
    share.finish();
    await share.end;
    expect(share.newest.take()).toBeNull();
    expect(a.close).toHaveBeenCalledTimes(1);
    share.newest.stop();
    expect(share.ended.mock.calls).toEqual([[null]]);
  });

  it("tells the end after stop() too, closes what is on its way, and takes no more", async () => {
    const share = following();
    const [a, late] = [picture("a"), picture("late")];
    share.give(a);
    await share.arrived(1);
    share.give(late); // handed to the reading that waits, but not seen yet
    share.newest.stop();
    expect(share.newest.take()).toBeNull(); // at once
    await share.end;
    expect([a, late].map((one) => one.close.mock.calls.length)).toEqual([1, 1]);
    expect(share.count()).toBe(1); // the late one was not told
    expect(share.cancelled).toHaveBeenCalledTimes(1);
    expect(share.ended.mock.calls).toEqual([[null]]);
  });

  it("tells an error of the stream as the end", async () => {
    const share = following();
    const a = picture("a"), error = new Error("the browser gave up");
    share.give(a);
    await share.arrived(1);
    share.fail(error);
    await share.end;
    expect(a.close).toHaveBeenCalledTimes(1);
    expect(share.ended.mock.calls).toEqual([[error]]);
  });
});
