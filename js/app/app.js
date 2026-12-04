// The app: one machine, shown on the stage and operated from the machine strip or by clicking
// its parts; free play by default, and the tutorial or a lesson as a mode over it
// (docs/ui-design.md, U2). This module holds the state and keeps the page in step with it.

import { Machine } from "../sim/machine.js";
import { applyIcons, applyL10n, icon, setTip, showMenu } from "../ui/components.js";
import { load, locale, LOCALE_NAMES, LOCALE_SHORT, LOCALES, setLocale, t, tn } from "../l10n/l10n.js";
/** @import { Locale } from "../l10n/l10n.js" */
import { applyIntentNow, controlOf, possible, shiftDir } from "../teach/partActions.js";
/** @import { Control, Intent } from "../teach/partActions.js" */
import { APART_VIEW, INSIDE_VIEWS, presentation, replayTo, VIEWS } from "../teach/player.js";
/** @import { Lesson, ViewName } from "../teach/player.js" */
import { placeWord } from "../teach/partInfo.js";
import { Animator, SLOW_SPEED } from "./animator.js";
import { Stage } from "./stage.js";
import { CourseUI } from "./course.js";
import { showAbout } from "./about.js";
import { confirmAction } from "./confirm.js";
import { wireDockHandle } from "./dockHandle.js";
import { Sound } from "./sound.js";
import { LESSONS } from "../teach/lessons.js";
import { TUTORIAL } from "../teach/tutorial.js";
/** @import { CarryMode } from "../sim/kinematicsM1.js" */

/**
 * @template {HTMLElement} [T=HTMLElement]
 * @param {string} id
 */
const $ = (id) => /** @type {T} */ (document.getElementById(id));

/** One zoom step (U24): the camera's distance grows or shrinks by this factor. */
const ZOOM_STEP = 1.25;
/** One arrow key turns the 3D view this far (degrees). */
const TURN_STEP_DEG = 8;
/** One Shift + arrow moves the 3D view this far (a share of the camera's distance). */
const PAN_STEP = 0.06;

/** Remembered in the browser (the page works without storage). */
export const store = {
  /** @param {string} k */
  get: (k) => {
    try {
      return localStorage.getItem(k);
    } catch {
      return null;
    }
  },
  /**
   * @param {string} k
   * @param {string} v
   */
  set: (k, v) => {
    try {
      localStorage.setItem(k, v);
    } catch {
      /* private mode: not remembered */
    }
  },
};

/** @param {number | string} n a number, or its digits */
export const group3 = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, " ");

/**
 * The course being taken: the tutorial or a lesson.
 * @typedef {object} Course
 * @property {Lesson} lesson
 * @property {number} i the current step
 * @property {boolean} playing the step's own actions are still playing
 * @property {boolean} finished the last step is done
 * @property {"tab-start" | "tab-lessons"} tab where its player lives
 */

/** @typedef {Control | "reset" | "carry"} StripControl */

export class App {
  machine = (() => {
    // free play starts with the ripple carry (a modern pair of carry parts of our design, a chain
    // of carries in one turn), the friendlier for newcomers; the Carry switch fits the original's
    // carry instead (design/v1.3-notes.md)
    const m = new Machine();
    m.setMode("ripple");
    return m;
  })();
  /** @type {Course | null} */
  course = null;
  /**
   * The status line, as a function so it follows the language.
   * @private
   * @type {{ text: () => string; warn: boolean }}
   */
  status = { text: () => "", warn: false };
  /**
   * @private
   * @type {ViewName | null}
   */
  lastView = null;
  /**
   * An inside view under way (U11, U13, U14): the drum or carry view, chosen from the Views menu
   * or set by a lesson step. While it lasts the front is open and what is not its parts (and
   * context) is faded; it also hid the case. casing holds what to put back when it ends; null once
   * the reader set the case themselves (it is theirs then).
   * @type {{ view: ViewName; parts: string[]; context: string[]; casing: boolean | null } | null}
   */
  inside = null;
  /**
   * Called after the page's texts were put in a new language (panels the app does not own).
   * @type {() => void}
   */
  onRetranslate = () => {};

  constructor() {
    this.stage = new Stage($("stage"), $("hover"), this.machine);
    this.animator = new Animator(
      this.machine,
      () => this.stage.apart,
      () => this.changed(),
    );
    this.animator.onSetUp = () => this.sound.resync(this.machine); // setting up is silent (U29)
    window.addEventListener("pagehide", () => this.keepPlace()); // a reload or the logo's link leaves it too
    this.stage.allow = (i) => (i && possible(i, this.machine) && this.controlState(controlOf(i), shiftDir(i)).enabled ? i : null);
    this.stage.onRefused = (i) => this.refuse(i);
    this.stage.onIntent = (i) => this.doIntent(i);
    this.stage.viewer.addFrameCallback((dt) => {
      this.animator.tick(dt);
      this.sound.watch(this.machine);
      if (this.stage.tickExplode(dt)) this.render();
      this.stage.updateCallouts();
    });
    this.courseUI = new CourseUI(this);
    this.wireTopBar();
    this.wireStage();
    this.wireStrip();
  }

  // ---- state changes -------------------------------------------------------------------------------
  /** The machine moved or was set: pose the model and update the page. */
  changed() {
    this.stage.pose();
    this.render();
  }

