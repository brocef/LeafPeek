// The share kit, the worker's half: the newest picture of a share (see share.ts for what the kit asks and never does).

/** Reads every picture of a share as it comes, keeps the newest and closes the others: pictures left open would make the browser stop giving new ones.
 * When to take one is the reader's affair, so its pace can change during a share. */
export class NewestPicture {
  private readonly reader: ReadableStreamDefaultReader<VideoFrame>;
  private newest: VideoFrame | null = null;
  private over = false;

  /** `arrived` is called after each new picture. `ended` is called once, whatever the end: the share's, `stop()`'s, or an error, which it is given (else null).
   * Neither the page nor the browser learns of an error here: the page then has to stop the share.
   *
   * `ended` can come while a picture that was taken is still being read. So what must not change during the reading waits for three things together: `share.ended` on
   * the page, `ended` here, and the end of the reading under way. A worker that has died tells nothing: the page then ends it itself (`terminate()`), and that stands for the last two. */
  constructor(pictures: ReadableStream<VideoFrame>, on: { arrived(): void; ended(error: unknown): void }) {
    this.reader = pictures.getReader();
    void this.follow(on).then(() => null, (error: unknown) => error).then((error) => {
      this.stop();
      on.ended(error);
    });
  }

  /** The newest picture that was not taken yet, or null. Its size is `displayWidth` x `displayHeight`, and can differ from the last one's.
   * Whoever takes it closes it. After the end there is none. */
  take(): VideoFrame | null {
    const picture = this.newest;
    this.newest = null;
    return picture;
  }

  /** Reads no more. The share itself goes on until the page stops it. */
  stop(): void {
    this.over = true;
    this.take()?.close();
    this.reader.cancel().catch(() => undefined); // a stream that failed says so again
  }

  private async follow(on: { arrived(): void }): Promise<void> {
    for (;;) {
      const { value: picture, done } = await this.reader.read();
      if (done) return;
      if (this.over) picture.close(); // it was on its way when stop() was called
      else {
        this.newest?.close();
        this.newest = picture;
        on.arrived();
      }
    }
  }
}
