// The part of a reported problem in which a player takes a picture of the game, sees what would be sent, and covers what is left of a name. No page shows it yet (report-picture.ts).
import { useEffect, useId, useRef, useState, type PointerEvent } from "react";
import { Alert } from "../Problem.tsx";
import { boxBetween, largestFrame, pixelsOf, SECONDS, type PictureState, type Point, type ReportPicture } from "./report-picture.ts";
import { A_PICTURE, ABOUT_DESCRIPTIONS, ADD_A_PICTURE, ADD_NOTHING, CANCEL, countdownWords, DRAW_A_FRAME, LEAVE_IT_OUT, NOTHING_KNOWN, PAGE_WIDE, REAL_SIZE, SHOW_MORE, TAKE_ANOTHER, TAKE_IT, TAKE_IT_IN, THIS_IS_SENT, UNDO, WRONG } from "./report-picture-words.ts";

type Taken = Extract<PictureState, { step: "taken" }>;

export function PicturePart({ picture, state }: { picture: ReportPicture; state: PictureState }) {
  const [open, setOpen] = useState(false), [seconds, setSeconds] = useState<number>(SECONDS.first), field = useId();
  const take = () => void picture.take(seconds);
  const leave = () => { picture.drop(); setOpen(false); };
  return (
    <section className="site-picture" aria-label={A_PICTURE}>
      {state.step === "counts" ? (
        <>
          <p className="lp-card-text" role="timer">{countdownWords(state.left)}</p>
          <button type="button" className="lp-button" onClick={() => picture.drop()}>{CANCEL}</button>
        </>
      ) : state.step === "taken" ? <Preview picture={picture} state={state} again={take} leave={leave} /> : !open ? (
        <button type="button" className="lp-button" onClick={() => setOpen(true)}>{ADD_A_PICTURE}</button>
      ) : (
        <>
          {state.wrong && <Alert text={WRONG[state.wrong]} />}
          <label htmlFor={field}>{TAKE_IT_IN}</label>
          <input id={field} className="lp-field" type="number" min={0} max={SECONDS.most} step={1} value={Number.isNaN(seconds) ? "" : seconds} onChange={({ target }) => setSeconds(target.valueAsNumber)} />
          <p className="lp-card-text">{ABOUT_DESCRIPTIONS}</p>
          <div className="site-buttons">
            <button type="button" className="lp-button" onClick={take}>{TAKE_IT}</button>
            <button type="button" className="lp-button" onClick={leave}>{LEAVE_IT_OUT}</button>
          </div>
        </>
      )}
    </section>
  );
}

function Preview({ picture, state, again, leave }: { picture: ReportPicture; state: Taken; again: () => void; leave: () => void }) {
  const { picture: { width, height, found }, covers, adds } = state;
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
      {!found && <Alert text={NOTHING_KNOWN} />}
      <p className="lp-card-text">{adds ? DRAW_A_FRAME : THIS_IS_SENT}</p>
      <div className="site-preview" tabIndex={0} role="region" aria-label={A_PICTURE}>
        <div className={real ? undefined : "site-page-wide"}>
          <canvas ref={canvas} width={width} height={height} onPointerDown={(event) => { event.currentTarget.setPointerCapture(event.pointerId); setDrawn({ from: at(event), to: at(event) }); }}
            onPointerMove={(event) => { const to = at(event); setDrawn((now) => now && { ...now, to }); }} onPointerCancel={() => setDrawn(null)}
            onPointerUp={(event) => { if (drawn) picture.draw(drawn.from, at(event)); setDrawn(null); }} />
          {box && (
            <svg viewBox={`0 0 ${width} ${height}`} aria-hidden="true"><rect className={adds ? "site-frame" : "site-cover"} x={share(box[0], width)} y={share(box[1], height)} width={share(box[2], width)} height={share(box[3], height)} /></svg>
          )}
        </div>
      </div>
      <div className="site-buttons">
        {adds ? found && <button type="button" className="lp-button" onClick={() => picture.add(false)}>{ADD_NOTHING}</button> : <button type="button" className="lp-button" onClick={() => picture.add(true)}>{SHOW_MORE}</button>}
        {covers.length > 0 && <button type="button" className="lp-button" onClick={() => picture.undo()}>{UNDO}</button>}
        <button type="button" className="lp-button" onClick={() => setReal(!real)}>{real ? PAGE_WIDE : REAL_SIZE}</button>
        <button type="button" className="lp-button" onClick={again}>{TAKE_ANOTHER}</button>
        <button type="button" className="lp-button" onClick={leave}>{LEAVE_IT_OUT}</button>
      </div>
    </>
  );
}