  /**
   * @param {() => string} text
   * @param {boolean} [warn]
   */
  say(text, warn = false) {
    this.status = { text, warn };
    this.renderStatus();
  }

  /** @returns {boolean} */
  get busy() {
    return this.animator.busy;
  }

  /**
   * The controls the current lesson step asks for (null: free play, all of them).
   * @returns {Set<StripControl> | null}
   */
  allowed() {
    const c = this.course;
    if (!c || c.finished) return null;
    const task = c.lesson.steps[c.i].task;
    return new Set(task && !c.playing ? task.controls.flat() : []);
  }

  /**
   * Whether a control can be used now, and if not, why (P6).
   * @param {StripControl} control
   * @param {1 | -1} [dir] for "shift": left (1) or right (-1)
   * @returns {{ enabled: boolean; reason: (() => string) | null; wanted: boolean }}
   */
  controlState(control, dir) {
    const m = this.machine;
    const allowed = this.allowed();
    const wanted = !!allowed?.has(control) && !this.course?.playing;
    /** @param {string} key */
    const no = (key) => ({ enabled: false, reason: () => t(key), wanted });
    if (!this.stage.root) return no("status.notReady");
    if (allowed && !allowed.has(control)) return no(this.course?.playing ? "course.watching" : "status.notNow");
    if (this.busy) return no("status.busy");
    if (this.stage.apart) return no("status.apart"); // Reset too: choose another view to put it together
    if (control === "shift" && dir === 1 && m.offset >= m.maxOffset) return no("status.carriageEnd");
    if (control === "shift" && dir === -1 && m.offset <= 0) return no("status.carriageEnd");
    if (control === "carry" && !m.atRest) return no("status.busy");
    if (control === "toStop" && m.pin === null) return no("status.noPin");
    if (control === "toStop" && m.blocked) return no("status.blockedPin");
    if (control === "toStopBack" && m.pin === null) return no("status.noPin");
    if (control === "toStopBack" && m.blockedBack) return no("status.blockedPinSub");
    return { enabled: true, reason: null, wanted };
  }

  /**
   * Run a control's action if it can be used, else explain in the status line.
   * @param {StripControl} control
   * @param {() => void} action
   * @param {1 | -1} [dir]
   */
  use(control, action, dir) {
    const s = this.controlState(control, dir);
    if (!s.enabled) {
      if (s.reason) this.say(s.reason, true);
      return;
    }
    action();
  }

  /**
   * Why the crank refused to turn.
   * @param {1 | -1} dir
   * @returns {() => string}
   */
  blockText(dir) {
    const b = this.machine.startBlock(dir);
    if (b === "pin") return () => t(dir > 0 ? "status.blockedPin" : "status.blockedPinSub");
    if (b !== null && b !== "shifting") {
      // a store asked to hold two carries: one waiting where no lever reaches it (shift over it,
      // pass it on with an idle turn), or one whose lever would come too late (an idle turn first)
      const key = this.machine.carriageIndex(b.storeFull) < 0 ? "status.blockedStore" : "status.blockedStoreLate";
      return () => t(key, { place: placeWord(b.storeFull) });
    }
    return () => t("status.busy");
  }

  /** @param {1 | -1} dir */
  turn(dir) {
    const n = group3(this.inputNumber());
    this.animator.playPrims([{ theta: dir * 360 }], (blocked) => {
      if (blocked) {
        this.sound.play("refuse");
        this.say(this.blockText(blocked), true);
      }
      else this.say(() => t(dir > 0 ? "status.added" : "status.subtracted", { n }));
      this.afterLearner();
    });
  }

  /** @param {1 | -1} dir left (1) or right (-1) */
  shift(dir) {
    const to = this.machine.offset + dir;
    this.animator.playPrims([{ shift: to }], () => {
      this.say(() => t("status.shifted", { where: this.carriageWhere() }));
      this.afterLearner();
    });
  }

  toStop() {
    const before = this.machine.turns;
    this.animator.play(this.animator.expand([{ toStop: true }]), () => {
      const n = this.machine.turns - before;
      if (!this.machine.blocked) {
        // stopped short of the pin: something else blocks the crank (a full carry store)
        this.sound.play("refuse");
        this.say(this.blockText(1), true);
        return this.afterLearner();
      }
      if (n !== 0) this.sound.play("stop"); // the crank meets the pin
      this.say(() => tn("status.ranToStop", n));
      this.afterLearner();
    });
  }

  /** Turn back until the pin reaches the stop (subtracting its red number of times). */
  toStopBack() {
    const before = this.machine.turns;
    this.animator.play(this.animator.expand([{ toStopBack: true }]), () => {
      const n = before - this.machine.turns;
      if (!this.machine.blockedBack) {
        this.sound.play("refuse");
        this.say(this.blockText(-1), true);
        return this.afterLearner();
      }
      if (n !== 0) this.sound.play("stop");
      this.say(() => tn("status.ranToStopBack", n));
      this.afterLearner();
    });
  }

  /**
   * Which number circle the pin was set by: the black (adding) or the red (turning back). A hole
   * has one of each: black m and red 9 - m.
   */
  pinRed = false;

  /**
   * The pin's number as the reader set it (black, or red when set by the red circle: black m's
   * hole is red 9 - m), or null when it is out.
   * @returns {number | null}
   */
  pinNumber() {
    const p = this.machine.pin;
    if (p === null) return null;
    return this.pinRed ? 9 - p : p;
  }

