// What a player writes to whoever runs the site, with the picture that they may add to a problem, and what they sent before: the requests, as a state without React.
// It lives as long as the page, so the words stay when the player looks at another part of it. The picture does not.
import { detailsOf, LIMITS, PICTURES, readDetails, readWords, type Details, type Kind, type Source, type State } from "../../shared/feedback.ts";
import { hasSomething, ReportPicture, type PictureState } from "./report-picture.ts";

/** What the player sees of what they sent, as `/feedback/mine` answers. */
export type Sent = { id: string; day: string; kind: Kind; words: string; state: State; picture: boolean };

/** What became of the picture once its report was saved. `failed`: nobody knows, and the player can send it again or leave it out. `not taken`: the site refused it. `unknown`: as `failed`, but it is forgotten here. */
export type AfterReport = "sends" | "failed" | "no room" | "not taken" | "left out" | "unknown";

export type FeedbackState = {
  kind: Kind;
  words: string;
  /** What goes along with a problem, as it stands on the page: of the moment in which the page was opened or the picture was taken. An idea takes the site's version alone. */
  details: Details;
  /** `account` and `site`: over the limit of a day. `failed`: nobody knows whether it was saved. */
  step: "writes" | "sends" | "sent" | "account" | "site" | "failed";
  /** Why the words cannot be sent as they stand. */
  wrong: "empty" | "too long" | "odd" | null;
  picture: PictureState;
  /** Whether the picture is larger than may be sent. */
  tooLarge: boolean;
  /** Whether the player has left a picture out whose details still stand on the page. */
  leftOut: boolean;
  /** Of the picture of the report that was sent last; null when it had none or all went well. */
  after: AfterReport | null;
};

const LIMIT = 30_000; // milliseconds for an answer
const LIMIT_OF_A_PICTURE = 60_000;

function whatIsWrong(words: string): FeedbackState["wrong"] {
  if (readWords(words) !== undefined) return null;
  if (words.trim() === "") return "empty";
  return [...words.trim()].length > LIMITS.words ? "too long" : "odd";
}

/** Whether the player has to say first what the picture is to be: it is not taken yet, or they are choosing a part of it, and what they look at is not what would be sent. */
export const choosesPart = ({ picture }: FeedbackState): boolean => picture.step === "taken" && picture.adds && hasSomething(picture);
const isBusy = ({ step, after }: FeedbackState) => step === "sends" || after === "sends" || after === "failed";
export const maySend = (state: FeedbackState): boolean => state.wrong === null && !isBusy(state) && state.picture.step !== "counts" && !choosesPart(state);

const post = (path: string, form: Record<string, string>) => fetch(path, { method: "POST", body: new URLSearchParams(form), signal: AbortSignal.timeout(LIMIT) });

const NO_PICTURES = { sharing: () => false, takePicture: async () => ({ taken: false, why: "not running" }) as const };

export class Feedback {
  /** The picture that the next problem takes along. */
  readonly picture: ReportPicture;
  readonly #account: string;
  readonly #listeners = new Set<() => void>();
  #state: FeedbackState;
  #source: (() => Source) | null = null;
  /** The last try that was not confirmed: its id, kind and words. The same words again are the same report, and have the same id, so that it is saved once; whatever the details are by then. */
  #tried: { id: string; said: string } | null = null;
  /** The picture of a saved report, until it is known to be saved too. */
  #pending: { id: string; file: Blob } | null = null;
  /** Whether the player has left the page: a picture that is being sent then is not kept for another try. */
  #left = false;

  constructor(account: string, picture = new ReportPicture(NO_PICTURES)) {
    this.#account = account;
    this.picture = picture;
    this.#state = { kind: "problem", words: "", details: readDetails({}), step: "writes", wrong: "empty", picture: picture.current(), tooLarge: false, leftOut: false, after: null };
    picture.subscribe(() => this.#pictureIs(picture.current()));
  }

  readonly current = (): FeedbackState => this.#state;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => void this.#listeners.delete(listener);
  };

