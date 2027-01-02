// What tells that the player fights: EXP that rises, MP or HP that falls. Nothing else that LeafPeek reads does. How long a sign holds, the session says.
import type { Event, State } from "@leafpeek/plugin-kit";

/** Seconds: readings of the EXP are usually no further apart. */
const APART = 5;
/** Seconds: for so much time without a reading of the EXP a gain stands at most. Pictures of a page that is hidden come up to about a minute apart. After more, one kill proves nothing of the time before it. */
const REACH = 90;

export interface Sign {
  /** The time of its picture. */
  readonly at: number;
  /** From when on it tells that the player fought. Earlier than `at` only for a gain of EXP after a time without a reading. */
  readonly from: number;
  /** Since when the gain can have come: the last reading of the EXP before it, however long ago, or `at` where that was just before. */
  readonly readAt: number;
  readonly words: "EXP" | "MP" | "HP";
}

const atOnce = (at: number, words: Sign["words"]): Sign => ({ at, from: at, readAt: at, words });

/** Give it every state and every event. What it remembers is of one character, and of a time in which it was given all of them: after any other, such as a pause, take a new one. */
export class Fighting {
  /** The last reading of the EXP. */
  #exp: { value: number; readAt: number } | null = null;
  /** The last reading before a time without one, after which a state had another EXP, until the event of that change comes. */
  #before: number | null = null;
  #mp: number | null = null;
  #hp: number | null = null;

  hear({ kind, time, data }: Event): Sign | null {
    if (kind === "stint_started") {
      [this.#exp, this.#before, this.#mp, this.#hp] = [null, null, null, null];
      return null;
    }
    if (kind !== "exp_progress") return null;
    const readAt = this.#before ?? this.#exp?.readAt ?? time;
    this.#before = null;
    if (this.#exp) this.#exp.readAt = Math.max(this.#exp.readAt, time); // its state can come later
    if (data.amount === null || data.amount <= 0) return null;
    const unread = time - readAt;
    return unread <= APART ? atOnce(time, "EXP") : { at: time, from: unread <= REACH ? readAt : time, readAt, words: "EXP" };
  }

  see({ values: { exp, mp, hp } }: State): Sign | null {
    const isToBeTold = exp !== undefined && this.#exp !== null && exp.value !== this.#exp.value && exp.read_at - this.#exp.readAt > APART;
    if (isToBeTold) this.#before = this.#exp!.readAt;
    if (exp) this.#exp = { value: exp.value, readAt: exp.read_at };
    const fell: Sign[] = [];
    if (mp?.visible) {
      if (this.#mp !== null && mp.value < this.#mp) fell.push(atOnce(mp.read_at, "MP"));
      this.#mp = mp.value;
    }
    if (hp?.visible) {
      if (this.#hp !== null && hp.value < this.#hp) fell.push(atOnce(hp.read_at, "HP"));
      this.#hp = hp.value;
    }
    return isToBeTold ? null : fell[0] ?? null; // the event of that gain is the sign, since it alone tells of the time without a reading
  }
}
