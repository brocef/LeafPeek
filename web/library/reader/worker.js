// LeafPeek's reader for a web page. Built by `npm run build:reader`: never change it by hand.
// 416e5ebdac48f380c375b6df4dcb88076098a0cd02b6b56be5734e5457e42d22 web/library/src/reader/pace.ts
// ed379bd47a958762ccb01c0e503549b68d79dd2d9c73b483820ca4299adf6961 web/library/src/reader/reading.ts
// dff75e68096417a491a98b5283e596e243bd4d1857fd418b55692c42d6104173 web/library/src/reader/worker.ts
// 1e5bec9f259805a5f4c8f21d6b999f26521e61042055a425231ec6d01af5c088 web/library/src/share/newest.ts
// 22aa27d123983891684c61454adfff7aae143c85d22657452989d410a7e0edaa the rest of this file
// ../library/src/share/newest.ts
/** Reads every picture of a share as it comes, keeps the newest and closes the others: pictures left open would make the browser stop giving new ones.
* When to take one is the reader's affair, so its pace can change during a share. */
var NewestPicture = class {
	reader;
	newest = null;
	over = false;
	/** `arrived` is called after each new picture. `ended` is called once, whatever the end: the share's, `stop()`'s, or an error, which it is given (else null).
	* Neither the page nor the browser learns of an error here: the page then has to stop the share.
	*
	* `ended` can come while a picture that was taken is still being read. So what must not change during the reading waits for three things together: `share.ended` on
	* the page, `ended` here, and the end of the reading under way. A worker that has died tells nothing: the page then ends it itself (`terminate()`), and that stands for the last two. */
	constructor(pictures, on) {
		this.reader = pictures.getReader();
		this.follow(on).then(() => null, (error) => error).then((error) => {
			this.stop();
			on.ended(error);
		});
	}
	/** The newest picture that was not taken yet, or null. Its size is `displayWidth` x `displayHeight`, and can differ from the last one's.
	* Whoever takes it closes it. After the end there is none. */
	take() {
		const picture = this.newest;
		this.newest = null;
		return picture;
	}
	/** Reads no more. The share itself goes on until the page stops it. */
	stop() {
		this.over = true;
		this.take()?.close();
		this.reader.cancel().catch(() => void 0);
	}
	async follow(on) {
		for (;;) {
			const { value: picture, done } = await this.reader.read();
			if (done) return;
			if (this.over) picture.close();
			else {
				this.newest?.close();
				this.newest = picture;
				on.arrived();
			}
		}
	}
};
// ../library/src/reader/pace.ts
var REST = 1.5;
var MINUTE$1 = 6e4;
/** The milliseconds between two pictures from which a computer is slow, when it stays so for a minute: fewer than 1.5 a second, and than 0.5. */
var FEWER = 1e3 / 1.5;
var TOO_SLOW = 2e3;
function median(list) {
	return list.length === 0 ? 0 : [...list].sort((a, b) => a - b)[Math.floor(list.length / 2)];
}
/** The pace of one share. */
var Pace = class {
	/** The most pictures a second that the player wants. It may change at any time and holds at once. */
	perSecond = 2;
	last = -1e400;
	recent = [];
	fewerSince = null;
	tooSlowSince = null;
	/** From one picture to the next. */
	interval() {
		return Math.max(1e3 / this.perSecond, this.possible());
	}
	/** How long until the next picture is due; 0 when it is. */
	wait(now) {
		return Math.max(0, this.last + this.interval() - now);
	}
	/** A picture is taken now. The next is counted from when this one was due, so that waiting for one to arrive slows nothing down in the mean;
	* from now, when this one is late by a whole turn. */
	take(now) {
		const due = this.last + this.interval();
		this.last = now - due < this.interval() ? due : now;
	}
	/** A look took so long. */
	took(milliseconds, now) {
		this.recent = [...this.recent, milliseconds].slice(-5);
		const possible = this.possible();
		this.fewerSince = possible > Math.max(FEWER, 1e3 / this.perSecond) ? this.fewerSince ?? now : null;
		this.tooSlowSince = possible > TOO_SLOW ? this.tooSlowSince ?? now : null;
	}
	/** Told by the time for a look, not by counting them: a window that stands still gives few pictures on every computer. */
	slow(now) {
		const long = (since) => since !== null && now - since >= MINUTE$1;
		return long(this.tooSlowSince) ? "too slow" : long(this.fewerSince) ? "fewer" : null;
	}
	possible() {
		return REST * median(this.recent);
	}
};
// ../library/src/reader/reading.ts
var QUIET = 1e3;
var LATE = 250;
var WINDOW = 1e4;
var MINUTE = 6e4;
var BROKEN = 5;
var words = (error) => String(error?.message ?? error).trim().split("\n").at(-1);
var Reading = class {
	tell;
	core = null;
	share = null;
	perSecond = 2;
	broken = 0;
	failed = false;
	hidden = false;
	turn;
	quiet;
	constructor(tell) {
		this.tell = tell;
	}
	/** Python is there. A share may have begun before: its older pictures were thrown away meanwhile. */
	start(core) {
		this.core = core;
		this.tell({ type: "ready" });
		const share = this.share;
		if (share) {
			share.began = share.minute.since = performance.now();
			this.try(() => core.sharedFrom(share.browser));
		}
		this.rest();
		this.wake();
	}
	/** Reads a share until it ends. A page hands over one at a time. */
	follow(pictures, browser) {
		const now = performance.now();
		const pace = new Pace();
		pace.perSecond = this.perSecond;
		const newest = new NewestPicture(pictures, {
			arrived: () => this.wake(),
			ended: (error) => this.over(error)
		});
		this.share = {
			newest,
			browser,
			pace,
			began: now,
			taken: [],
			width: 0,
			height: 0,
			problem: null,
			minute: {
				since: now,
				count: 0,
				looked: null,
				gap: 0,
				took: [],
				hidden: this.hidden
			}
		};
		if (this.core) this.try(() => this.core.sharedFrom(browser));
	}
	send(ask, message) {
		if (!this.core || this.failed) return;
		this.try(() => {
			const reason = this.core.send(message);
			this.tell({
				type: "answer",
				ask,
				reason
			});
			if (reason === null) this.pass(this.core.step());
		});
	}
	setHidden(hidden) {
		this.hidden = hidden;
		if (hidden && this.share) this.share.minute.hidden = true;
	}
	/** Ends everything that goes on here. The page is told why. */
	fail(error) {
		if (this.failed) return;
		this.failed = true;
		clearTimeout(this.turn);
		clearTimeout(this.quiet);
		this.share?.newest.stop();
		this.share = null;
		console.error(error);
		this.tell({
			type: "failed",
			why: words(error)
		});
	}
	/** Called by each arriving picture, and by a timer for one that came too early. If the browser holds the timer back, the next picture is there first. */
	wake() {
		clearTimeout(this.turn);
		const share = this.share;
		if (!share || !this.core || this.failed) return;
		const wait = share.pace.wait(performance.now());
		if (wait > 0) {
			this.turn = setTimeout(() => this.wake(), Math.ceil(wait));
			return;
		}
		const picture = share.newest.take();
		if (picture) this.look(share, picture);
	}
	/** One look at the shared window: at a new picture, or at the last one again. */
	look(share, picture) {
		const began = performance.now();
		if (picture) {
			share.pace.take(began);
			share.taken = [...share.taken.filter((at) => at > began - WINDOW), began];
			[share.width, share.height, share.problem] = [
				picture.displayWidth,
				picture.displayHeight,
				null
			];
		}
		try {
			const step = picture ? this.core.picture(picture) : this.core.again();
			share.problem = step.refused ?? share.problem;
			this.broken = 0;
			this.pass(step);
		} catch (error) {
			share.problem = words(error);
			if (this.isBroken(error)) return;
		} finally {
			picture?.close();
		}
		const now = performance.now(), took = now - began;
		share.pace.took(took, now);
		share.pace.perSecond = this.perSecond;
		this.tell({
			type: "look",
			width: share.width,
			height: share.height,
			took,
			perSecond: this.rate(share, now),
			again: picture === null,
			slow: share.pace.slow(now),
			problem: share.problem
		});
		this.line(share, began, took, now);
		this.sleep(Math.max(QUIET, share.pace.interval() + LATE));
	}
	/** Nothing new came: ages, notices and what was sent go on all the same. */
	rest() {
		if (!this.core || this.failed) return;
		if (this.share && this.share.taken.length > 0) {
			this.look(this.share, null);
			return;
		}
		this.try(() => this.pass(this.core.step()));
		this.sleep(QUIET);
	}
	sleep(milliseconds) {
		clearTimeout(this.quiet);
		if (!this.failed) this.quiet = setTimeout(() => this.rest(), milliseconds);
	}
	/** The share has ended. No reading is under way: each is finished before anything else here runs. */
	over(error) {
		clearTimeout(this.turn);
		if (this.failed) return;
		this.share = null;
		if (this.core) this.try(() => this.core.shareOver());
		this.tell({
			type: "ended",
			error: error === null ? null : words(error)
		});
	}
	pass(step) {
		this.perSecond = step.per_second;
		if (this.share) this.share.pace.perSecond = step.per_second;
		if (step.view !== null) this.tell({
			type: "view",
			view: step.view
		});
	}
	try(work) {
		try {
			work();
			this.broken = 0;
		} catch (error) {
			this.isBroken(error);
		}
	}
	isBroken(error) {
		this.broken += 1;
		if (this.broken >= BROKEN) this.fail(error);
		else console.error(error);
		return this.failed;
	}
	rate(share, now) {
		const since = Math.max(share.began, now - WINDOW);
		return share.taken.filter((at) => at >= since).length / (Math.max(1e3, now - since) / 1e3);
	}
	/** One line a minute in the browser's console. */
	line(share, began, took, now) {
		const minute = share.minute;
		minute.gap = Math.max(minute.gap, began - (minute.looked ?? began));
		minute.looked = began;
		minute.count += 1;
		minute.took.push(took);
		if (now - minute.since < MINUTE) return;
		const seconds = (now - minute.since) / 1e3;
		console.log(`LeafPeek looked ${minute.count} times in ${Math.round(seconds)} seconds, ${(minute.count / seconds).toFixed(2)} a second. The longest gap was ${Math.round(minute.gap)} ms, a look usually took ${Math.round(median(minute.took))} ms, and the page was ${minute.hidden ? "hidden, at least for a while" : "in front"}.`);
		share.minute = {
			since: now,
			count: 0,
			looked: began,
			gap: 0,
			took: [],
			hidden: this.hidden
		};
	}
};
// ../library/src/reader/worker.ts
var page = globalThis;
var tell = (message) => page.postMessage(message);
var loading = (part) => tell({
	type: "loading",
	part
});
var reading = new Reading(tell);
async function load() {
	const here = new URL(".", location.href).href;
	loading("python");
	const { loadPyodide } = await import(
		/* @vite-ignore */
		`${here}pyodide.mjs`
);
	const python = await loadPyodide({
		indexURL: here,
		packageBaseUrl: here,
		stdout: (line) => console.log(line),
		stderr: (line) => console.warn(line)
	});
	loading("packages");
	await python.loadPackage([
		"numpy",
		"opencv-python",
		"pyyaml"
	], {
		messageCallback() {},
		errorCallback(text) {
			throw new Error(text);
		}
	});
	loading("leafpeek");
	const answer = await fetch(`${here}leafpeek.zip`);
	if (!answer.ok) throw new Error(`leafpeek.zip could not be loaded (${answer.status}).`);
	python.unpackArchive(await answer.arrayBuffer(), "zip", { extractDir: "/leafpeek" });
	python.runPython("import sys; sys.path.insert(0, '/leafpeek')");
	return coreOf(python);
}
function coreOf(python) {
	const make = python.runPython("from leafpeek.host.in_browser import BrowserReader; lambda say: BrowserReader('/leafpeek-data', say)");
	const read = python.runPython("lambda reader, pixels, width, height: reader.picture(pixels.to_bytes(), width, height)");
	const reader = make((how, line) => console[how](line));
	const steps = (text) => JSON.parse(text);
	let canvas = new OffscreenCanvas(1, 1), pen = null;
	/** The picture's pixels, whole, with the window's title bar: the browser does not say how high that is, and the readers do not mind it. */
	function pixelsOf(picture) {
		const { displayWidth: width, displayHeight: height } = picture;
		if (!pen || canvas.width !== width || canvas.height !== height) {
			canvas = new OffscreenCanvas(width, height);
			pen = canvas.getContext("2d", {
				willReadFrequently: true,
				colorSpace: "srgb"
			});
		}
		pen.drawImage(picture, 0, 0);
		return pen.getImageData(0, 0, width, height);
	}
	return {
		sharedFrom: (browser) => reader.shared_from(browser),
		picture(picture) {
			const { data, width, height } = pixelsOf(picture);
			return steps(read(reader, data, width, height));
		},
		again: () => steps(reader.again()),
		step: () => steps(reader.step()),
		shareOver() {
			reader.share_over();
			pen = null;
			canvas = new OffscreenCanvas(1, 1);
		},
		send: (message) => JSON.parse(reader.send(JSON.stringify(message)))
	};
}
page.onmessage = ({ data }) => {
	if (data.type === "load") load().then((core) => reading.start(core)).catch((error) => reading.fail(error));
	else if (data.type === "share") reading.follow(data.pictures, data.browser);
	else if (data.type === "send") reading.send(data.ask, data.message);
	else reading.setHidden(data.hidden);
};