  /** The player opens the page: the details are taken now, and not again while they write, but for those of a picture.
   * @param later the same of a later moment */
  open(source: Source, later: () => Source = () => source): void {
    this.#source = later;
    this.#left = false;
    // Those of a picture stay as they are: a new version of the site can open the page anew under it.
    if (this.#state.step === "sends" || this.#state.picture.step === "taken") return;
    this.#set({ details: detailsOf(source), leftOut: false, ...(this.#state.step === "sent" && this.#state.after === null && { step: "writes" }) });
  }

  choose(kind: Kind): void {
    if (isBusy(this.#state)) return;
    if (kind === "idea") this.picture.drop();
    this.#set({ kind, step: "writes", after: null, leftOut: false });
  }

  write(words: string): void {
    if (!isBusy(this.#state)) this.#set({ words, step: "writes", wrong: whatIsWrong(words), after: null });
  }

  /** The player leaves the page in any way, or another account can be signed in by now. The words stay, and no picture. */
  drop(): void {
    this.#left = true;
    this.picture.drop();
    const { after } = this.#state;
    if (after === "failed") {
      this.#pending = null;
      this.#set({ after: "unknown" });
    } else if (after !== null && after !== "sends") this.#set({ step: "writes", after: null });
    if (this.#state.tooLarge || this.#state.leftOut) this.#set({ tooLarge: false, leftOut: false });
  }

  async send(): Promise<void> {
    const state = this.#state, { kind, words } = state;
    if (!maySend(state)) return;
    this.#set({ step: "sends", tooLarge: false, after: null });
    // Before the report, so that it is the picture that the player sees at the press.
    const file = kind === "problem" ? await this.picture.file().catch(() => undefined) : null;
    if (file === undefined || (file && file.size > PICTURES.bytes)) return this.#set({ step: "writes", tooLarge: true });
    const details = JSON.stringify(kind === "problem" ? state.details : readDetails({ site: state.details.site }));
    const said = JSON.stringify([kind, words]);
    if (this.#tried?.said !== said) this.#tried = { id: crypto.randomUUID(), said };
    const { id } = this.#tried;
    const outcome = await this.#answer({ account: this.#account, id, kind, words, details });
    if (outcome !== "sent") return this.#set({ step: outcome });
    this.#tried = null;
    this.#pending = file && { id, file };
    this.picture.drop();
    this.#set({ words: "", wrong: "empty", step: outcome, leftOut: false });
    await this.sendPicture();
  }

  /** Sends the picture of the report that was just saved; once more, when nobody knows whether it was. */
  async sendPicture(): Promise<void> {
    if (!this.#pending) return;
    const { id, file } = this.#pending;
    this.#set({ after: "sends" });
    const outcome = await this.#answerToPicture(id, file);
    if (outcome !== "failed" || this.#left) this.#pending = null;
    this.#set({ after: outcome === "sent" ? null : outcome === "failed" && this.#left ? "unknown" : outcome });
  }

  /** Forgets it. The site is asked to delete it too, since it can have been saved. */
  async leavePictureOut(): Promise<void> {
    if (!this.#pending || this.#state.after !== "failed") return;
    const { id } = this.#pending;
    this.#pending = null;
    this.#set({ after: "sends" });
    this.#set({ after: await deletePicture(this.#account, id) ? "left out" : "unknown" });
  }

  #pictureIs(picture: PictureState): void {
    const before = this.#state.picture;
    const wasThere = before.step === "taken", isNew = picture.step === "taken" && (!wasThere || before.picture !== picture.picture);
    this.#set({
      picture, tooLarge: false, leftOut: picture.step === "closed" ? wasThere : false,
      // The words and the numbers of a report are of the moment of its picture.
      ...(isNew && this.#source && { details: detailsOf({ ...this.#source(), view: picture.picture.view, look: picture.picture.look }) }),
    });
  }

  async #answer(form: Record<string, string>): Promise<"sent" | "account" | "site" | "failed"> {
    try {
      const answer = await post("/feedback", form);
      if (answer.status === 204) return "sent";
      if (answer.status !== 429) return "failed";
      const { limit } = await answer.json() as { limit?: unknown };
      return limit === "account" || limit === "site" ? limit : "failed";
    } catch {
      return "failed";
    }
  }

  async #answerToPicture(id: string, file: Blob): Promise<"sent" | "no room" | "not taken" | "failed"> {
    try {
      const { status } = await fetch("/feedback/picture", { method: "POST", headers: { "content-type": "image/png", "leafpeek-account": this.#account, "leafpeek-report": id }, body: file, signal: AbortSignal.timeout(LIMIT_OF_A_PICTURE) });
      return status === 204 ? "sent" : status === 429 ? "no room" : [409, 413, 415, 422].includes(status) ? "not taken" : "failed";
    } catch {
      return "failed";
    }
  }

  #set(change: Partial<FeedbackState>): void {
    this.#state = { ...this.#state, ...change };
    for (const listener of [...this.#listeners]) listener();
  }
}

/** Has the site delete the picture of a report. @returns whether it is gone for sure */
export const deletePicture = (account: string, id: string): Promise<boolean> => post("/feedback/picture/delete", { account, id }).then(({ status }) => status === 204, () => false);

/** What this player sent, newest first; null when it could not be loaded. */
export async function whatWasSent(account: string): Promise<Sent[] | null> {
  try {
    const answer = await post("/feedback/mine", { account });
    return answer.ok ? await answer.json() as Sent[] : null;
  } catch {
    return null;
  }
}
