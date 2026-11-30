import tables from "../../params/carry-tables.json" with { type: "json" };
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, it } from "node:test";
import { DIGIT_PITCH, Machine } from "../../js/sim/machine.js";
import { divide, multiply, registerValue } from "../../js/sim/operations.js";
import * as M from "../../js/sim/kinematicsM1.js";

describe("Machine (16-digit register, 8-digit carriage)", () => {
  it("1709 × 365 = 623785 with the Magna Rota pin stopping the crank", () => {
    const m = new Machine();
    m.setNumber(1709);
    m.setOffset(0);
    m.setPin(5);
    assert.equal(m.runToStop(), 5);
    assert.equal(m.blocked, true);
    assert.equal(m.turn(1), false); // the pin is against the stop
    assert.equal(m.shownNumber(), 8545);
    m.setOffset(1);
    m.setPin(6);
    m.runToStop();
    assert.equal(m.shownNumber(), 111085);
    m.setOffset(2);
    m.setPin(3);
    m.runToStop();
    assert.equal(m.shownNumber(), 623785);
    assert.equal(m.pending.every((p) => p === 0), true);
  });

  it("623785 ÷ 1709 = 365 remainder 0 by subtracting and shifting", () => {
    const m = new Machine();
    m.setResult(623785);
    assert.deepEqual(divide(m, 1709), [3, 6, 5]);
    assert.equal(registerValue(m), 0);
    assert.equal(m.pending.every((p) => p === 0), true);
  });

  it("random multiplications and divisions match integer arithmetic", () => {
    let seed = 11;
    /** @param {number} n */
    const rnd = (n) => ((seed = (seed * 1103515245 + 12345) % 2 ** 31), Math.floor((seed / 2 ** 31) * n));
    for (let k = 0; k < 25; k++) {
      const a = 1 + rnd(99999);
      const b = 1 + rnd(999);
      const m = new Machine();
      m.setNumber(a);
      multiply(m, b);
      assert.equal(registerValue(m), a * b);
      const q = divide(m, a);
      assert.equal(Number(q.join("")), b);
      assert.equal(registerValue(m), 0);
    }
  });

  it("full-size 8 × 8-digit products are exact, and divide back, in both modes", () => {
    // Exact in BigInt: up to 16 digits, beyond what a Number holds exactly. The register's
    // value counts the carries still waiting in its stores.
    /** @param {Machine} m */
    const exact = (m) => {
      let x = BigInt(m.shownText());
      m.pending.forEach((p, k) => (x += BigInt(p) * 10n ** BigInt(k + 1)));
      return x + BigInt(m.carryOut) * 10n ** BigInt(m.registerDigits);
    };
    let seed = 3;
    /** @param {number} n */
    const rnd = (n) => ((seed = (seed * 1103515245 + 12345) % 2 ** 31), Math.floor((seed / 2 ** 31) * n));
    for (const mode of /** @type {const} */ (["ripple", "simultaneous"])) {
      const pairs = [[99_999_999, 99_999_999], ...Array.from({ length: 10 }, () => [10_000_000 + rnd(90_000_000), 10_000_000 + rnd(90_000_000)])];
      for (const [a, b] of pairs) {
        const m = new Machine();
        m.setMode(mode);
        m.setNumber(a);
        multiply(m, b);
        assert.equal(exact(m), BigInt(a) * BigInt(b), `${mode}: ${a} × ${b}`);
        assert.equal(Number(divide(m, a).join("")), b, `${mode}: ${a} × ${b} ÷ ${a}`);
        assert.equal(exact(m), 0n, `${mode}: ${a} × ${b} ÷ ${a} leaves no remainder`);
      }
    }
  });

  it("the original's carry multiplies 8 × 8 digits with no idle turns in between (Badur, after Wagner's protocol of 1706)", () => {
    // Klaus Badur multiplied two 8-digit numbers on his replica built as the original, after a
    // protocol by R. C. Wagner (1706), without finishing carries with 0 on the knobs in between
    // (design/v1.4-notes.md, 2026-11-28); his book: only the last operation needs idle turns.
    let seed = 1706;
    /** @param {number} n */
    const rnd = (n) => ((seed = (seed * 1103515245 + 12345) % 2 ** 31), Math.floor((seed / 2 ** 31) * n));
    let leftBehind = 0;
    for (let n = 0; n < 60; n++) {
      const a = 10_000_000 + rnd(90_000_000);
      const b = 10_000_000 + rnd(90_000_000);
      const m = new Machine();
      m.setMode("simultaneous");
      m.setNumber(a);
      String(b).split("").reverse().forEach((d, o) => {
        m.setOffset(o);
        for (let t = 0; t < Number(d); t++) {
          // a carry waiting under the carriage is finished by the next turn, before or after
          // its digit transfer: never more than a few wait at once, and no turn is refused
          assert.ok(m.pending.filter(Boolean).length <= 3, `${a} × ${b}: carries pile up`);
          assert.equal(m.turn(1), true, `${a} × ${b}: a turn refused at offset ${o}`);
        }
      });
      assert.equal(BigInt(registerValue(m)), BigInt(a) * BigInt(b));
      // at the end, idle turns finish the carries still under the carriage, two places a turn
      m.setNumber(0);
      for (let t = 0; t < 2; t++) m.turn(1);
      assert.equal(m.pending.slice(m.offset).some(Boolean), false, `${a} × ${b}: idle turns left a carry under the carriage`);
      // a carry the carriage left behind, below it, waits for the carriage to come back over it
      const behind = m.pending.findIndex(Boolean);
      if (behind >= 0) {
        leftBehind++;
        m.setOffset(behind);
        m.turn(1);
        m.turn(1);
      }
      assert.equal(m.shownText().replace(/^0+/, ""), String(BigInt(a) * BigInt(b)), `${a} × ${b}`);
    }
    assert.ok(leftBehind < 6, `carries left behind the carriage in ${leftBehind} of 60 products`);
  });

  it("Wagner's protocol of 1706: 12405897 × 96878532 = 1201865089503204, units first, a place per digit", () => {
    // K. Badur sent the protocol (design/v1.5-notes.md, 2026-11-29); Wagner wrote the running
    // total after every turn. The ripple carry gives every row exactly; the original's carry needs
    // no idle turn along the way, and one at the end for the carry still waiting in digit 13.
    const a = 12405897;
    const P = 1201865089503204n;
    for (const mode of /** @type {const} */ (["ripple", "simultaneous"])) {
      const m = new Machine();
      m.setMode(mode);
      m.setNumber(a);
      let total = 0n;
      let rowsWaiting = 0;
      String(96878532).split("").reverse().forEach((d, o) => {
        m.setOffset(o);
        for (let t = 0; t < Number(d); t++) {
          assert.equal(m.turn(1), true, `${mode}: a turn refused`);
          total += BigInt(a) * 10n ** BigInt(o);
          assert.equal(BigInt(registerValue(m)), total, `${mode}: the register's value`);
          if (BigInt(m.shownText()) !== total) rowsWaiting++;
        }
      });
      if (mode === "ripple") {
        assert.equal(rowsWaiting, 0);
        assert.equal(BigInt(m.shownText()), P);
      } else {
        assert.equal(rowsWaiting, 14, "rows where a carry is still waiting");
        assert.deepEqual(m.pending.map((p, k) => (p ? k : -1)).filter((k) => k >= 0), [13]);
        m.setNumber(0);
        m.turn(1);
        assert.equal(BigInt(m.shownText()), P, "after one idle turn");
      }
    }
  });

  it("Wagner's protocol backward: the same turns subtracted bring 1201865089503204 back to 0, and dividing by 12405897 gives 96878532", () => {
    // Badur computed the protocol "vorwärts und rückwärts" (forward and backward)
    const a = 12405897;
    for (const mode of /** @type {const} */ (["ripple", "simultaneous"])) {
      const m = new Machine();
      m.setMode(mode);
      m.setResult(1201865089503204);
      m.setNumber(a);
      String(96878532).split("").reverse().forEach((d, o) => {
        m.setOffset(o);
        for (let t = 0; t < Number(d); t++) assert.equal(m.turn(-1), true, `${mode}: a turn refused`);
      });
      assert.equal(BigInt(registerValue(m)), 0n, `${mode}: the register's value`);
      m.setNumber(0);
      for (let t = 0; t < 2; t++) m.turn(-1);
      m.setOffset(0);
      for (let t = 0; t < 2; t++) m.turn(-1);
      assert.equal(BigInt(m.shownText()), 0n, `${mode}: all borrows finished`);
      const d = new Machine();
      d.setMode(mode);
      d.setResult(1201865089503204);
      assert.equal(divide(d, a).join(""), "96878532", `${mode}: the quotient`);
      assert.equal(BigInt(registerValue(d)), 0n);
    }
  });

  it("a carry above the carriage stays stored until the carriage is shifted over it", () => {
    const m = new Machine();
    m.setResult(999_999_999);
    m.setNumber(1);
    m.turn(1);
    assert.equal(m.shownNumber(), 0); // the nine 9s turned to 0 ...
    assert.equal(m.pending[8], 1); // ... and digit 8's carry waits: no lever above carriage digit 7
    assert.equal(registerValue(m), 1_000_000_000);
    m.setOffset(1);
    m.setNumber(0);
    m.turn(1); // the shifted carriage's top lever executes it early in the turn
    assert.equal(m.shownNumber(), 1_000_000_000);
    assert.equal(m.pending.every((p) => p === 0), true);
  });

  it("refuses a turn that would store a second carry above the carriage; shifting first keeps the count exact", () => {
    const m = new Machine();
    m.setNumber(9_999_999);
    for (let n = 1; n <= 200; n++) assert.equal(m.turn(1), true);
    assert.equal(m.pending[8], 1); // stored at the 101st addition, still waiting
    assert.equal(registerValue(m), 200 * 9_999_999);
    // The 201st addition would wrap digit 8 again while its first carry waits.
    assert.deepEqual(m.startBlock(1), { storeFull: 8 });
    assert.equal(m.turn(1), false);
    assert.equal(m.theta, 0);
    assert.equal(registerValue(m), 200 * 9_999_999); // nothing lost, nothing moved
    // What the operator does: shift over digit 8, one idle turn, shift back, carry on.
    m.setNumber(0);
    m.setOffset(1);
    assert.equal(m.turn(1), true);
    assert.equal(m.pending.every((p) => p === 0), true);
    m.setOffset(0);
    m.setNumber(9_999_999);
    assert.equal(m.turn(1), true);
    assert.equal(registerValue(m), 201 * 9_999_999);
  });

  it("allows a turn that cancels a waiting carry with a borrow (the store goes back to rest)", () => {
    const m = new Machine();
    m.setResult(999_999_999);
    m.setNumber(1);
    m.turn(1);
    assert.equal(m.pending[8], 1);
    assert.equal(m.startBlock(-1), null);
    assert.equal(m.turn(-1), true); // digit 8 borrows 0 -> 9: the store returns from 18 to 0
    assert.equal(m.pending.every((p) => p === 0), true);
    assert.equal(registerValue(m), 999_999_999);
  });

  it("the pin at red m (the hole of black 9 - m) runs back to the stop after m turns: subtracting m times", () => {
    for (const red of [1, 5, 8, 9]) {
      const m = new Machine();
      m.setResult(10_000);
      m.setNumber(7);
      assert.equal(m.setPin(9 - red), true); // red 9 is the hole of black 0
      assert.equal(m.runBackToStop(), red);
      assert.equal(m.blockedBack, true);
      assert.equal(m.shownNumber(), 10_000 - 7 * red);
    }
  });

  it("the pin lets the crank turn back 9 - m whole turns, then refuses", () => {
    for (const hole of [0, 3, 8, 9]) {
      const m = new Machine();
      m.setPin(hole);
      let back = 0;
      while (m.turn(-1)) back++;
      assert.equal(back, 9 - hole, `hole ${hole}`);
      assert.equal(m.startBlock(-1), "pin", `hole ${hole}: the next turn back would jam on the finger`);
      assert.equal(m.startBlock(1), null, `hole ${hole}: forward is free again`);
    }
    // forward still stops at the stop after m turns, and from there it may turn back
    const m = new Machine();
    m.setPin(3);
    assert.equal(m.runToStop(), 3);
    assert.equal(m.startBlock(-1), null);
  });

  it("names the reason a turn cannot start", () => {
    const m = new Machine();
    m.setPin(2);
    m.runToStop();
    assert.equal(m.startBlock(1), "pin");
    m.setPin(null);
    m.setCarriagePos(0.5);
    assert.equal(m.startBlock(1), "shifting");
  });

  it("simultaneous mode (the original) moves a waiting chain on two places per idle turn", () => {
    const m = new Machine();
    m.setMode("simultaneous");
    m.setResult(9999);
    m.setNumber(1);
    m.turn(1);
    assert.equal(m.shownNumber(), 9900);
    assert.deepEqual(m.pending.slice(0, 5), [0, 1, 0, 0, 0]);
    m.setNumber(0);
    m.turn(1); // early pass: hundreds; main pass: thousands; the ten-thousands carry waits
    assert.equal(m.shownNumber(), 0);
    assert.deepEqual(m.pending.slice(0, 5), [0, 0, 0, 1, 0]);
    m.turn(1);
    assert.equal(m.shownNumber(), 10000);
    assert.equal(m.pending.every((p) => p === 0), true);
  });

  it("simultaneous mode borrows as it carries, mirrored: 10000 − 1 shows 10099, then 19999, then 9999", () => {
    const m = new Machine();
    m.setMode("simultaneous");
    m.setResult(10_000);
    m.setNumber(1);
    assert.equal(m.turn(-1), true);
    assert.equal(m.shownNumber(), 10_099);
    assert.deepEqual(m.pending.slice(0, 5), [0, -1, 0, 0, 0]); // the tens' borrow waits
    m.setNumber(0);
    assert.equal(m.turn(-1), true);
    assert.equal(m.shownNumber(), 19_999);
    assert.deepEqual(m.pending.slice(0, 5), [0, 0, 0, -1, 0]); // moved on two places
    assert.equal(m.turn(-1), true);
    assert.equal(m.shownNumber(), 9_999);
    assert.equal(m.pending.every((p) => p === 0), true);
  });

  it("simultaneous mode: the book's 099 + 3 shows 002, then 102 after one idle turn (WALSDORF2014)", () => {
    const m = new Machine();
    m.setMode("simultaneous");
    m.setResult(99);
    m.setNumber(3);
    m.turn(1);
    assert.equal(m.shownNumber(), 2);
    assert.deepEqual(m.pending.slice(0, 3), [0, 1, 0]);
    m.setNumber(0);
    m.turn(1);
    assert.equal(m.shownNumber(), 102);
    assert.equal(m.pending.every((p) => p === 0), true);
  });

  it("simultaneous mode: a following sum finishes a waiting carry by itself (WALSDORF2014)", () => {
    const m = new Machine();
    m.setMode("simultaneous");
    m.setResult(999);
    m.setNumber(1);
    m.turn(1);
    assert.equal(m.shownNumber(), 900);
    m.setNumber(5);
    assert.equal(m.turn(1), true);
    assert.equal(m.shownNumber(), 1005);
    assert.equal(m.pending.every((p) => p === 0), true);
  });

  it("simultaneous mode: the horns are the original's 90 deg apart at their outer edges, and pass outside the ribs", () => {
    const outer = M.ORIGINAL_SPREAD + 2 * tables.horn_tip_half_angle;
    assert.ok(Math.abs(outer - 90) < 1e-9, `${outer}`);
    for (const dir of /** @type {const} */ ([1, -1])) {
      const [early, main] = M.leverPasses(0, "simultaneous", dir);
      assert.ok(early + M.executionTravel("simultaneous") < 78.75, `early pass ${early} done before the ribs`);
      assert.ok(main > 281.25 && main + M.executionTravel("simultaneous") < 360, `main pass ${main} after the ribs`);
    }
  });

  it("simultaneous mode: every lever has the same phase and spread", () => {
    const ph = Array.from({ length: 8 }, (_, j) => M.hornPhases(j, "simultaneous"));
    for (const p of ph) {
      assert.equal(p.add, ph[0].add);
      assert.equal(p.sub, ph[0].sub);
    }
  });

  it("ripple mode finishes an 8-digit carry chain inside one turn", () => {
    const m = new Machine();
    m.setResult(99_999_999);
    m.setNumber(1);
    m.turn(1);
    assert.equal(m.shownNumber(), 100_000_000);
    assert.equal(m.pending.every((p) => p === 0), true);
  });

  it("ripple mode runs an 8-digit borrow chain through inside one turn", () => {
    const m = new Machine();
    m.setResult(100_000_000);
    m.setNumber(1);
    assert.equal(m.turn(-1), true);
    assert.equal(m.shownNumber(), 99_999_999);
    assert.equal(m.pending.every((p) => p === 0), true);
  });

  it("ripple mode at the carriage's last place carries through every lever into the top digit", () => {
    const m = new Machine();
    assert.equal(m.setOffset(m.maxOffset), true);
    m.setNumber(99_999_999);
    assert.equal(m.turn(1), true);
    m.setNumber(1);
    assert.equal(m.turn(1), true);
    assert.equal(m.shownNumber(), 10 ** 15); // 99999999 × 10^7 + 10^7
    assert.equal(m.pending.every((p) => p === 0), true);
  });

  it("ripple mode: units first, each lever after the one below has passed its carry on, all done inside the turn", () => {
    const exec = M.executionTravel("ripple");
    const transfer = M.transferTravel("ripple");
    for (const dir of /** @type {const} */ ([1, -1])) {
      for (let i = 0; i < 8; i++) {
        const [early, main] = M.leverPasses(i, "ripple", dir);
        assert.ok(early > 0 && early + exec < 78.75, `lever ${i}: early pass ${early} done before the ribs`);
        assert.ok(main > 281.25 && main + exec < 360, `lever ${i}: main pass ${main} after the ribs, done by 360`);
        if (i > 0) {
          const [, below] = M.leverPasses(i - 1, "ripple", dir);
          assert.ok(main - below >= transfer, `lever ${i} follows lever ${i - 1} after its transfer (${main - below})`);
        }
      }
    }
  });

  it("the revolution counter steps a tenth of a turn once a turn, driven by the 17th shaft's single tooth", () => {
    // the star wheel K is pushed one tooth (24 deg) while the single tooth passes it, then rests
    for (const dir of /** @type {const} */ ([1, -1])) {
      let last = 0;
      for (let t = 0; t <= 360; t += 0.5) {
        const s = M.counterStep(dir * t);
        assert.ok(dir * s >= dir * last - 1e-9, `${dir}: monotonic at ${t}`);
        last = s;
      }
      assert.ok(Math.abs(M.counterStep(dir * 90)) < 1e-12); // still before the tooth arrives
      assert.ok(Math.abs(M.counterStep(dir * 300) - dir) < 1e-9); // the step done, before the turn ends
    }
    const m = new Machine();
    m.setNumber(1);
    m.setTheta(90);
    assert.ok(Math.abs(m.machinePose().counterRing) < 1e-12);
    m.setTheta(300);
    assert.ok(Math.abs(m.machinePose().counterRing + 36) < 1e-9); // anticlockwise from above when adding (Badur)
    m.setTheta(360);
    assert.equal(m.ringTurns, 1);
    assert.ok(Math.abs(m.machinePose().counterRing + 36) < 1e-9);
  });

  it("the lever phases the build draws each Zweihorn with are the simulator's (pnpm phases)", () => {
    // each lever's Zweihorn is one part: build_m2.py puts its two horns the lever's spread apart
    const file = JSON.parse(readFileSync(new URL("../../params/lever-phases.json", import.meta.url), "utf8"));
    for (const mode of /** @type {const} */ (["simultaneous", "ripple"])) {
      for (let j = 0; j < 8; j++) {
        const ph = M.hornPhases(j, mode);
        assert.ok(Math.abs(file[mode][j].add - ph.add) < 1e-5 && Math.abs(file[mode][j].sub - ph.sub) < 1e-5, `${mode} lever ${j}: run pnpm phases`);
      }
    }
  });

  it("ripple mode: every resting horn is at least 18 deg off the vertical, so the carriage shifts clear of waiting stores", () => {
    // 2D study (design/v1.3-notes.md): a horn of the ripple set resting within 18 deg of the line
    // to the store would meet a stored (waiting) five-horn s' as the carriage slides under it
    const off = (/** @type {number} */ a) => Math.abs((((a - 90) % 360) + 540) % 360 - 180);
    for (let i = 0; i < 8; i++) {
      const ph = M.hornPhases(i, "ripple");
      assert.ok(off(ph.add) >= 18 && off(ph.sub) >= 18, `lever ${i}: ${ph.add}, ${ph.sub}`);
    }
  });

  it("ripple mode: a horn arriving while its store is still turning catches it from behind and brings it to 18", () => {
    const c = tables.zweihorn_ripple.catch;
    assert.ok(c && c.start < 0, "the ripple set has a catch lead-in");
    assert.equal(M.catchCurve(0, "ripple"), null);
    assert.equal(M.catchCurve(c.start - 0.1, "ripple"), null);
    assert.equal(M.catchCurve(-1, "simultaneous"), null);
    let last = -Infinity;
    for (let t = c.start; t < 0; t += 0.05) {
      const s = /** @type {number} */ (M.catchCurve(t, "ripple"));
      assert.ok(s >= last - 1e-9 && s <= 18 + 1e-9, `t ${t}: ${s}`);
      last = s;
    }
    assert.ok(last > 17.5, `${last}`);
    // in a chain the next store is caught on its way up and reaches 18 before its lever's pass
    const m = new Machine();
    m.setResult(999);
    m.setNumber(1);
    const w1 = M.leverWindow(1, "ripple");
    let caught = false;
    for (let t = w1 + c.start; t <= w1; t += 0.1) {
      m.setTheta(t);
      const s = m.machinePose().register[1].store;
      const h = M.catchCurve(t - w1, "ripple");
      if (h !== null && s >= M.catchFrom("ripple") && s < 18) {
        assert.ok(s >= h - 1e-6, `θ ${t}: store ${s} behind the horn ${h}`);
        caught = true;
      }
    }
    assert.ok(caught, "store 1 is caught in 999 + 1");
    m.setTheta(w1);
    assert.ok(Math.abs(m.machinePose().register[1].store - 18) < 0.5);
    m.setTheta(360);
    assert.equal(m.shownNumber(), 1000);
  });

  it("refuses a turn in which a wheel would pass 9 twice while its first carry still waits", () => {
    // Store 8's carry waits. After the shift, lever 6's early pass executes it before the ribs,
    // so wheel 9 passes 9 and store 9 takes a carry that waits for lever 7's pass (332 deg); but
    // lever 6's main pass (326 deg) hands wheel 9 a second carry first: two carries in store 9.
    const m = new Machine();
    m.setResult(9_909_999_999);
    m.setNumber(99_999_999);
    m.turn(1);
    assert.equal(m.pending[8], 1);
    m.setOffset(2);
    assert.deepEqual(m.startBlock(1), { storeFull: 9 });
    assert.equal(m.turn(1), false);
    assert.equal(registerValue(m), 10_009_999_998); // nothing moved, nothing lost
    // what the page advises (status.blockedStoreLate): an idle turn the same way first
    m.setNumber(0);
    assert.equal(m.turn(1), true);
    m.setNumber(99_999_999);
    assert.equal(m.turn(1), true);
    assert.equal(registerValue(m), 10_009_999_998 + 9_999_999_900);
  });

  it("random additions and subtractions at any carriage place stay exact, in both modes", () => {
    // The register's exact value: its digits, the carries waiting in the stores and what left the top.
    /** @param {Machine} m */
    const exact = (m) => {
      let x = BigInt(m.carryOut);
      for (let k = m.registerDigits - 1; k >= 0; k--) x = x * 10n + BigInt(m.digits[k]);
      m.pending.forEach((p, k) => (x += BigInt(p) * 10n ** BigInt(k + 1)));
      return x;
    };
    let seed = 7;
    /** @param {number} n */
    const rnd = (n) => ((seed = (seed * 1103515245 + 12345) % 2 ** 31), Math.floor((seed / 2 ** 31) * n));
    for (const mode of /** @type {const} */ (["ripple", "simultaneous"])) {
      for (let trial = 0; trial < 20; trial++) {
        const m = new Machine();
        m.setMode(mode);
        let want = 0n;
        for (let step = 0; step < 20; step++) {
          const o = rnd(m.maxOffset + 1);
          const x = rnd(3) === 0 ? 99_999_999 : rnd(10 ** (1 + rnd(8)));
          /** @type {1 | -1} */
          const dir = rnd(2) ? 1 : -1;
          m.setOffset(o);
          m.setNumber(x);
          if (!m.canStart(dir)) continue; // a store would have to hold two carries: refused
          assert.equal(m.turn(dir), true);
          want += BigInt(dir * x) * 10n ** BigInt(o);
          assert.equal(exact(m), want, `${mode}, trial ${trial}, step ${step}`);
        }
      }
    }
  });

  it("reads all 16 digits exactly, and knows when the register is below zero", () => {
    const m = new Machine();
    assert.equal(m.shownText(), "0");
    m.setNumber(99_999_999);
    multiply(m, 99_999_999); // the largest product, beyond 2^53
    assert.equal(m.shownText(), (99_999_999n * 99_999_999n).toString());
    m.reset();
    m.setOffset(7);
    m.setNumber(1);
    m.turn(-1); // 0 - 10^7: the borrow leaves the top digit
    assert.equal(m.shownText(), "9999999990000000");
    assert.equal(registerValue(m), -10_000_000);
  });

  it("shifts only at rest and within range", () => {
    const m = new Machine();
    m.setTheta(100);
    assert.equal(m.setOffset(1), false);
    m.setTheta(0);
    assert.equal(m.setOffset(8), false); // 8 positions (NL183/465 p. 124): the top digit only by a carry
    assert.equal(m.setOffset(7), true);
    assert.equal(m.machinePose().carriageX, -7 * DIGIT_PITCH);
  });
});