  /**
   * Count the holes by the black circle (adding) or the red one (turning back); a pin already in
   * moves to the same number in the other circle.
   * @param {boolean} red
   */
  setPinCircle(red) {
    const n = this.pinNumber();
    if (n === null || red === this.pinRed) {
      this.pinRed = red;
      this.render();
      return;
    }
    this.setPin(red ? 9 - n : n, red);
  }

  /**
   * @param {number | null} hole the hole, by its black number
   * @param {boolean} [red] set by the red number (9 - hole): for turning back; taking the pin
   *   out keeps the circle chosen
   */
  setPin(hole, red = this.pinRed) {
    if (!this.machine.setPin(hole)) return;
    if (hole !== null) this.pinRed = red;
    this.say(() => (hole === null ? t("status.pinOut") : this.pinRed ? t("status.pinRed", { n: 9 - hole }) : t("status.pin", { n: hole })));
    this.afterLearner();
  }

  /**
   * Choose the carry (decision 0001, design/v1.3-notes.md): the ripple carry (our modern pair of
   *  carry parts, levers staggered units first) or the original's (all levers at once).
   * @param {CarryMode} mode
   */
  setCarryMode(mode) {
    if (!this.machine.setMode(mode)) return;
    if (this.stage.fitted === "carry") this.stage.fly("carry"); // the two sets stand apart
    this.say(() => t(`status.carry.${mode}`));
    this.afterLearner();
  }

  /** @param {number} x */
  setNumber(x) {
    this.machine.setNumber(x);
    this.say(() => t("status.set", { n: group3(x) }));
    this.afterLearner();
  }

  reset() {
    this.animator.stop();
    this.machine.reset(); // the carry stays as chosen (U30)
    this.pinRed = false; // and the pin, out, counts by the black numbers again
    // the wheels and knobs going back to zero: a quick ratchet, not a tick per knob
    this.sound.resync(this.machine);
    for (let k = 0; k < 3; k++) this.sound.play("step", { delay: k * 0.07 });
    this.say(() => t("status.reset"));
    this.afterLearner();
  }

  /** After the learner did something: update, and tell them when a task is done. */
  afterLearner() {
    this.changed();
    const c = this.course;
    const task = c && !c.finished ? c.lesson.steps[c.i].task : undefined;
    // with the dock closed, Next is out of sight: say where the lesson is (U27)
    if (task && task.check(this.machine)) this.say(() => t(this.dockClosed ? "status.stepDoneClosed" : "status.stepDone"));
  }

  /**
   * Say why a crank cannot turn the way the reader dragged it (U16).
   * @param {Intent} i
   */
  refuse(i) {
    const s = this.controlState(controlOf(i), shiftDir(i));
    if (!s.enabled) return s.reason && this.say(s.reason, true);
    if (i.kind === "turn") {
      this.sound.play("refuse"); // the machine itself refuses: the crank is blocked
      return this.say(this.blockText(i.dir), true);
    }
    this.say(() => t("status.carriageEnd"), true);
  }

  /** @param {Intent} i */
  doIntent(i) {
    if (i.kind === "turn") return this.turn(i.dir);
    if (i.kind === "shiftTo" || i.kind === "shiftStep") {
      const to = i.kind === "shiftTo" ? i.offset : this.machine.offset + i.dir;
      this.animator.playPrims([{ shift: to }], () => {
        this.say(() => t("status.shifted", { where: this.carriageWhere() }));
        this.afterLearner();
      });
      return;
    }
    applyIntentNow(i, this.machine);
    if (i.kind === "pin" && i.hole !== null) this.pinRed = false; // a hole clicked on the model: by its black number
    if (i.kind === "pin") this.say(() => (i.hole === null ? t("status.pinOut") : t("status.pin", { n: /** @type {number} */ (i.hole) })));
    else this.say(() => t("status.set", { n: group3(this.inputNumber()) }));
    this.afterLearner();
  }

  /** @returns {number} */
  inputNumber() {
    return this.machine.settings.reduce((a, s, i) => a + s * 10 ** i, 0);
  }

  /** @returns {string} */
  carriageWhere() {
    const o = this.machine.offset;
    return o === 0 ? t("value.home") : tn("value.placesLeft", o);
  }

  // ---- courses: the tutorial and the lessons ----------------------------------------------------------
  /**
   * @param {Lesson} lesson
   * @param {"tab-start" | "tab-lessons"} tab
   */
  startCourse(lesson, tab) {
    if (this.course && this.course.lesson !== lesson) this.keepPlace(); // opening another leaves this one (U2)
    if (this.resumable()?.lesson === lesson) store.set("lsr-resume", ""); // a fresh start replaces it
    this.settle();
    this.endInside();
    this.course = { lesson, i: 0, playing: false, finished: false, tab };
    this.lastView = null;
    this.enterStep(0, true);
  }

  /**
   * @param {number} i
   * @param {boolean} replay set the machine to the step's start (Back, or a new course)
   */
  enterStep(i, replay) {
    const c = this.course;
    if (!c) return;
    this.animator.stop();
    this.pinRed = !!c.lesson.steps[i].pinRed; // a lesson sets its pin by the black number, unless the step says red
    if (replay) {
      replayTo(c.lesson, i, this.machine);
      this.sound.resync(this.machine); // set up for the step, not operated: silent
      this.changed(); // pose the model before the view frames it (a carriage moved by the replay)
    }
    c.i = i;
    c.playing = true;
    this.showPresentation();
    this.say(() => "");
    this.courseUI.rebuild();
    this.changed();
    this.animator.play(this.animator.expand(c.lesson.steps[i].do ?? []), () => {
      c.playing = false;
      this.render();
    });
  }

