// The part of a reported problem in which a player takes a picture of the game, sees what would be sent, and covers what is left of a name (report-picture.ts).
import { useEffect, useId, useRef, useState, type PointerEvent } from "react";
import { Alert } from "../Problem.tsx";
import { prepareSound } from "./picture-sound.ts";
import { keepWishes, SECONDS, wishesOf } from "./picture-wishes.ts";
import { boxBetween, hasSomething, largestFrame, pixelsOf, type PictureState, type Point, type ReportPicture, type Shown } from "./report-picture.ts";
import { A_PICTURE, ABOUT_DESCRIPTIONS, ADD_A_PICTURE, ADD_NOTHING, CANCEL, CHOOSE_FIRST, countdownWords, DRAW_A_FRAME, KEEP_OR_DRAW, KEEP_THE_PART, LEAVE_IT_OUT, LOOK_CLOSELY, MAY_TAKE_LONGER, NOTHING_KNOWN, NOTHING_SHOWN, PAGE_WIDE, REAL_SIZE, SHOW_MORE, STILL_GOES, TAKE_ANOTHER, TAKE_IT,
  TAKE_IT_IN, THIS_IS_SENT, TOO_LARGE, UNDO, WHO_SEES_IT, WITH_A_SOUND, WRONG } from "./report-picture-words.ts";

/** @param part the player's part of the browser's storage, where delay and sound are remembered
 * @param closed whether a report is being sent, so that nothing can be changed */
export function PicturePart({ picture, state, part, closed, leftOut, tooLarge }: { picture: ReportPicture; state: PictureState; part: string; closed: boolean; leftOut: boolean; tooLarge: boolean }) {
  const [wishes, setWishes] = useState(() => wishesOf(part)), field = useId();
  const wish = (change: Partial<typeof wishes>) => { setWishes({ ...wishes, ...change }); keepWishes(part, { ...wishes, ...change }); };
  const take = () => {
    if (wishes.sound) prepareSound();
    void picture.take(wishes);
  };
  return (
    <fieldset className="site-picture" aria-label={A_PICTURE} disabled={closed}
      onKeyDown={(event) => { if (event.key === "Enter" && event.target instanceof HTMLInputElement) event.preventDefault(); /* else it would send the report */ }}>
      {tooLarge && <Alert text={TOO_LARGE} />}
      {state.step === "closed" ? (
        <>
          {leftOut && <p className="lp-card-text" role="status">{STILL_GOES}</p>}
          <button type="button" className="lp-button" onClick={() => picture.open()}>{ADD_A_PICTURE}</button>
        </>
      ) : state.step === "counts" ? (
        <>
          <p className="lp-card-text" role="timer">{countdownWords(state.left)}</p>
          <button type="button" className="lp-button" onClick={() => picture.cancel()}>{CANCEL}</button>
        </>
      ) : state.step === "taken" ? <Preview picture={picture} state={state} again={take} closed={closed} /> : (
        <>
          {state.wrong && <Alert text={WRONG[state.wrong]} />}
          <label htmlFor={field}>{TAKE_IT_IN}</label>
          <input id={field} className="lp-field" type="number" min={0} max={SECONDS.most} step={1} value={Number.isNaN(wishes.seconds) ? "" : wishes.seconds} onChange={({ target }) => wish({ seconds: target.valueAsNumber })} />
          <label><input type="checkbox" checked={wishes.sound} onChange={({ target }) => wish({ sound: target.checked })} /> {WITH_A_SOUND}</label>
          <p className="lp-card-text">{ABOUT_DESCRIPTIONS}</p>
          <div className="site-buttons">
            <button type="button" className="lp-button" onClick={take}>{TAKE_IT}</button>
            <button type="button" className="lp-button" onClick={() => picture.drop()}>{LEAVE_IT_OUT}</button>
          </div>
        </>
      )}
      {state.step !== "closed" && <p className="lp-card-text">{WHO_SEES_IT} <a href="/privacy" target="_blank" rel="noopener">{MAY_TAKE_LONGER}</a></p>}
    </fieldset>
  );
}

function Preview({ picture, state, again, closed }: { picture: ReportPicture; state: Shown; again: () => void; closed: boolean }) {
  const { picture: { width, height, found }, frame, covers, adds } = state;
  const canvas = useRef<HTMLCanvasElement>(null), [real, setReal] = useState(false), [drawn, setDrawn] = useState<{ from: Point; to: Point } | null>(null);
  // Without transparency, so that the file made of this very canvas has red, green and blue alone.
  const pen = () => canvas.current!.getContext("2d", { alpha: false, colorSpace: "srgb" })!;
  useEffect(() => pen().putImageData(new ImageData(pixelsOf(state), width, height), 0, 0), [state, width, height]);

  /** The place in the picture, also when the page shows it smaller than it is. */
  const at = ({ clientX, clientY }: PointerEvent): Point => {
    const { left, top, width: across, height: down } = canvas.current!.getBoundingClientRect();
    return [((clientX - left) * width) / across, ((clientY - top) * height) / down];
  };
  const box = drawn && boxBetween(drawn.from, drawn.to, state.picture, adds ? largestFrame(height) : undefined);
  const share = (part: number, whole: number) => `${(100 * part) / whole}%`;
  return (
    <>
      {!found && <Alert text={frame ? NOTHING_KNOWN : `${NOTHING_SHOWN} ${NOTHING_KNOWN}`} />}
      <p className="lp-card-text">{adds ? [DRAW_A_FRAME, frame ? KEEP_OR_DRAW : found && CHOOSE_FIRST].filter(Boolean).join(" ") : THIS_IS_SENT}</p>
      <div className="site-preview" tabIndex={0} role="region" aria-label={A_PICTURE}>
        <div className={real ? undefined : "site-page-wide"}>
          <canvas ref={canvas} width={width} height={height} onPointerDown={(event) => { if (closed) return; event.currentTarget.setPointerCapture(event.pointerId); setDrawn({ from: at(event), to: at(event) }); }}
            onPointerMove={(event) => { const to = at(event); setDrawn((now) => now && { ...now, to }); }} onPointerCancel={() => setDrawn(null)}
            onPointerUp={(event) => { if (drawn) picture.draw(drawn.from, at(event)); setDrawn(null); }} />
          {box && (
            <svg viewBox={`0 0 ${width} ${height}`} aria-hidden="true"><rect className={adds ? "site-frame" : "site-cover"} x={share(box[0], width)} y={share(box[1], height)} width={share(box[2], width)} height={share(box[3], height)} /></svg>
          )}
        </div>
      </div>
      <p className="lp-card-text">{LOOK_CLOSELY}</p>
      <div className="site-buttons">
        {adds ? hasSomething(state) && <button type="button" className="lp-button" onClick={() => picture.add(false)}>{frame ? KEEP_THE_PART : ADD_NOTHING}</button> : <button type="button" className="lp-button" onClick={() => picture.add(true)}>{SHOW_MORE}</button>}
        {covers.length > 0 && <button type="button" className="lp-button" onClick={() => picture.undo()}>{UNDO}</button>}
        <button type="button" className="lp-button" onClick={() => setReal(!real)}>{real ? PAGE_WIDE : REAL_SIZE}</button>
        <button type="button" className="lp-button" onClick={again}>{TAKE_ANOTHER}</button>
        <button type="button" className="lp-button" onClick={() => picture.drop()}>{LEAVE_IT_OUT}</button>
      </div>
    </>
  );
}
