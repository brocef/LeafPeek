// LeafPeek's reader for a web page. Built by `npm run build:reader`: never change it by hand.
// 36d68c00e25fe91d28076cd25301c1b673669001f56d88bf5eefa07fbb0855c9 web/library/src/reader/hold.ts
// 15c8cdc07b815adf1d33d99186a6225b8fe17ba50b792b1815ac04447e57788e web/library/src/reader/lines.ts
// d03a82ea3f5bf944819d7c83fad7c9b326ef7bb51e8f23f5c88f2badb6db4190 web/library/src/reader/pace.ts
// f45c7462f42ec1f78d671627bddaad5a1a2bd1dc6c5e268f7fcef13905fb78e9 web/library/src/reader/reading.ts
// 0db38853c7dd948a9ac5ec44b752bd11ba73b59401b737b7d9e5ef4f94f177cd web/library/src/reader/worker.ts
// 1e5bec9f259805a5f4c8f21d6b999f26521e61042055a425231ec6d01af5c088 web/library/src/share/newest.ts
// f497aa053050d0a8fbf0a47a251f01a41a43b39ae150c4f59950ec9fc5ef06de web/local-app/reader/worker.config.ts
// 147829f43cf6cf70b887128e0531d30a5c02fc34ace8ae3bc460683d6abb1f7c the rest of this file
// ../library/src/reader/hold.ts
/** How long a reader waits for the lock before it says that another one has it. A worker that was ended in the middle of an endless loop frees its lock only after 2 seconds. */
var PATIENCE = 5e3;
/** The name of the lock, and of the channel on which whoever has got it says so to the other tabs. */
var nameOf = (part) => `leafpeek:${part}`;
function browsersLocks() {
	const { locks } = navigator;
	if (!locks) throw new Error("This browser cannot keep two tabs apart: it has no Web Locks, or the page is not at https.");
	return locks;
}
var browsersChannel = (name) => new BroadcastChannel(name);
/** The lock, for the one that holds it. */
var Hold = class {
	part;
	elsewhere;
	locks;
	channel;
	release = null;
	/** `elsewhere` is called when another reader has the lock and does not let it go. This one stays in line for it. */
	constructor(part, elsewhere, locks = browsersLocks(), channel = browsersChannel) {
		this.part = part;
		this.elsewhere = elsewhere;
		this.locks = locks;
		this.channel = channel;
	}
	/** Settled as soon as it holds the lock, however long that takes. */
	take() {
		return new Promise((got, fail) => {
			let mine = false;
			const late = setTimeout(() => void heldElsewhere(this.part, this.locks).then((held) => {
				if (held && !mine) this.elsewhere();
			}, () => void 0), PATIENCE);
			this.locks.request(nameOf(this.part), () => {
				mine = true;
				clearTimeout(late);
				const channel = this.channel(nameOf(this.part));
				channel.postMessage("mine");
				channel.close();
				const until = new Promise((release) => this.release = release);
				got();
				return until;
			}).catch((error) => {
				clearTimeout(late);
				fail(error);
			});
		});
	}
	/** Lets the lock go. */
	free() {
		this.release?.();
		this.release = null;
	}
};
/** Whether a reader of this browser holds this part now, this page's own too. */
async function heldElsewhere(part, locks = browsersLocks()) {
	const { held = [] } = await locks.query();
	return held.some(({ name, mode }) => name === nameOf(part) && mode === "exclusive");
}
// ../library/src/reader/lines.ts
var HOWS = [
	"log",
	"warn",
	"error"
];
/** An error's stack begins with its message in Chrome and Edge, the browsers that can share a window. */
var written = (said) => said instanceof Error ? said.stack ?? String(said) : String(said);
/** Puts a function around each of the console's three, which calls the real one and then tells the page. */
function tellLines(to, tell) {
	for (const how of HOWS) {
		const real = to[how].bind(to);
		to[how] = (...said) => {
			real(...said);
			tell({
				type: "line",
				how,
				text: said.map(written).join(" ")
			});
		};
	}
}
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
var REST = .5;
var MINUTE$1 = 6e4;
/** The milliseconds from one picture to the next from which a computer is slow, when it stays so for a minute: fewer than 1.5 a second, and than 0.5. */
var FEWER = 1e3 / 1.5;
var TOO_SLOW = 2e3;
function median(list) {
	return list.length === 0 ? 0 : [...list].sort((a, b) => a - b)[Math.floor(list.length / 2)];
}
/** The pace of one share. */
var Pace = class {
	/** The most pictures a second that the player wants. It may change at any time and holds at once. */
	perSecond = 2;
	/** Told by the time for a new picture, not by counting them: a window that stands still gives few on every computer. */
	slow = null;
	last = -1e400;
	free = -1e400;
	recent = [];
	fewerSince = null;
	tooSlowSince = null;
	/** How long until the next picture is due; 0 when it is. */
	wait(now) {
		return Math.max(0, this.last + 1e3 / this.perSecond - now, this.free - now);
	}
	/** A picture is taken now. The next is counted from when this one was due, so that waiting for one to arrive slows nothing down in the mean;
	* from now, when this one is late by a whole turn. */
	take(now) {
		const turn = 1e3 / this.perSecond, due = this.last + turn;
		this.last = now - due < turn ? due : now;
	}
	/** Nothing else ran for a while, so the pictures of that time still wait in the stream, and the first to arrive is the oldest. For so long none is
	* due: they all arrive meanwhile, and the newest is left. */
	rest(milliseconds, now) {
		this.free = now + milliseconds;
	}
	/** A look took so long: at a new picture, or at the last one again, which is often quicker and says nothing of how slow the computer is. */
	took(milliseconds, now, again) {
		this.rest(REST * milliseconds, now);
		if (again) return;
		this.recent = [...this.recent, milliseconds].slice(-5);
		const possible = 1.5 * median(this.recent);
		this.fewerSince = possible > Math.max(FEWER, 1e3 / this.perSecond) ? this.fewerSince ?? now : null;
		this.tooSlowSince = possible > TOO_SLOW ? this.tooSlowSince ?? now : null;
		const long = (since) => since !== null && now - since >= MINUTE$1;
		this.slow = long(this.tooSlowSince) ? "too slow" : long(this.fewerSince) ? "fewer" : null;
	}
};
// ../library/src/reader/reading.ts
var QUIET = 1e3;
var LATE = 250;
var LOADED = 250;
var WINDOW = 1e4;
var MINUTE = 6e4;
var BROKEN = 5;
var words = (error) => String(error?.message ?? error).trim().split("\n").at(-1);
var Reading = class {
	tell;
	core = null;
	share = null;
	broken = 0;
	failed = false;
	hidden = false;
	begins = false;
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
		if (share) this.try(() => core.sharedFrom(share.browser));
		if (this.begins) this.begin();
		this.rest();
		if (share) {
			share.began = share.minute.since = performance.now();
			share.pace.rest(LOADED, share.began);
		}
		this.wake();
	}
	/** Reads a share until it ends. A page hands over one at a time. */
	follow(pictures, browser) {
		const now = performance.now();
		const newest = new NewestPicture(pictures, {
			arrived: () => this.wake(),
			ended: (error) => this.over(error)
		});
		this.share = {
			newest,
			browser,
			pace: new Pace(),
			began: now,
			taken: [],
			width: 0,
			height: 0,
			problem: null,
			caught: false,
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
			let reason;
			try {
				reason = this.core.send(message);
			} catch (error) {
				this.tell({
					type: "answer",
					ask,
					reason: words(error)
				});
				throw error;
			}
			this.tell({
				type: "answer",
				ask,
				reason
			});
			if (reason === null) this.pass(this.core.handle());
		});
	}
	/** Lets the plugins of a reader that checks start: now, or as soon as Python is there. */
	begin() {
		if (this.failed) return;
		if (!this.core) {
			this.begins = true;
			return;
		}
		this.try(() => this.pass(this.core.begin()));
		this.share?.pace.rest(LOADED, performance.now());
		this.sleep(QUIET);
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
		console.error("LeafPeek's reader has failed.", error);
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
			this.pass(step);
			share.problem = step.error ?? step.refused ?? (share.caught ? null : share.problem);
			share.caught = step.error !== null;
			this.broken = 0;
		} catch (error) {
			share.problem = words(error);
			console.error(error);
			if (this.isBroken(error)) return;
		} finally {
			picture?.close();
		}
		const now = performance.now(), took = now - began;
		share.pace.took(took, now, picture === null);
		this.tell({
			type: "look",
			width: share.width,
			height: share.height,
			took,
			perSecond: this.rate(share, now),
			again: picture === null,
			slow: share.pace.slow,
			problem: share.problem
		});
		this.line(share, began, took, now);
		this.sleep(Math.max(QUIET, share.pace.wait(now) + LATE));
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
			console.error(error);
			this.isBroken(error);
		}
	}
	isBroken(error) {
		this.broken += 1;
		if (this.broken >= BROKEN) this.fail(error);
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
tellLines(console, tell);
/** Settled when no other reader of this browser has the part, and none can get it while this worker lives. */
async function hold(part) {
	await new Hold(part, () => tell({
		type: "keeping",
		state: "elsewhere"
	})).take();
	tell({
		type: "keeping",
		state: "on"
	});
}
/** Nothing is loaded before the part is held, which takes no time when it is free. Else two tabs that share at once would load the same files at once, and the browser can break off one of
* two downloads of a large file (net::ERR_CACHE_WRITE_FAILURE, where the file is too large for its cache), also that of the reader that has the part. */
async function load(checking, keep) {
	if (keep !== void 0) await hold(keep);
	return coreOf(await loadPython(), checking);
}
/** Pyodide's `loadPyodide`, but that it fails when the WebAssembly cannot be loaded. Pyodide itself only writes that into the console, and is then never settled. */
function start(loadPyodide, how) {
	const { instantiateStreaming } = WebAssembly;
	return new Promise((got, fail) => {
		const watched = (...given) => {
			const made = instantiateStreaming(...given);
			made.catch(fail);
			return made;
		};
		Object.assign(WebAssembly, { instantiateStreaming: watched });
		loadPyodide(how).then(got, fail);
	}).finally(() => Object.assign(WebAssembly, { instantiateStreaming }));
}
async function loadPython() {
	const here = new URL(".", location.href).href;
	loading("python");
	const { loadPyodide } = await import(
		/* @vite-ignore */
		`${here}pyodide.mjs`
);
	const python = await start(loadPyodide, {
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
	return python;
}
function coreOf(python, checking) {
	const make = python.runPython("from leafpeek.host.in_browser import BrowserReader; lambda say, checking: BrowserReader('/leafpeek-data', say, checking)");
	const read = python.runPython("lambda reader, pixels, width, height: reader.picture(pixels.to_bytes(), width, height)");
	const reader = make((how, line) => console[how](line), checking);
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
		handle: () => steps(reader.handle()),
		shareOver() {
			reader.share_over();
			pen = null;
			canvas = new OffscreenCanvas(1, 1);
		},
		begin: () => steps(reader.begin()),
		send: (message) => JSON.parse(reader.send(JSON.stringify(message)))
	};
}
page.onmessage = ({ data }) => {
	if (data.type === "load") load(data.checking, data.keep).then((core) => reading.start(core)).catch((error) => reading.fail(error));
	else if (data.type === "share") reading.follow(data.pictures, data.browser);
	else if (data.type === "begin") reading.begin();
	else if (data.type === "send") reading.send(data.ask, data.message);
	else reading.setHidden(data.hidden);
};