  /**
   * Show a camera view from the Views menu, the same in free play and in a lesson step (U13, U15).
   * The drum and carry views are inside views (U11): they hide the case, open the front and fade
   * what is not their parts, and the machine works as usual; leaving one puts the case back.
   * The Taken apart view moves the parts out, which locks the controls until another view.
   * @param {ViewName} view
   */
  chooseView(view) {
    if (view === APART_VIEW && this.busy) return this.say(() => t("status.busy"), true);
    this.setView(view);
    this.stage.fly(view);
    this.render();
  }

  /**
   * Give the page a view's presentation (taken apart, inside), without moving the camera.
   * @private
   * @param {ViewName} view
   */
  setView(view) {
    this.endInside();
    this.lastView = view;
    this.stage.setExplode(view === APART_VIEW ? 1 : 0);
    const subject = INSIDE_VIEWS.has(view) ? this.insideSubject(view) : null;
    if (subject) {
      this.inside = { view, ...subject, casing: this.stage.casing };
      this.stage.casing = false;
      this.stage.cutaway = true;
      this.stage.applyToggles();
      this.stage.highlight(subject.parts, true, subject.context, view);
      this.say(() => t("status.inside"));
    }
    if (view === APART_VIEW) this.say(() => t("status.apart"));
  }

  /** The view on show: the one last chosen or set by a step. */
  get view() {
    return this.lastView ?? "overview";
  }

  /**
   * What an inside view shows: in a lesson step that uses this view, the step's subject;
   * otherwise the view's own parts.
   * @param {ViewName} view
   * @returns {{ parts: string[]; context: string[] } | null}
   */
  insideSubject(view) {
    const c = this.course;
    if (c && !c.finished) {
      const p = presentation(c.lesson, c.i, this.machine.mode);
      if (p.view === view && p.highlight.length > 0) return { parts: p.highlight, context: p.context };
    }
    const parts = this.stage.views?.[view].inside;
    return parts ? { parts, context: [] } : null;
  }

  /** End an inside view: close the front, stop fading, put the case back (unless the reader set it). */
  endInside() {
    const v = this.inside;
    if (!v) return;
    this.inside = null;
    if (v.casing !== null) this.stage.casing = v.casing;
    this.stage.cutaway = false;
    this.stage.applyToggles();
    const b = this.subject();
    this.stage.highlight(b.parts, false, b.context);
  }

  /**
   * The subject when no inside view is on: the lesson step's highlighted parts and context, or
   * nothing in free play.
   * @returns {{ parts: string[]; context: string[] }}
   */
  subject() {
    const c = this.course;
    if (!c || c.finished) return { parts: [], context: [] };
    const p = presentation(c.lesson, c.i, this.machine.mode);
    return { parts: p.highlight, context: p.context };
  }


  /**
   * Show the step's presentation: the view, and what it brings: taken apart, or the case, the
   * front and fading (U13, U15).
   * A step in an inside view counts as one: choosing another view closes the machine again.
   * @param {boolean} [fly] fly to the step's view even if it is the last one shown (Reset view)
   */
  showPresentation(fly = false) {
    const c = this.course;
    if (!c) return;
    const p = presentation(c.lesson, c.i, this.machine.mode);
    this.inside = INSIDE_VIEWS.has(p.view) && p.highlight.length > 0 ? { view: p.view, parts: p.highlight, context: p.context, casing: true } : null;
    this.stage.casing = p.casing;
    this.stage.cutaway = p.cutaway;
    this.stage.setExplode(p.explode);
    this.stage.applyToggles();
    this.stage.highlight(p.highlight, this.inside !== null, p.context, this.inside ? p.view : undefined);
    this.stage.setCallouts(p.callouts.map((x) => ({ node: x.node, text: () => t(x.text), value: x.value, anchor: x.anchor })));
    if (fly || p.view !== this.lastView) this.stage.fly(p.view);
    this.lastView = p.view;
  }

  next() {
    const c = this.course;
    if (!c || !this.canNext()) return;
    if (c.i === c.lesson.steps.length - 1) this.finishCourse();
    else this.enterStep(c.i + 1, false);
  }

  back() {
    const c = this.course;
    if (c && c.i > 0 && !this.busy) this.enterStep(c.i - 1, true);
  }

  /** @returns {boolean} */
  canNext() {
    const c = this.course;
    if (!c || c.finished || c.playing || this.busy) return false;
    const task = c.lesson.steps[c.i].task;
    return !task || task.check(this.machine);
  }

  finishCourse() {
    const c = this.course;
    if (!c) return;
    c.finished = true;
    const done = new Set(this.doneCourses());
    done.add(c.lesson.id);
    store.set("lsr-done", JSON.stringify([...done]));
    if (this.resumable()?.lesson === c.lesson) store.set("lsr-resume", "");
    this.clearPresentation();
    const title = t(c.lesson.title);
    this.say(() => (c.lesson.id === "tutorial" ? t("status.tutorialDone") : t("status.lessonDone", { title })));
    this.courseUI.rebuild();
    this.render();
  }

