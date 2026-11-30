import assert from "node:assert/strict";
import { describe, it } from "node:test";
import machine from "../../params/machine.json" with { type: "json" };
import { catchAngle, catchLift, m2NodeValues } from "../../js/scene/m2Pose.js";
import { Machine } from "../../js/sim/machine.js";

const CATCH = machine.geometry.m2.frame.v.carriage_runners.catch;

describe("The carriage's detent catch, pulled out by hand before a shift (K. Badur, sheet 7 Pos. 75)", () => {
  it("rests in its pit at a place, and is pulled out whenever the carriage is between places", () => {
    const m = new Machine();
    assert.equal(catchLift(m), 0);
    assert.equal(m2NodeValues(m)["pm.carriage_catch"], 0);
    m.setCarriagePos(0.5);
    assert.equal(catchLift(m), 1, "over the rail's face, between two pits");
    m.setCarriagePos(1);
    assert.equal(catchLift(m), 0);
  });

  it("is pulled forward by pull mm at its pin, about the end of its strip's bow", () => {
    const m = new Machine();
    m.catchLift = 1;
    const a = (catchAngle(m) * Math.PI) / 180;
    assert.ok(Math.abs(CATCH.strip.bow.end * Math.sin(a) - CATCH.pull) < 1e-9);
    assert.ok(CATCH.pull > CATCH.pin.radius, "the pin's rounded end comes clear of the pit");
  });

  it("follows the animator's pull at a place, within 0..1, and Reset lets it go", () => {
    const m = new Machine();
    m.catchLift = 0.4;
    assert.equal(catchLift(m), 0.4);
    m.catchLift = 1.7;
    assert.equal(catchLift(m), 1);
    m.reset();
    assert.equal(catchLift(m), 0);
  });
});