  /** Leave the course: free play again, with the machine as it is. Its step is kept to resume (U27). */
  closeCourse() {
    this.settle();
    this.keepPlace();
    this.course = null;
    this.clearPresentation();
    this.say(() => "");
    this.courseUI.rebuild();
    this.render();
  }

  /**
   * Clear the check marks of the tutorial and the lessons and the course to resume, after asking
   * (U35). Language, sound and the dock stay as they are.
   */
  async askClearProgress() {
    if (!(await confirmAction({ title: "clear.title", text: "clear.text", action: "clear.action" }))) return;
    store.set("lsr-done", "[]");
    store.set("lsr-resume", "");
    this.courseUI.rebuild();
    this.say(() => t("status.progressCleared"));
    this.render();
  }

  /** Remember the course under way, if unfinished, at its step (U27). */
  keepPlace() {
    const c = this.course;
    if (c && !c.finished) store.set("lsr-resume", JSON.stringify({ id: c.lesson.id, i: c.i, tab: c.tab }));
  }

  /**
   * The course left unfinished, to resume where the reader left it (U27).
   * @returns {{ lesson: Lesson; i: number; tab: "tab-start" | "tab-lessons" } | null}
   */
  resumable() {
    try {
      const v = JSON.parse(store.get("lsr-resume") || "null");
      const lesson = [TUTORIAL, ...LESSONS].find((l) => l.id === v?.id);
      if (!lesson || !Number.isInteger(v.i) || v.i < 0 || v.i >= lesson.steps.length) return null;
      return { lesson, i: v.i, tab: v.tab === "tab-lessons" ? "tab-lessons" : "tab-start" };
    } catch {
      return null;
    }
  }

  /** Go back to the course left unfinished, at its step, with the machine set as for that step. */
  resume() {
    const r = this.resumable();
    if (!r) return;
    this.startCourse(r.lesson, r.tab);
    if (r.i > 0) this.enterStep(r.i, true);
    this.showCourse();
  }

  /**
   * Start a course from the top bar: its tab comes forward, and the dock opens if it was closed.
   * @param {Lesson} lesson
   * @param {"tab-start" | "tab-lessons"} tab
   */
  startFromBar(lesson, tab) {
    this.startCourse(lesson, tab);
    this.showCourse();
  }

  /** Bring the course under way into view: its dock tab, the dock opened if it was closed. */
  showCourse() {
    const c = this.course;
    if (!c) return;
    this.openDock();
    this.courseUI.selectTab(c.tab);
  }

  /** Whether the dock is closed. */
  get dockClosed() {
    return $("workspace").classList.contains("dock-closed");
  }

  /**
   * The dock button's dot (U27): a lesson is under way in the closed dock, its guidance hidden.
   * The way back is the dock button, or the lesson's chip in the top bar.
   */
  markDock() {
    const btn = $("dockBtn");
    const dot = btn.querySelector(".dot");
    const c = this.course;
    const hidden = this.dockClosed && !!c && !c.finished;
    if (dot instanceof HTMLElement) dot.hidden = !hidden;
    setTip(btn, t(hidden ? "bar.dockShowLesson" : this.dockClosed ? "bar.dockShow" : "bar.dockHide"));
  }

  /** The machine's sounds (U29). */
  sound = new Sound();

  /** Opens the dock if it is closed (set by the top bar's wiring). */
  openDock = () => {};

  /** Bring a moving machine to rest at once (finish the turn or shift under way). */
  settle() {
    this.animator.stop();
    const m = this.machine;
    if (m.theta !== 0) m.setTheta(m.theta > 0 ? 360 : -360);
    if (m.carriagePos !== m.offset) m.setCarriagePos(Math.round(m.carriagePos));
  }

  /** @private */
  clearPresentation() {
    this.inside = null;
    this.stage.highlight([], false);
    this.stage.setCallouts([]);
    this.stage.casing = true;
    this.stage.cutaway = false;
    this.stage.applyToggles();
    this.setView(this.view); // the view on show stays, as free play shows it
  }

  /** @returns {string[]} ids of the courses completed in this browser */
  doneCourses() {
    try {
      const v = JSON.parse(store.get("lsr-done") ?? "[]");
      return Array.isArray(v) ? v.filter((x) => typeof x === "string") : [];
    } catch {
      return [];
    }
  }

  // ---- the page -------------------------------------------------------------------------------------
  /** @private */
  wireTopBar() {
    const ws = $("workspace");
    const dockBtn = $("dockBtn");
    const setDock = (/** @type {boolean} */ open) => {
      ws.classList.toggle("dock-closed", !open);
      dockBtn.dataset.l10nTip = open ? "bar.dockHide" : "bar.dockShow";
      dockBtn.innerHTML = `<i data-icon="${open ? "right_panel_close" : "right_panel_open"}"></i><i class="dot" hidden></i>`;
      applyIcons(dockBtn);
      applyL10n(/** @type {ParentNode} */ (dockBtn.parentElement));
      dockBtn.setAttribute("aria-expanded", String(open));
      store.set("lsr-dock", open ? "open" : "closed");
      this.markDock();
      this.renderStatus(); // a done step's message says where Next is
    };
    setDock(store.get("lsr-dock") !== "closed");
    this.openDock = () => setDock(true);
    // The mode, always in view (U27): free play with a menu to start or resume learning, or the
    // lesson under way with a button back to free play.
    const modeFree = $("modeFree");
    modeFree.addEventListener("click", () => {
      const r = this.resumable();
      /** @type {import("../ui/components.js").MenuItem[]} */
      const items = [];
      if (r) items.push({ label: t("mode.resume", { title: t(r.lesson.title), i: r.i + 1, n: r.lesson.steps.length }), run: () => this.resume() });
      items.push(
        { label: t(this.doneCourses().includes("tutorial") ? "mode.tutorialAgain" : "start.cta"), divider: r ? true : undefined, run: () => this.startFromBar(TUTORIAL, "tab-start") },
        {
          label: t("mode.lessons"),
          run: () => {
            this.openDock();
            this.courseUI.selectTab("tab-lessons");
          },
        },
      );
      // only when there is something to clear (U35)
      if (r || this.doneCourses().length > 0) items.push({ label: t("mode.clear"), divider: true, run: () => this.askClearProgress() });
      showMenu(modeFree, items);
    });
    $("modeShow").addEventListener("click", () => this.showCourse());
    $("modeLeave").addEventListener("click", () => this.closeCourse());
    dockBtn.addEventListener("click", () => setDock(ws.classList.contains("dock-closed")));
    wireDockHandle({ workspace: ws, dock: $("dock"), handle: $("dockHandle"), store, close: () => setDock(false) });
    const langBtn = $("langBtn");
    langBtn.addEventListener("click", () =>
      showMenu(
        langBtn,
        LOCALES.map((l) => ({ label: LOCALE_NAMES[l], lang: l, checked: l === locale(), run: () => this.setLanguage(l) })),
      ),
    );
    $("aboutBtn").addEventListener("click", () =>
      showAbout(() => {
        this.openDock();
        this.courseUI.selectTab("tab-refs");
        document.getElementById("refs-credits")?.scrollIntoView({ block: "start" });
      }),
    );
  }

  /** Show or hide the case (the Views menu's switch). In an inside view the case is the reader's then. */
  toggleCase() {
    if (this.inside) this.inside.casing = null;
    this.stage.casing = !this.stage.casing;
    this.stage.applyToggles();
    this.render();
  }

  /** Draw every kind of part in its own colour, or in its metal (the Views menu's switch). */
  toggleColours() {
    this.stage.setPartColours(!this.stage.partColours);
    this.say(() => t(this.stage.partColours ? "status.colours.on" : "status.colours.off"));
    this.render();
  }

  /** Play every motion at a quarter speed, or at the normal one (the Views menu's switch, U33). */
  toggleSlow() {
    this.animator.speed = this.animator.speed === 1 ? SLOW_SPEED : 1;
    this.say(() => t(this.animator.speed === 1 ? "status.slow.off" : "status.slow.on"));
    this.render();
  }

  /**
   * Back to where the reader should be (⌂, or Home on the 3D view): in a lesson step, the step's
   * own view and presentation; in free play, the whole machine as it first shows, case on.
   */
  resetView() {
    const c = this.course;
    if (c && !c.finished) {
      this.showPresentation(true);
      this.render();
    } else {
      this.endInside();
      this.stage.casing = true;
      this.stage.applyToggles();
      this.chooseView("overview");
    }
  }

  /** @private */
  wireStage() {
    const viewsBtn = $("viewsBtn");
    viewsBtn.addEventListener("click", () => {
      /** @type {import("../ui/components.js").MenuItem[]} */
      const items = VIEWS.map((v) => ({
        label: t(`view.${v}`),
        checked: v === this.view,
        divider: v === "register" ? true : v === "drum" ? t("view.inside") : undefined,
        run: () => this.chooseView(v),
      }));
      items.push({ label: t("view.case"), toggle: true, checked: this.stage.casing, divider: true, run: () => this.toggleCase() });
      items.push({ label: t("view.colours"), toggle: true, checked: this.stage.partColours, run: () => this.toggleColours() });
      items.push({ label: t("view.slow"), toggle: true, checked: this.animator.speed !== 1, run: () => this.toggleSlow() });
      showMenu(viewsBtn, items);
    });
    $("resetViewBtn").addEventListener("click", () => this.resetView());
    // Zoom by buttons (U24): for boards and screens that pass no wheel or pinch through. They grey
    // at the camera's limits, checked each frame (the wheel and pinch move it too).
    const zoomIn = $("zoomInBtn");
    const zoomOut = $("zoomOutBtn");
    zoomIn.addEventListener("click", () => zoomIn.getAttribute("aria-disabled") !== "true" && this.stage.zoom(1 / ZOOM_STEP));
    zoomOut.addEventListener("click", () => zoomOut.getAttribute("aria-disabled") !== "true" && this.stage.zoom(ZOOM_STEP));
    /** @type {string} */
    let room = "";
    this.stage.viewer.addFrameCallback(() => {
      const r = this.stage.zoomRoom();
      const now = `${r.nearer}${r.farther}`;
      if (now === room) return;
      room = now;
      zoomIn.setAttribute("aria-disabled", String(!r.nearer));
      zoomOut.setAttribute("aria-disabled", String(!r.farther));
    });
    // The 3D view by keyboard (U24), while it has the focus: the arrow keys turn it, Shift and the
    // arrow keys move it, + and − zoom, Home resets the view.
    const canvas = this.stage.viewer.renderer.domElement;
    canvas.tabIndex = 0;
    canvas.setAttribute("role", "application");
    canvas.addEventListener("keydown", (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return; // the browser's own zoom and shortcuts
      const turn = (TURN_STEP_DEG * Math.PI) / 180;
      /** @type {Record<string, () => void>} */
      const keys = e.shiftKey
        ? {
            ArrowLeft: () => this.stage.pan(PAN_STEP, 0),
            ArrowRight: () => this.stage.pan(-PAN_STEP, 0),
            ArrowUp: () => this.stage.pan(0, -PAN_STEP),
            ArrowDown: () => this.stage.pan(0, PAN_STEP),
          }
        : {
            ArrowLeft: () => this.stage.orbit(turn, 0),
            ArrowRight: () => this.stage.orbit(-turn, 0),
            // each arrow turns the machine as dragging that way does
            ArrowUp: () => this.stage.orbit(0, turn),
            ArrowDown: () => this.stage.orbit(0, -turn),
          };
      Object.assign(keys, {
        "+": () => this.stage.zoom(1 / ZOOM_STEP),
        "=": () => this.stage.zoom(1 / ZOOM_STEP),
        "-": () => this.stage.zoom(ZOOM_STEP),
        _: () => this.stage.zoom(ZOOM_STEP),
        Home: () => this.resetView(),
      });
      const act = keys[e.key];
      if (!act) return;
      e.preventDefault();
      act();
    });
  }

  /** @private */
  wireStrip() {
    const input = /** @type {HTMLInputElement} */ ($("numInput"));
    // U19: the dials follow every keystroke; the status line waits until the typing pauses, so
    // it (and a screen reader) does not report each digit on the way.
    /** @type {ReturnType<typeof setTimeout> | undefined} */
    let pending;
    /** @param {number} x */
    const report = (x) => {
      clearTimeout(pending);
      pending = undefined;
      this.say(() => t("status.set", { n: group3(x) }));
      this.afterLearner();
    };
    input.addEventListener("input", () => {
      const digits = input.value.replace(/\D/g, "").slice(0, 8);
      if (digits !== input.value) input.value = digits;
      const x = Number(digits || "0");
      if (x === this.inputNumber() || !this.controlState("input").enabled) return;
      this.machine.setNumber(x);
      this.changed();
      clearTimeout(pending);
      pending = setTimeout(() => report(x), 600);
    });
    // Enter, Tab or leaving the box: say it now
    const commit = () => {
      const x = Number(input.value.replace(/\D/g, "").slice(0, 8) || "0");
      if (x !== this.inputNumber()) this.use("input", () => this.setNumber(x));
      else if (pending !== undefined) report(x);
      this.render();
    };
    input.addEventListener("change", commit);
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        commit();
        // on a touch screen Enter is the keyboard's Done key: put the keyboard away
        if (window.matchMedia("(pointer: coarse)").matches) input.blur();
        else input.select();
      }
    });
    input.addEventListener("beforeinput", (e) => {
      const s = this.controlState("input");
      if (!s.enabled) {
        e.preventDefault();
        if (s.reason) this.say(s.reason, true);
      }
    });
    input.addEventListener("focus", () => input.select());
    $("addBtn").addEventListener("click", () => this.use("add", () => this.turn(1)));
    $("subBtn").addEventListener("click", () => this.use("sub", () => this.turn(-1)));
    $("leftBtn").addEventListener("click", () => this.use("shift", () => this.shift(1), 1));
    $("rightBtn").addEventListener("click", () => this.use("shift", () => this.shift(-1), -1));
    $("toStopBtn").addEventListener("click", () => this.use("toStop", () => this.toStop()));
    $("toStopBackBtn").addEventListener("click", () => this.use("toStopBack", () => this.toStopBack()));
    $("resetBtn").addEventListener("click", () => this.use("reset", () => this.reset()));
    // the machine's sound, on or off, remembered (U29)
    const soundBtn = $("soundBtn");
    const setMuted = (/** @type {boolean} */ muted) => {
      this.sound.muted = muted;
      store.set("lsr-sound", muted ? "off" : "on");
      soundBtn.replaceChildren(icon(muted ? "volume_off" : "volume_up"));
      setTip(soundBtn, t(muted ? "strip.unmute" : "strip.mute"));
    };
    setMuted(store.get("lsr-sound") === "off");
    soundBtn.addEventListener("click", () => setMuted(!this.sound.muted));
    const pinBtn = $("pinBtn");
    pinBtn.addEventListener("click", () =>
      this.use("pin", () =>
        showMenu(
          pinBtn,
          [
            // which number circle the holes are counted by: black for adding, red for turning back
            { label: t("strip.pin.adding"), checked: !this.pinRed, run: () => this.use("pin", () => this.setPinCircle(false)) },
            { label: t("strip.pin.subtracting"), checked: this.pinRed, run: () => this.use("pin", () => this.setPinCircle(true)) },
            { label: t("strip.pin.out"), checked: this.machine.pin === null, divider: true, run: () => this.use("pin", () => this.setPin(null)) },
            // 0 too: the hole beside the stop, where a pin counts the turns from (dividing)
            ...[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((n) => ({
              label: String(n),
              checked: this.pinNumber() === n,
              divider: n === 0 ? t("strip.pin.hole") : undefined,
              run: () => this.use("pin", () => this.setPin(this.pinRed ? 9 - n : n, this.pinRed)),
            })),
          ],
        ),
      ),
    );
    const carryBtn = $("carryBtn");
    carryBtn.addEventListener("click", () =>
      this.use("carry", () =>
        showMenu(
          carryBtn,
          /** @type {CarryMode[]} */ (["ripple", "simultaneous"]).map((mode) => ({
            label: t(`strip.carry.${mode}`),
            detail: t(`strip.carry.${mode}.detail`),
            checked: this.machine.mode === mode,
            run: () => this.use("carry", () => this.setCarryMode(mode)),
          })),
        ),
      ),
    );
  }

  /** @param {Locale} l */
  async setLanguage(l) {
    await load(l);
    setLocale(l);
    store.set("lsr-locale", l);
    this.retranslate();
  }

  /** Put every text on the page in the current language. */
  retranslate() {
    const l = locale();
    document.documentElement.lang = l;
    document.title = t("app.title");
    document.querySelector('meta[name="description"]')?.setAttribute("content", t("app.description"));
    $("langShort").textContent = LOCALE_SHORT[l];
    applyL10n(document);
    this.courseUI.rebuild();
    this.stage.retranslate();
    this.onRetranslate();
    this.renderStatus();
    this.render();
  }

  /** Update everything that follows the machine and the course. */
  render() {
    const m = this.machine;
    // readouts
    $("resultOut").textContent = group3(m.shownText());
    const ring = m.countedTurns(); // as the counter shows them (it steps part-way through a turn)
    const turns = $("turnsOut");
    turns.textContent = String(Math.abs(ring));
    turns.classList.toggle("red", ring < 0);
    // Whole places only (U21): the carriage works only at a place. While it moves (the offset is
    // still where it set out from), show the last place it has reached, so a long shift counts
    // place by place as it passes them.
    const reached = m.carriagePos >= m.offset ? Math.floor(m.carriagePos + 1e-6) : Math.ceil(m.carriagePos - 1e-6);
    const place = String(reached);
    $("placeOut").textContent = place;
    $("placeStrip").textContent = place;
    // the strip
    /**
     * @param {string} id
     * @param {StripControl} control
     * @param {1 | -1} [dir]
     */
    const show = (id, control, dir) => {
      const s = this.controlState(control, dir);
      const b = $(id);
      b.setAttribute("aria-disabled", String(!s.enabled));
      b.classList.toggle("wanted", s.wanted && s.enabled);
    };
    show("addBtn", "add");
    show("subBtn", "sub");
    show("leftBtn", "shift", 1);
    show("rightBtn", "shift", -1);
    // the carriage's place box greys when neither arrow can be used (taken apart, busy, a lesson)
    const shiftOff = !this.controlState("shift", 1).enabled && !this.controlState("shift", -1).enabled;
    /** @type {HTMLElement} */ ($("placeStrip").parentElement).setAttribute("aria-disabled", String(shiftOff));
    show("pinBtn", "pin");
    show("toStopBtn", "toStop");
    show("toStopBackBtn", "toStopBack");
    show("resetBtn", "reset");
    show("carryBtn", "carry");
    const input = /** @type {HTMLInputElement} */ ($("numInput"));
    const inputState = this.controlState("input");
    input.readOnly = !inputState.enabled;
    input.setAttribute("aria-disabled", String(!inputState.enabled));
    $("numberField").classList.toggle("wanted", inputState.wanted && inputState.enabled);
    if (document.activeElement !== input) input.value = String(this.inputNumber());
    // the number the pin was set by: black (adding) or red (turning back, the hole's other number)
    const red = m.pin !== null && this.pinRed;
    $("pinValue").textContent = m.pin === null ? "–" : String(this.pinNumber());
    $("pinValue").classList.toggle("red", red);
    // its name says the number it was set by, black or red (U22); the tooltip keeps what the pin does
    $("pinBtn").setAttribute(
      "aria-label",
      m.pin === null ? t("strip.pin.nameOut") : red ? t("status.pinRed", { n: 9 - m.pin }) : t("status.pin", { n: m.pin }),
    );
    $("carryValue").textContent = t(`strip.carry.${m.mode}.short`);
    $("carryBtn").setAttribute("aria-label", t("strip.carry.name", { mode: t(`strip.carry.${m.mode}`) }));
    // the view on show, on the Views menu's button
    const viewName = t(`view.${this.view}`);
    $("viewName").textContent = viewName;
    this.stage.viewer.renderer.domElement.setAttribute("aria-label", t("stage.keys"));
    setTip($("viewsBtn"), `${t("tool.views")}: ${viewName}`);
    // the course and the mode
    this.courseUI.update();
    const c = this.course;
    const inCourse = !!c && !c.finished;
    this.markDock();
    setTip($("soundBtn"), t(this.sound.muted ? "strip.unmute" : "strip.mute"));
    $("stage").classList.toggle("in-lesson", inCourse);
    $("modeFree").hidden = inCourse;
    $("modeLesson").hidden = !inCourse;
    if (c && inCourse) {
      const n = c.lesson.steps.length;
      $("modeLong").textContent = t("mode.step", { title: t(c.lesson.title), i: c.i + 1, n });
      $("modeShort").textContent = `${c.i + 1}/${n}`;
    }
  }

  renderStatus() {
    const s = $("status");
    s.textContent = this.status.text();
    s.classList.toggle("warn", this.status.warn);
  }
}
