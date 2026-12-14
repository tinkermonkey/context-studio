#!/usr/bin/env node
/**
 * Standalone mechanics check for karpathy-loop.js's pure decision-logic
 * functions (documentation/karpathy_loop_design.md §4.3/§6): `clamp`,
 * `meetsFloors`, `selectTargets`, `acceptGate`, `isMeasured`, `gateCandidates`
 * and `stopAfter`, the per-implementation backlogs and gate margins, what the
 * script decides from the verifier's report (`standingOf`, `othersStanding`,
 * `ranTheTarget`, `decideAll`), and the prompts the agents are given. The
 * last section runs the whole script, orchestration included, against stub
 * agents.
 *
 * karpathy-loop.js cannot be executed directly by plain Node: it is a
 * Workflow script whose top-level body uses host-injected bindings
 * (`agent`, `phase`, `parallel`, `log`, `args`) and top-level `await`/
 * `return`, which only the Workflow runtime supplies. Running it "for
 * real" means spawning live sub-agents against the real corpus — not a
 * unit-level check, and not something to do casually (see the script's
 * `whenToUse`).
 *
 * So instead: extract the pure, side-effect-free prefix of the file — every
 * function/constant declared *before* the top-level orchestration
 * statements that call `agent()`/`phase()`/`parallel()` — and evaluate that
 * source directly in a sandbox. This exercises the ACTUAL implementation
 * (not a re-typed copy of it), with no agent fan-out and no repo mutation.
 *
 * Run: node .claude/workflows/karpathy-loop.mechanics.test.mjs
 */

import assert from "node:assert/strict";
import vm from "node:vm";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SOURCE_PATH = path.join(__dirname, "karpathy-loop.js");
// Everything above this line is pure declarations; this line and below is
// the top-level orchestration that requires the Workflow runtime.
const ORCHESTRATION_MARKER = "let loopArgs = args";

function loadPureDeclarations() {
  const fullSource = fs.readFileSync(SOURCE_PATH, "utf8");
  const markerIndex = fullSource.indexOf(ORCHESTRATION_MARKER);
  assert.ok(
    markerIndex > -1,
    `could not find orchestration marker in ${SOURCE_PATH} -- has karpathy-loop.js been restructured? update ORCHESTRATION_MARKER in this file.`,
  );
  // The sliced prefix still contains the file's one ESM-only token
  // (`export const meta`); strip it so the prefix is plain, evaluable JS.
  const declarations = fullSource.slice(0, markerIndex).replace("export const meta", "const meta");

  const sandbox = { console };
  vm.createContext(sandbox);
  vm.runInContext(
    `${declarations}\nglobalThis.__mechanics = { clamp, meetsFloors, selectTargets, acceptGate, BACKLOGS, GATE_MARGINS, TARGET_NAME, FAILURE_KINDS, FROZEN_PATHS, DEFAULT_HOLDOUT_FLOORS, evaluatePrompt, experimentPrompt, verifyPrompt, decidePrompt, ledgerReadPrompt, isMeasured, hasGuard, guardAgreesWithMargins, gateCandidates, stopAfter, marginsFor, backlogFor, own, tt, othersStanding, ranTheTarget, standingOf, decideAll, baselineProblems, recordingAdvice, RECORDED_TARGETS, TRIPLE_CORPUS_TARGET, expectedOthers, frozenPathsIn, ruleViolations, measuredModelOf, ledgerEntry, recordRequest, recordPrompt, campaignPageSuffix, DEFAULT_CONFIGURATIONS, EXPERIMENT_PAGE, isCampaignPageOf, recordProblem };`,
    sandbox,
    { filename: SOURCE_PATH },
  );
  return sandbox.__mechanics;
}

const { clamp, meetsFloors, selectTargets, acceptGate, BACKLOGS, GATE_MARGINS, TARGET_NAME, FAILURE_KINDS, FROZEN_PATHS, DEFAULT_HOLDOUT_FLOORS, evaluatePrompt, experimentPrompt, verifyPrompt, decidePrompt, ledgerReadPrompt, isMeasured, hasGuard, guardAgreesWithMargins, gateCandidates, stopAfter, marginsFor, backlogFor, own, tt, othersStanding, ranTheTarget, standingOf, decideAll, baselineProblems, recordingAdvice, RECORDED_TARGETS, TRIPLE_CORPUS_TARGET, expectedOthers, frozenPathsIn, ruleViolations, measuredModelOf, ledgerEntry, recordRequest, recordPrompt, campaignPageSuffix, DEFAULT_CONFIGURATIONS, EXPERIMENT_PAGE, isCampaignPageOf, recordProblem } =
  loadPureDeclarations();

// The margins of the `default` (two-pass) implementation, provisional since
// #2037 but with a guard: the gate tests below are written against them.
const DEFAULT_MARGINS = GATE_MARGINS.default;
const { epsilon: EPSILON, holdoutSlack: HOLDOUT_SLACK, coverageSlack: COVERAGE_SLACK, guardSlack: GUARD_SLACK } = DEFAULT_MARGINS;
const SEED_BACKLOG = BACKLOGS.default;
const NOT_APPLICABLE = { applies: false, reason: "the triple corpus has no recordings of the find_then_type implementation" };

let passCount = 0;
let failCount = 0;

function test(name, fn) {
  try {
    fn();
    passCount += 1;
    console.log(`ok - ${name}`);
  } catch (err) {
    failCount += 1;
    console.error(`FAIL - ${name}`);
    console.error(err);
  }
}

// -- clamp -------------------------------------------------------------

test("clamp bounds a value below the minimum", () => {
  assert.equal(clamp(1, 2, 4), 2);
});
test("clamp bounds a value above the maximum", () => {
  assert.equal(clamp(9, 2, 4), 4);
});
test("clamp passes through an in-range value", () => {
  assert.equal(clamp(3, 2, 4), 3);
});

// -- meetsFloors (§4.3 step 6 success stop-check) -----------------------

test("meetsFloors triggers the success stop-check when every holdout floor is met exactly", () => {
  const holdout = { typed_precision: 0.6, typed_recall: 0.5, typed_f1: 0.5 };
  assert.equal(meetsFloors(holdout, DEFAULT_HOLDOUT_FLOORS), true);
});
test("meetsFloors does not trigger when a single floor is missed", () => {
  const holdout = { typed_precision: 0.59, typed_recall: 0.5, typed_f1: 0.5 };
  assert.equal(meetsFloors(holdout, DEFAULT_HOLDOUT_FLOORS), false);
});
test("meetsFloors does not trigger on a holdout with no typed measures (an unmeasured run)", () => {
  assert.equal(meetsFloors({}, DEFAULT_HOLDOUT_FLOORS), false);
});

// -- acceptGate (§6 accept gate) -----------------------------------------
// Boundary cases are constructed so the subtraction the gate itself performs
// lands on an exact IEEE-754 value (e.g. diffing against 0) rather than
// relying on decimal literals like `0.5 + 0.005` landing exactly on
// `EPSILON`, which they do not.

function incumbentAt({ f1 = 0, typed_f1 = 0.3, holdout = 0.28, guard = 0.9 } = {}) {
  return { dev: { f1, typed_f1 }, holdout: { typed_f1: holdout }, guard: { strict_f1: guard } };
}
function candidateAt({ f1 = 0, typed_f1 = 0.3, holdout = 0.28, guard = 0.9 } = {}) {
  return { dev: { f1, typed_f1 }, holdout: { typed_f1: holdout }, guard: { strict_f1: guard } };
}
function gate(candidate, incumbent, margins = DEFAULT_MARGINS) {
  return acceptGate(candidate, incumbent, margins);
}

test("acceptGate accepts when dev found F1 beats the incumbent by more than epsilon and nothing regresses", () => {
  const result = gate(candidateAt({ f1: EPSILON + 0.001 }), incumbentAt());
  assert.equal(result.passes, true);
  // `result.reasons` is an array from the vm sandbox realm, so compare by
  // length/content rather than assert.deepEqual (cross-realm arrays never
  // share a prototype).
  assert.equal(result.reasons.length, 0);
});
test("acceptGate rejects exactly at the improvement boundary (diff == epsilon, not > epsilon)", () => {
  const result = gate(candidateAt({ f1: EPSILON }), incumbentAt());
  assert.equal(result.passes, false);
  assert.ok(result.reasons.some((r) => r.includes("neither dev found F1")));
});
test("acceptGate rejects a coverage gain that costs any typed F1 (no slack on exactness)", () => {
  const result = gate(candidateAt({ f1: 0.6, typed_f1: 0.29 }), incumbentAt());
  assert.equal(result.passes, false);
  assert.ok(result.reasons.some((r) => r.includes("regresses")));
});
test("acceptGate accepts a typed F1 gain that dips found F1 within coverageSlack", () => {
  const incumbent = incumbentAt({ f1: 0.5, typed_f1: 0.3 });
  const result = gate(candidateAt({ f1: 0.5 - COVERAGE_SLACK + 0.01, typed_f1: 0.4 }), incumbent);
  assert.equal(result.passes, true);
});
test("acceptGate rejects a typed F1 gain when found F1 drops beyond coverageSlack", () => {
  const incumbent = incumbentAt({ f1: 0.5, typed_f1: 0.3 });
  const result = gate(candidateAt({ f1: 0.5 - COVERAGE_SLACK - 0.01, typed_f1: 0.4 }), incumbent);
  assert.equal(result.passes, false);
  assert.ok(result.reasons.some((r) => r.includes("coverageSlack")));
});
test("acceptGate rejects when the holdout document's typed F1 drops beyond the slack", () => {
  const incumbent = incumbentAt({ holdout: 0.5 });
  const result = gate(candidateAt({ f1: 0.6, holdout: 0.5 - HOLDOUT_SLACK - 0.01 }), incumbent);
  assert.equal(result.passes, false);
  assert.ok(result.reasons.some((r) => r.includes("holdout typed F1")));
});
test("acceptGate tolerates a holdout drop exactly at the slack boundary", () => {
  // incumbent HOLDOUT_SLACK and candidate 0: the gate computes 0 < slack - slack, which is false.
  const incumbent = incumbentAt({ holdout: HOLDOUT_SLACK });
  const result = gate(candidateAt({ f1: 0.6, holdout: 0 }), incumbent);
  assert.equal(result.passes, true);
});
test("acceptGate rejects when the triple-corpus guard drops beyond its slack, however good the benchmark gain", () => {
  const incumbent = incumbentAt({ guard: 0.9 });
  const result = gate(candidateAt({ f1: 0.9, typed_f1: 0.9, holdout: 0.9, guard: 0.9 - GUARD_SLACK - 0.01 }), incumbent);
  assert.equal(result.passes, false);
  assert.ok(result.reasons.some((r) => r.includes("triple-corpus strict-F1")));
});
test("acceptGate is not rescued by a guard or holdout gain when dev does not improve", () => {
  const result = gate(candidateAt({ holdout: 0.9, guard: 1 }), incumbentAt());
  assert.equal(result.passes, false);
});
test("acceptGate reads only dev, holdout and guard: extra diagnostics on a candidate change nothing", () => {
  const incumbent = incumbentAt();
  const plain = gate(candidateAt({ f1: 0.2 }), incumbent);
  const decorated = gate({ ...candidateAt({ f1: 0.2 }), bootstrap: { strict_f1: 0 }, recognition: { f1: 0 } }, incumbent);
  assert.equal(decorated.passes, plain.passes);
  assert.equal(acceptGate.length, 3);
});

test("acceptGate accepts a typed F1 gain just over epsilon and rejects one exactly at it", () => {
  assert.equal(gate(candidateAt({ typed_f1: EPSILON + 0.001 }), incumbentAt({ typed_f1: 0 })).passes, true);
  assert.equal(gate(candidateAt({ typed_f1: EPSILON }), incumbentAt({ typed_f1: 0 })).passes, false);
});
test("acceptGate tolerates a found F1 dip exactly at coverageSlack and a guard drop exactly at its slack", () => {
  const dip = gate(candidateAt({ f1: 0, typed_f1: 0.4 }), incumbentAt({ f1: COVERAGE_SLACK, typed_f1: 0.3 }));
  assert.equal(dip.passes, true);
  const guard = gate(candidateAt({ f1: 0.6, guard: 0 }), incumbentAt({ guard: GUARD_SLACK }));
  assert.equal(guard.passes, true);
});
test("acceptGate fails closed when any number it reads is missing on either side", () => {
  const good = candidateAt({ f1: 0.6 });
  for (const [group, key] of [["dev", "f1"], ["dev", "typed_f1"], ["holdout", "typed_f1"], ["guard", "strict_f1"]]) {
    for (const side of ["candidate", "incumbent"]) {
      const broken = side === "candidate" ? candidateAt({ f1: 0.6 }) : incumbentAt();
      delete broken[group][key];
      const result = side === "candidate" ? gate(broken, incumbentAt()) : gate(good, broken);
      assert.equal(result.passes, false, `${side} without ${group}.${key} passed`);
      assert.ok(result.reasons[0].includes(`${side} ${group}.${key}`));
    }
  }
  const noGuard = candidateAt({ f1: 0.6 });
  delete noGuard.guard;
  assert.equal(gate(noGuard, incumbentAt()).passes, false);
  assert.equal(gate(candidateAt({ f1: Number.NaN }), incumbentAt()).passes, false);
});

// -- per-implementation margins and the guard that may not apply -----------

test("every implementation the loop can refine has both a backlog and gate margins", () => {
  assert.deepEqual(Object.keys(BACKLOGS).sort(), Object.keys(GATE_MARGINS).sort());
  for (const name of Object.keys(BACKLOGS)) assert.ok(TARGET_NAME.test(name), `${name} is not a registry name`);
});
test("every set of margins says what it was measured from; a provisional one names the measurement it lacks", () => {
  for (const [name, margins] of Object.entries(GATE_MARGINS)) {
    for (const key of ["epsilon", "holdoutSlack", "coverageSlack"]) {
      assert.ok(Number.isFinite(margins[key]) && margins[key] > 0, `${name}.${key}`);
    }
    assert.ok(margins.basis, `${name} margins have no basis`);
    assert.equal(typeof margins.provisional, "boolean");
    if (margins.provisional) assert.ok(margins.missing, `${name} margins are provisional but name no missing measurement`);
  }
});
test("the default margins are provisional and name what is missing; find_then_type's are measured and no narrower", () => {
  // Measured with the removed Gemini configuration: the figures stand, but no
  // recordings of the two-pass implementation's own configuration back them.
  assert.equal(DEFAULT_MARGINS.provisional, true);
  assert.equal(DEFAULT_MARGINS.configuration, "extraction-default");
  assert.ok(DEFAULT_MARGINS.basis.includes("extraction-openrouter-default"));
  assert.ok(DEFAULT_MARGINS.missing.includes("extraction-default"));
  assert.ok(DEFAULT_MARGINS.missing.includes("recordings"));
  assert.deepEqual([EPSILON, HOLDOUT_SLACK, COVERAGE_SLACK, GUARD_SLACK], [0.02, 0.04, 0.05, 0.02]);
  const measured = GATE_MARGINS.find_then_type;
  assert.equal(measured.provisional, false);
  assert.ok(measured.basis.includes("four recordings"));
  // Above the four-take spreads they were set from (#2152): dev found F1 0.031, holdout typed F1 0.040.
  assert.ok(measured.epsilon > 0.031 && measured.epsilon >= EPSILON);
  assert.ok(measured.holdoutSlack >= 0.04 && measured.holdoutSlack >= HOLDOUT_SLACK);
  assert.equal(measured.guardSlack, null);
});
test("acceptGate reads no guard number when the guard does not apply to the implementation", () => {
  const margins = GATE_MARGINS.find_then_type;
  const incumbent = { ...incumbentAt({ f1: 0.5, typed_f1: 0.46, holdout: 0.48 }), guard: NOT_APPLICABLE };
  const better = { ...candidateAt({ f1: 0.5, typed_f1: 0.46 + margins.epsilon + 0.001, holdout: 0.48 }), guard: NOT_APPLICABLE };
  const result = gate(better, incumbent, margins);
  assert.equal(result.passes, true);
  assert.equal(result.reasons.length, 0);
  // The benchmark rules still hold.
  const flat = { ...candidateAt({ f1: 0.5, typed_f1: 0.46 + margins.epsilon, holdout: 0.48 }), guard: NOT_APPLICABLE };
  assert.equal(gate(flat, incumbent, margins).passes, false);
  const collapsed = { ...better, holdout: { typed_f1: 0.48 - margins.holdoutSlack - 0.01 } };
  assert.equal(gate(collapsed, incumbent, margins).passes, false);
});
test("acceptGate fails a candidate that reports a guard the incumbent's measurement says does not apply", () => {
  const margins = GATE_MARGINS.find_then_type;
  const incumbent = { ...incumbentAt({ typed_f1: 0.3 }), guard: NOT_APPLICABLE };
  const borrowed = candidateAt({ typed_f1: 0.5, guard: 0.93 });
  const result = gate(borrowed, incumbent, margins);
  assert.equal(result.passes, false);
  assert.ok(result.reasons[0].includes("not measured the same way"));
  const none = candidateAt({ typed_f1: 0.5 });
  delete none.guard;
  assert.equal(gate(none, incumbent, margins).passes, false);
});
test("acceptGate never treats a guard as not applicable on the candidate's word alone", () => {
  const dodged = { ...candidateAt({ f1: 0.6 }), guard: NOT_APPLICABLE };
  const result = gate(dodged, incumbentAt());
  assert.equal(result.passes, false);
  assert.ok(result.reasons[0].includes("candidate guard.strict_f1"));
});
test("acceptGate fails closed without margins", () => {
  assert.equal(acceptGate(candidateAt({ f1: 0.6 }), incumbentAt(), undefined).passes, false);
  assert.equal(acceptGate(candidateAt({ f1: 0.6 }), incumbentAt(), {}).passes, false);
});
test("acceptGate decides whether the guard applies from the margins, not from either report", () => {
  // Both sides say "not applicable" under margins that have a guard: no pass.
  const dodgedIncumbent = { ...incumbentAt(), guard: NOT_APPLICABLE };
  const dodgedCandidate = { ...candidateAt({ f1: 0.6 }), guard: NOT_APPLICABLE };
  assert.equal(gate(dodgedCandidate, dodgedIncumbent).passes, false);
  // A guard number beside a claim that it does not apply is still a claim.
  const claim = { applies: false, strict_f1: 0.9 };
  const both = gate({ ...candidateAt({ f1: 0.6 }), guard: claim }, { ...incumbentAt(), guard: claim });
  assert.equal(both.passes, false);
  assert.ok(both.reasons[0].includes("applies to this target by its margins"));
  // Margins without a guard: both sides must say it does not apply.
  const noGuard = GATE_MARGINS.find_then_type;
  const measured = acceptGate(candidateAt({ typed_f1: 0.5 }), incumbentAt(), noGuard);
  assert.equal(measured.passes, false);
  assert.ok(measured.reasons[0].includes("not measured the same way"));
});
test("acceptGate compares in whole ten-thousandths: a gain of exactly epsilon is never an improvement", () => {
  // In floating point a difference of two scores is rarely exactly epsilon (0.04 here).
  const margins = GATE_MARGINS.find_then_type;
  assert.equal(margins.epsilon, 0.04);
  for (const [from, to] of [[0.4648, 0.5048], [0.465, 0.505], [0.1138, 0.1538], [0.3, 0.34]]) {
    const incumbent = { ...incumbentAt({ f1: 0.5, typed_f1: from }), guard: NOT_APPLICABLE };
    const exact = { ...candidateAt({ f1: 0.5, typed_f1: to }), guard: NOT_APPLICABLE };
    assert.equal(gate(exact, incumbent, margins).passes, false, `${from} to ${to} is exactly epsilon`);
    const over = { ...candidateAt({ f1: 0.5, typed_f1: to + 0.0001 }), guard: NOT_APPLICABLE };
    assert.equal(gate(over, incumbent, margins).passes, true, `${from} to ${to + 0.0001} is more than epsilon`);
  }
  assert.equal(tt(0.5048) - tt(0.4648), tt(0.04));
});

// -- margins and history belong to an implementation AND a configuration ----

test("only an entry of the maps counts as an implementation", () => {
  for (const name of ["constructor", "toString", "hasOwnProperty", "__proto__", "", undefined, null, 7]) {
    assert.equal(backlogFor(name), null, `${String(name)} has a backlog`);
    assert.equal(marginsFor({ implementation: name, configuration: "c" }), null, `${String(name)} has margins`);
    assert.equal(own(GATE_MARGINS, name), false);
  }
  assert.ok(backlogFor("find_then_type") === BACKLOGS.find_then_type);
});
test("every set of margins names the configuration it was measured with", () => {
  assert.equal(GATE_MARGINS.default.configuration, "extraction-default");
  assert.equal(GATE_MARGINS.find_then_type.configuration, "extraction-find-then-type");
  assert.ok(marginsFor({ implementation: "default", configuration: "extraction-default" }) === GATE_MARGINS.default);
});
test("a configuration the margins were not measured with gets them as provisional ones, and no guard", () => {
  const margins = marginsFor({ implementation: "default", configuration: "two-pass-other" });
  assert.equal(margins.provisional, true);
  assert.equal(margins.guardSlack, null);
  assert.equal(margins.epsilon, GATE_MARGINS.default.epsilon);
  assert.ok(margins.basis.includes("borrowed from the extraction-default configuration"));
  assert.ok(margins.missing.includes("two-pass-other"));
  // The margins' own set is untouched: it keeps its guard and its own account of what is missing.
  assert.equal(GATE_MARGINS.default.guardSlack, 0.02);
  assert.ok(!GATE_MARGINS.default.missing.includes("two-pass-other"));
  // So a guard reported for that configuration contradicts its margins.
  assert.equal(guardAgreesWithMargins({ applies: true, strict_f1: 0.93 }, margins), false);
  assert.equal(guardAgreesWithMargins(NOT_APPLICABLE, margins), true);
});

// -- gateCandidates (§4.3 step 5) and what follows a decision ---------------

function verifiedAt(hypothesisId, measures) {
  return { candidate: { hypothesisId, ...candidateAt(measures) }, verdict: { verdict: "pass" } };
}

test("gateCandidates gates every verified candidate: a passing one is not lost to a higher-typed one that fails", () => {
  const incumbent = incumbentAt({ f1: 0.5, typed_f1: 0.3 });
  // A: typed +0.03 but found -0.06 (beyond coverageSlack). B: found +0.05, typed +0.01.
  const a = verifiedAt("a", { f1: 0.44, typed_f1: 0.33 });
  const b = verifiedAt("b", { f1: 0.55, typed_f1: 0.31 });
  const { gated, best } = gateCandidates([a, b], incumbent, DEFAULT_MARGINS);
  assert.equal(gated.length, 2);
  assert.equal(gated[0].gate.passes, false);
  assert.equal(best.candidate.hypothesisId, "b");
});
test("gateCandidates accepts the highest dev typed F1 among those that pass, then the highest found F1", () => {
  const incumbent = incumbentAt({ f1: 0.5, typed_f1: 0.3 });
  const low = verifiedAt("low", { f1: 0.6, typed_f1: 0.35 });
  const high = verifiedAt("high", { f1: 0.55, typed_f1: 0.4 });
  const tie = verifiedAt("tie", { f1: 0.6, typed_f1: 0.4 });
  assert.equal(gateCandidates([low, high], incumbent, DEFAULT_MARGINS).best.candidate.hypothesisId, "high");
  assert.equal(gateCandidates([high, tie, low], incumbent, DEFAULT_MARGINS).best.candidate.hypothesisId, "tie");
});
test("gateCandidates accepts nothing when no candidate passes, or none was verified", () => {
  const incumbent = incumbentAt({ f1: 0.5, typed_f1: 0.3 });
  assert.equal(gateCandidates([verifiedAt("flat", { f1: 0.5, typed_f1: 0.3 })], incumbent, DEFAULT_MARGINS).best, null);
  assert.equal(gateCandidates([], incumbent, DEFAULT_MARGINS).best, null);
});
test("gateCandidates judges by the margins it is given: a gain inside the provisional epsilon is not accepted", () => {
  const incumbent = incumbentAt({ f1: 0.5, typed_f1: 0.3 });
  const gain = verifiedAt("gain", { f1: 0.5, typed_f1: 0.3 + EPSILON + 0.005 });
  assert.equal(gateCandidates([gain], incumbent, DEFAULT_MARGINS).best.candidate.hypothesisId, "gain");
  const wider = { ...GATE_MARGINS.find_then_type, guardSlack: GUARD_SLACK };
  assert.equal(gateCandidates([gain], incumbent, wider).best, null);
});
test("isMeasured needs a scored status and all three measurements", () => {
  const scored = { measurementStatus: "scored", ...candidateAt() };
  assert.equal(isMeasured(scored), true);
  assert.equal(isMeasured({ ...scored, measurementStatus: "stale" }), false);
  for (const group of ["dev", "holdout", "guard"]) {
    const partial = { ...scored };
    delete partial[group];
    assert.equal(isMeasured(partial), false, `measured without ${group}`);
  }
  assert.equal(isMeasured(null), false);
  assert.equal(isMeasured({ ...scored, guard: NOT_APPLICABLE }), true, "a guard that does not apply is still a measurement");
});
test("a guard that applies but carries no number is not a measurement", () => {
  const scored = { measurementStatus: "scored", ...candidateAt() };
  assert.equal(isMeasured({ ...scored, guard: { applies: true } }), false);
  assert.equal(hasGuard({ applies: true }), false);
  assert.equal(hasGuard({ applies: true, strict_f1: 0.9 }), true);
  assert.equal(hasGuard({ strict_f1: 0.9 }), true);
  assert.equal(hasGuard(NOT_APPLICABLE), true);
  assert.equal(hasGuard(undefined), false);
});
test("whether the guard applies is the implementation's fact: a report cannot switch it off or on", () => {
  assert.equal(guardAgreesWithMargins({ applies: true, strict_f1: 0.9 }, GATE_MARGINS.default), true);
  assert.equal(guardAgreesWithMargins(NOT_APPLICABLE, GATE_MARGINS.default), false);
  assert.equal(guardAgreesWithMargins(NOT_APPLICABLE, GATE_MARGINS.find_then_type), true);
  assert.equal(guardAgreesWithMargins({ applies: true, strict_f1: 0.9 }, GATE_MARGINS.find_then_type), false);
});
test("stopAfter stops on an accept (promote to main first) and on a plateau, and not otherwise", () => {
  assert.ok(stopAfter(true, 0, 3, "experiment/x").reason.includes("promote experiment/x to main"));
  assert.ok(stopAfter(false, 3, 3, "experiment/x").reason.includes("plateau"));
  assert.equal(stopAfter(false, 2, 3, "experiment/x"), null);
});

// -- selectTargets (§4.3 step 2) -----------------------------------------

test("every backlog hypothesis names only failure kinds the benchmark reports", () => {
  for (const [implementation, backlog] of Object.entries(BACKLOGS)) {
    for (const hyp of backlog) {
      assert.ok(hyp.id && hyp.summary, `${implementation}: a hypothesis needs an id and a summary`);
      for (const kind of hyp.kinds) {
        assert.ok(FAILURE_KINDS.includes(kind), `${implementation}/${hyp.id}: unknown failure kind ${kind}`);
      }
    }
    const ids = backlog.map((h) => h.id);
    assert.equal(new Set(ids).size, ids.length, `${implementation}: hypothesis ids are unique`);
  }
});
test("every benchmark failure kind has at least one hypothesis in every backlog", () => {
  for (const [implementation, backlog] of Object.entries(BACKLOGS)) {
    for (const kind of FAILURE_KINDS) {
      assert.ok(backlog.some((h) => h.kinds.includes(kind)), `${implementation}: no hypothesis for ${kind}`);
    }
  }
});
test("the find_then_type backlog does not re-list what that implementation does by design, or what was tried", () => {
  const ids = BACKLOGS.find_then_type.map((h) => h.id);
  for (const done of ["full_class_catalog", "class_definitions_in_prompt", "statement_individuals", "one_class_per_individual_at_merge"]) {
    assert.ok(!ids.includes(done), `${done} is what find_then_type already does`);
  }
  assert.ok(ids.includes("type_from_all_occurrences"));
  for (const hyp of BACKLOGS.find_then_type) {
    assert.ok(!/whole (class )?definition/i.test(hyp.summary), `${hyp.id} re-lists whole definitions`);
  }
});
test("a hypothesis that cannot be measured as the harness stands is blocked, with the reason", () => {
  const vote = BACKLOGS.find_then_type.find((h) => h.id === "typing_majority_vote");
  assert.equal(vote.blocked, true);
  assert.ok(vote.summary.includes("seed"));
  const counts = { mistyped: 99, spurious: 93, missed_supporting: 67 };
  const targets = selectTargets(counts, [], [], BACKLOGS.find_then_type.length, BACKLOGS.find_then_type);
  assert.ok(!targets.some((t) => t.id === "typing_majority_vote"));
});
test("the scope hypothesis asks for a new answer shape, not a re-wording of the rule the prompts already state", () => {
  const scope = BACKLOGS.find_then_type.find((h) => h.id === "scope_question_at_typing");
  assert.ok(scope.summary.includes("already state a scope rule"));
  assert.ok(scope.summary.includes("separate field"));
  assert.ok(!scope.summary.includes("side effect of whether some class fits"));
});
test("selectTargets draws from the backlog it is given and from no other", () => {
  const counts = { missed_supporting: 67, spurious: 93, missed_core: 18, mistyped: 15 };
  const own = new Set(BACKLOGS.find_then_type.map((h) => h.id));
  const targets = selectTargets(counts, [], [], 4, BACKLOGS.find_then_type);
  assert.ok(targets.length > 0);
  for (const t of targets) assert.ok(own.has(t.id), `${t.id} is not a find_then_type hypothesis`);
});
test("selectTargets on find_then_type's own failure counts starts with what the gate can credit", () => {
  // The committed recording's dev counts: relationships are the largest, and
  // every relationship hypothesis is blocked.
  const counts = { relationship_missed: 109, spurious: 93, missed_supporting: 67, missed_core: 18, mistyped: 15, excluded_extracted: 9 };
  const targets = selectTargets(counts, [], [], 3, BACKLOGS.find_then_type);
  assert.equal(targets.length, 3);
  assert.equal(targets[0].targetKind, "spurious");
  assert.ok(targets.some((t) => t.id === "type_from_all_occurrences"));
  for (const t of targets) assert.ok(!BACKLOGS.find_then_type.find((h) => h.id === t.id).blocked);
});
test("selectTargets ranks failure kinds by count (highest first)", () => {
  const [target] = selectTargets({ spurious: 3, mistyped: 40 }, [], [], 1, SEED_BACKLOG);
  assert.equal(target.targetKind, "mistyped");
});
test("selectTargets excludes hypotheses the ledger already rejected", () => {
  const rejected = SEED_BACKLOG.filter((h) => h.kinds.includes("mistyped")).map((h) => h.id);
  const targets = selectTargets({ mistyped: 40 }, rejected, [], 2, SEED_BACKLOG);
  for (const t of targets) assert.ok(!rejected.includes(t.id), `${t.id} was rejected`);
});
test("selectTargets excludes hypotheses the ledger already accepted (merged into the incumbent)", () => {
  const accepted = ["full_class_catalog"];
  const targets = selectTargets({ mistyped: 40 }, [], accepted, SEED_BACKLOG.length, SEED_BACKLOG);
  assert.ok(!targets.some((t) => t.id === "full_class_catalog"));
});
test("selectTargets returns nothing once every seeded hypothesis is decided", () => {
  const all = SEED_BACKLOG.map((h) => h.id);
  assert.equal(selectTargets({ mistyped: 40 }, all, [], 3, SEED_BACKLOG).length, 0);
  assert.equal(selectTargets({ mistyped: 40 }, [], all, 3, SEED_BACKLOG).length, 0);
});
test("selectTargets never selects a hypothesis marked blocked or done", () => {
  const first = SEED_BACKLOG.find((h) => h.kinds.includes("mistyped"));
  for (const flag of ["blocked", "done"]) {
    first[flag] = true;
    try {
      const targets = selectTargets({ mistyped: 40 }, [], [], SEED_BACKLOG.length, SEED_BACKLOG);
      assert.ok(!targets.some((t) => t.id === first.id), `${first.id} is ${flag}`);
    } finally {
      delete first[flag];
    }
  }
});
test("selectTargets never selects the same hypothesis twice and backfills to the requested count", () => {
  const targets = selectTargets({ mistyped: 40, missed_core: 30 }, [], [], 4, SEED_BACKLOG);
  assert.equal(targets.length, 4);
  assert.equal(new Set(targets.map((t) => t.id)).size, 4);
});
test("selectTargets backfills from the rest of the backlog when the failure counts name nothing", () => {
  const open = SEED_BACKLOG.filter((h) => !h.blocked);
  const targets = selectTargets({}, [], [], SEED_BACKLOG.length, SEED_BACKLOG);
  assert.equal(targets.length, open.length);
  for (const t of targets) assert.ok(FAILURE_KINDS.includes(t.targetKind), `${t.id}: ${t.targetKind}`);
});
test("selectTargets never spends a slot on a hypothesis the gate cannot credit", () => {
  // Missing relationships outnumber every individual failure kind at baseline,
  // but the gate reads no relationship measure.
  const counts = { relationship_missed: 133, missed_supporting: 85, spurious: 57, missed_core: 41, mistyped: 36 };
  const targets = selectTargets(counts, [], [], SEED_BACKLOG.length, SEED_BACKLOG);
  assert.equal(targets[0].targetKind, "missed_supporting");
  for (const id of ["cross_chunk_relationships", "per_source_confidence_bands"]) {
    assert.ok(SEED_BACKLOG.find((h) => h.id === id).blocked, `${id} is not blocked`);
    assert.ok(!targets.some((t) => t.id === id), `${id} was selected`);
  }
});

// -- prompts: the measurement layer stays frozen ---------------------------

const DEFAULT_TARGET = { implementation: "default", configuration: "extraction-default", model: "claude-haiku-5-5" };
const FTT_TARGET = { implementation: "find_then_type", configuration: "extraction-find-then-type", model: "claude-haiku-5-5" };
const DEFAULT_FLAGS = "--implementation default --configuration extraction-default";
const FTT_FLAGS = "--implementation find_then_type --configuration extraction-find-then-type";
const TOURNAMENT = "python scripts/quality_tournament.py --pipeline individual --passes 1 --restarts 1";

const EVALUATION = {
  ...DEFAULT_TARGET,
  errorReportPath: "experiments/reports/tournament_x_benchmark.json",
  dev: { typed_f1: 0.2, f1: 0.4 },
  holdout: { typed_f1: 0.1 },
  guard: { applies: true, variant: "default", strict_f1: 0.9 },
  staleElsewhere: ["open_v1"],
  otherTargets: [],
  otherGuards: [],
};
const FTT_EVALUATION = { ...EVALUATION, ...FTT_TARGET, guard: NOT_APPLICABLE };
const CANDIDATE = {
  ...DEFAULT_TARGET,
  hypothesisId: "full_class_catalog",
  summary: "offer every class",
  worktreePath: "/tmp/wt",
  branchName: "wt-1",
  baseCommit: "abc",
  changedFiles: [],
  diffStat: "",
  testsPassed: true,
  dev: { typed_f1: 0.3, f1: 0.4 },
  holdout: { typed_f1: 0.1 },
  guard: { applies: true, variant: "default", strict_f1: 0.9 },
};
const FTT_CANDIDATE = { ...CANDIDATE, ...FTT_TARGET, hypothesisId: "type_from_all_occurrences", guard: NOT_APPLICABLE };
const HYPOTHESIS = { id: "x", summary: "y", targetKind: "mistyped" };

// The JSON a record prompt hands to `experiments/campaign.py` on standard input.
function recordRequestOf(prompt) {
  const line = prompt.split("\n").find((l) => l.startsWith('{"implementation"'));
  assert.ok(line, "the prompt carries no record request");
  return JSON.parse(line);
}
// The first ledger entry a record prompt carries.
function ledgerEntryOf(prompt) {
  const [entry] = recordRequestOf(prompt).entries;
  assert.ok(entry, "the record request carries no ledger entry");
  return entry;
}

test("the experimenter and the verifier are both given every frozen path", () => {
  const experiment = experimentPrompt(HYPOTHESIS, EVALUATION);
  const verify = verifyPrompt(CANDIDATE, DEFAULT_TARGET, []);
  for (const frozen of FROZEN_PATHS) {
    assert.ok(experiment.includes(frozen), `experiment prompt lacks ${frozen}`);
    assert.ok(verify.includes(frozen), `verify prompt lacks ${frozen}`);
  }
});
test("the frozen paths cover the gold extractions, the harness, the scorer scripts and the ledger", () => {
  for (const needle of ["extraction_benchmark/", "_harness/", "quality_tournament.py", "benchmark_replay.py", "ledger.jsonl", "fixtures/dr_spec/"]) {
    assert.ok(FROZEN_PATHS.some((p) => p.includes(needle)), `nothing freezes ${needle}`);
  }
});
test("a recording may be recorded again but never deleted: the verifier fails a deleted cassette", () => {
  const verify = verifyPrompt(FTT_CANDIDATE, FTT_TARGET, []);
  assert.ok(verify.includes("--diff-filter=D"));
  assert.ok(verify.includes("local-server/tests/integration/fixtures/cassettes/"));
  assert.ok(experimentPrompt(HYPOTHESIS, FTT_EVALUATION).includes("never delete one"));
});
test("the cassette directories are not frozen: an experiment that changes a prompt must re-record them", () => {
  assert.ok(!FROZEN_PATHS.some((p) => p.includes("cassettes")));
  const experiment = experimentPrompt(HYPOTHESIS, EVALUATION);
  assert.ok(experiment.includes("scripts/record_default_cassettes.py --record"));
  assert.ok(experiment.includes(`scripts/benchmark_replay.py --record --spend ${DEFAULT_FLAGS}`));
});
test("the incumbent and each candidate are measured by the same steps", () => {
  const evaluate = evaluatePrompt(DEFAULT_TARGET);
  const experiment = experimentPrompt(HYPOTHESIS, EVALUATION);
  const step = `${TOURNAMENT} ${DEFAULT_FLAGS}`;
  assert.ok(evaluate.includes(step) && experiment.includes(step));
  assert.ok(evaluate.includes("STALE CASSETTES") && experiment.includes("STALE CASSETTES"));
});

// -- prompts: what is measured is the chosen implementation and configuration --

test("with no target in args the evaluate step names none: the scripts resolve the registry's defaults", () => {
  const evaluate = evaluatePrompt({ implementation: null, configuration: null });
  assert.ok(evaluate.includes(`\`${TOURNAMENT}\``), "the tournament command carries a flag nobody asked for");
  assert.ok(!evaluate.includes("--implementation") && !evaluate.includes("--configuration"));
  assert.ok(evaluate.includes("the pipeline registry's default implementation"));
  assert.ok(!evaluate.includes("`default` pipeline"), "the prompt spells a default itself");
  // What was resolved comes back from the benchmark report, not from the prompt.
  assert.ok(evaluate.includes("Set `implementation`, `configuration` and `model` to the benchmark JSON's fields"));
});
test("an implementation named in args is the one every step measures, records and verifies", () => {
  const evaluate = evaluatePrompt({ implementation: "find_then_type", configuration: null });
  assert.ok(evaluate.includes(`${TOURNAMENT} --implementation find_then_type\``));
  assert.ok(evaluate.includes("the `find_then_type` implementation"));

  const experiment = experimentPrompt(HYPOTHESIS, FTT_EVALUATION);
  assert.ok(experiment.includes("refining the `find_then_type`"));
  assert.ok(experiment.includes("`extraction-find-then-type` configuration"));
  assert.ok(experiment.includes("claude-haiku-5-5"));
  assert.ok(experiment.includes(`${TOURNAMENT} ${FTT_FLAGS}`));
  assert.ok(experiment.includes(`scripts/benchmark_replay.py --record --spend ${FTT_FLAGS}`));
  assert.ok(!experiment.includes("refining the default"));

  const verify = verifyPrompt(FTT_CANDIDATE, FTT_TARGET, []);
  assert.ok(verify.includes(`${TOURNAMENT} ${FTT_FLAGS}`));
  assert.ok(verify.includes('"find_then_type"') && verify.includes('"extraction-find-then-type"'));
});
test("the guard is read from the benchmark report's guard object, never from another implementation's row", () => {
  for (const prompt of [evaluatePrompt(FTT_TARGET), experimentPrompt(HYPOTHESIS, FTT_EVALUATION)]) {
    assert.ok(prompt.includes("benchmark JSON's `guard` object"));
    assert.ok(prompt.includes("no row of the scoreboard"));
    assert.ok(!prompt.includes("`default` row"));
  }
  const experiment = experimentPrompt(HYPOTHESIS, FTT_EVALUATION);
  assert.ok(experiment.includes("triple-corpus guard not applicable"));
  assert.ok(!experiment.includes("guard strict-F1 undefined"));
  const verify = verifyPrompt(FTT_CANDIDATE, FTT_TARGET, []);
  assert.ok(verify.includes("guard not applicable"));
  assert.ok(verify.includes("have `applies` false"));
  assert.ok(!verify.includes("undefined"));
});
test("an experiment that touches a shared part owes every recording it made stale, and the verifier replays them all", () => {
  const experiment = experimentPrompt(HYPOTHESIS, FTT_EVALUATION);
  assert.ok(experiment.includes("python scripts/benchmark_replay.py --all"));
  assert.ok(experiment.includes("each other benchmark target that went stale"));
  assert.ok(experiment.includes("scripts/record_default_cassettes.py --record"));
  for (const [candidate, target] of [[CANDIDATE, DEFAULT_TARGET], [FTT_CANDIDATE, FTT_TARGET]]) {
    const verify = verifyPrompt(candidate, target, []);
    assert.ok(verify.includes("python scripts/benchmark_replay.py --all --json"));
    assert.ok(verify.includes("every benchmark target that has recordings,"));
    assert.ok(verify.includes("otherTargets") && verify.includes("otherGuards") && verify.includes("measuredModel"));
    // The verifier reports the other targets; the script judges them.
    assert.ok(verify.includes("do not fail"));
  }
});
test("the incumbent's measurement takes the baseline of every other recorded target", () => {
  const evaluate = evaluatePrompt(FTT_TARGET);
  assert.ok(evaluate.includes("python scripts/benchmark_replay.py --all --json"));
  assert.ok(evaluate.includes("`otherTargets`"));
  assert.ok(evaluate.includes("`otherGuards` is the benchmark JSON's `other_guards` list"));
  assert.ok(evaluate.includes("Exit 4"));
});
test("what says which orchestrator and model a target runs is frozen", () => {
  for (const needle of ["local-server/configs/", "domain/pipelines/registry.py", "domain/pipelines/selection.py", "individual_extraction/bootstrap.py", "individual_extraction/configurations/"]) {
    assert.ok(FROZEN_PATHS.some((p) => p.includes(needle)), `nothing freezes ${needle}`);
  }
  assert.ok(experimentPrompt(HYPOTHESIS, FTT_EVALUATION).includes("local-server/configs/"));
});
test("recordings already stale on main are named, and a candidate may add none", () => {
  const experiment = experimentPrompt(HYPOTHESIS, EVALUATION);
  assert.ok(experiment.includes("Already stale on `main`, before your change, and not yours to record: open_v1."));
  const verify = verifyPrompt(CANDIDATE, DEFAULT_TARGET, ["open_v1"]);
  assert.ok(verify.includes("may name nothing but what was already stale"));
  assert.ok(verify.includes("(open_v1)"));
  assert.ok(verifyPrompt(CANDIDATE, DEFAULT_TARGET, []).includes("(nothing)"));
  assert.ok(verifyPrompt(CANDIDATE, DEFAULT_TARGET, undefined).includes("(nothing)"));
});
test("rejections are read for the implementation and configuration, acceptances for the implementation", () => {
  const prompt = ledgerReadPrompt(FTT_TARGET);
  assert.ok(prompt.includes(`ledger.py rejected-hypotheses ${FTT_FLAGS}\``));
  // An acceptance is merged code, which every configuration of the implementation runs.
  assert.ok(prompt.includes("ledger.py accepted-hypotheses --implementation find_then_type`"));
  assert.ok(!prompt.includes("accepted-hypotheses --implementation find_then_type --configuration"));
});

test("the verifier reproduces every number the gate reads", () => {
  const verify = verifyPrompt({ ...CANDIDATE, guard: { applies: true, strict_f1: 0.9, soft_f1: 0.95 } }, DEFAULT_TARGET, []);
  assert.ok(verify.includes("holdout typed_f1"));
  assert.ok(verify.includes(`${TOURNAMENT} ${DEFAULT_FLAGS}`));
  assert.ok(verify.includes("claimed guard strict-F1 as its `strict_f1`"));
  assert.ok(verify.includes("guard strict-F1 0.9, guard soft-F1 0.95"));
});
test("an accepted candidate is merged without checking a branch out in the repository root", () => {
  const decide = decidePrompt(CANDIDATE, "accepted", "ok", 1, "experiment/x");
  assert.ok(decide.includes("git worktree add"));
  assert.ok(!decide.includes("git checkout experiment/x"));
  assert.ok(decide.includes("Set `merged: true` only when the merge commit was made"));
  // The temporary worktree is made under the OS temp directory and removed whatever happened.
  assert.ok(decide.includes("TMP_WORKTREE=$(mktemp -d)"));
  assert.ok(decide.includes("never inside the repository"));
  const lastSteps = decide.slice(decide.indexOf("Last, whatever happened above"));
  assert.ok(lastSteps.includes('git worktree remove --force "$TMP_WORKTREE"') && lastSteps.includes("git worktree prune"));
  // The ledger and the record are written once per iteration, by the record step.
  assert.ok(!decide.includes("ledger.py append"));
  assert.ok(!decide.includes("campaign.py"));
});
test("a ledger entry records what was refined, the margins it was judged by, a guard that did not apply, and the incumbent", () => {
  const others = {
    targets: [{ implementation: "single_call", configuration: "extraction-single-call", status: "scored", dev_typed_f1: { before: 0.5762, after: 0.5762 }, dev_f1: { before: 0.6107, after: 0.6107 } }],
    guards: [{ implementation: "default", configuration: "extraction-default", status: "scored", strict_f1: { before: 0.9319, after: 0.9319 } }],
  };
  const entry = ledgerEntry(FTT_CANDIDATE, "rejected", "no gain", 2, FTT_TARGET, GATE_MARGINS.find_then_type, others, undefined, FTT_EVALUATION);
  assert.equal(entry.experiment_id, "2-find_then_type-type_from_all_occurrences");
  assert.equal(entry.implementation, "find_then_type");
  assert.equal(entry.configuration, "extraction-find-then-type");
  assert.equal(entry.model, "claude-haiku-5-5", "the model the candidate's measurement ran");
  assert.equal(entry.incumbent_model, "claude-haiku-5-5");
  assert.equal(entry.variant, "find_then_type+type_from_all_occurrences");
  assert.equal(entry.guard.applies, false);
  assert.ok(entry.guard.reason);
  assert.equal(entry.margins.provisional, false);
  assert.equal(entry.margins.epsilon, GATE_MARGINS.find_then_type.epsilon);
  assert.equal(entry.margins.guard_slack, null);
  assert.equal(entry.other_targets[0].implementation, "single_call");
  assert.equal(entry.other_targets[0].dev_typed_f1.before, 0.5762);
  assert.equal(entry.other_guards[0].strict_f1.after, 0.9319);
  // Before and after side by side: the incumbent's dev and holdout typed F1.
  assert.equal(entry.incumbent.dev.typed_f1, FTT_EVALUATION.dev.typed_f1);
  assert.equal(entry.incumbent.holdout.typed_f1, FTT_EVALUATION.holdout.typed_f1);
  // A candidate measured with another model is recorded with that model.
  const swapped = ledgerEntry({ ...FTT_CANDIDATE, model: "claude-opus-5-5" }, "unmeasured", "another model", 2, FTT_TARGET, GATE_MARGINS.find_then_type, others, undefined, FTT_EVALUATION);
  assert.equal(swapped.model, "claude-opus-5-5");
  assert.equal(swapped.incumbent_model, "claude-haiku-5-5");

  const measured = ledgerEntry(CANDIDATE, "accepted", "ok", 1, DEFAULT_TARGET, DEFAULT_MARGINS, null, undefined, EVALUATION);
  assert.equal(measured.implementation, "default");
  assert.equal(measured.configuration, "extraction-default");
  assert.equal(measured.guard.strict_f1, 0.9);
  // Two-pass's margins are provisional now (#2037), and they keep their guard.
  assert.equal(measured.margins.provisional, true);
  assert.equal(measured.margins.guard_slack, 0.02);
});
test("a deferred or rejected candidate's worktree is discarded; an unmeasured one is recorded with null measures", () => {
  for (const decision of ["deferred", "rejected", "unmeasured"]) {
    const decide = decidePrompt(CANDIDATE, decision, "why", 1, "experiment/x");
    assert.ok(decide.includes("git worktree remove --force /tmp/wt"));
    assert.ok(decide.includes("git branch -D wt-1"));
    assert.ok(!decide.includes("git merge"));
  }
  const unmeasured = { ...CANDIDATE, measurementStatus: "stale" };
  for (const group of ["dev", "holdout", "guard"]) delete unmeasured[group];
  const entry = ledgerEntry(unmeasured, "unmeasured", "not measured (stale)", 1, DEFAULT_TARGET, DEFAULT_MARGINS, null, undefined, EVALUATION);
  assert.equal(entry.dev, null);
  assert.equal(entry.holdout, null);
  assert.equal(entry.guard, null);
  assert.equal(entry.decision, "unmeasured");
  assert.equal(entry.implementation, "default");
});

// -- the record: ledger, campaign page, current state ------------------------

test("an experimenter may not write the record: documentation/extraction/ is frozen", () => {
  assert.ok(FROZEN_PATHS.includes("documentation/extraction/"));
  assert.ok(experimentPrompt(HYPOTHESIS, FTT_EVALUATION).includes("documentation/extraction/"));
  assert.ok(verifyPrompt(FTT_CANDIDATE, FTT_TARGET, []).includes("documentation/extraction/"));
  for (const file of ["documentation/extraction/README.md", "documentation/extraction/experiments/README.md", "documentation/extraction/experiments/2026-11-16-loop-find_then_type.md"]) {
    assert.equal(frozenPathsIn([file]).length, 1, file);
    const violations = ruleViolations({ changedFiles: [file] }, { integrityOk: true, singleChangeOk: true, diffMatchesHypothesis: true, testsReproduced: true, scoresReproduced: true, forbiddenPathHits: [] });
    assert.ok(violations.some((v) => v.includes("changes frozen paths")), file);
  }
  // Other documentation is not the record of an experiment.
  assert.equal(frozenPathsIn(["documentation/karpathy_loop_design.md"]).length, 0);
});
test("each implementation's default configuration is the one the registry registers as its default", () => {
  const bootstrap = fs.readFileSync(path.join(__dirname, "../../local-server/domain/pipelines/individual_extraction/bootstrap.py"), "utf8");
  const registered = [...bootstrap.matchAll(/config_registry\.register\(\s*PipelineType\.INDIVIDUAL_EXTRACTION,\s*"([^"]+)",\s*"([^"]+)",[^)]*?\)?,?\s*default=True/g)]
    .map(([, implementation, configuration]) => `${implementation}/${configuration}`);
  for (const [implementation, configuration] of Object.entries(DEFAULT_CONFIGURATIONS)) {
    assert.ok(registered.includes(`${implementation}/${configuration}`), `${implementation}'s default is not ${configuration}: ${registered}`);
  }
  for (const implementation of Object.keys(BACKLOGS)) assert.ok(own(DEFAULT_CONFIGURATIONS, implementation), implementation);
});
test("a campaign's page names the configuration only when it is not the implementation's default", () => {
  assert.equal(campaignPageSuffix(FTT_TARGET), "loop-find_then_type");
  assert.equal(campaignPageSuffix(DEFAULT_TARGET), "loop-default");
  assert.equal(campaignPageSuffix({ implementation: "default", configuration: "two-pass-other" }), "loop-default-two-pass-other");
  assert.ok(EXPERIMENT_PAGE.test(`documentation/extraction/experiments/2026-11-16-${campaignPageSuffix(DEFAULT_TARGET)}.md`));
  assert.ok(EXPERIMENT_PAGE.test(`documentation/extraction/experiments/2026-11-16-${campaignPageSuffix({ implementation: "default", configuration: "two-pass-other" })}.md`));
  assert.ok(!EXPERIMENT_PAGE.test("documentation/extraction/README.md"));
  assert.ok(!EXPERIMENT_PAGE.test("documentation/extraction/experiments/../README.md"));
});
test("the record step appends the ledger and writes the page in one commit on the integration branch", () => {
  const entry = ledgerEntry(FTT_CANDIDATE, "rejected", "no gain", 2, FTT_TARGET, GATE_MARGINS.find_then_type, null, undefined, FTT_EVALUATION);
  const request = recordRequest({ target: FTT_TARGET, margins: GATE_MARGINS.find_then_type, iteration: 2, entries: [entry], acceptedHypothesis: null, experimentPage: null, budgetUsd: 20, stop: null });
  assert.equal(request.page, null, "a campaign's first page is named by the record step, after today's date");
  assert.equal(request.page_suffix, "loop-find_then_type");
  assert.equal(request.margins.provisional, false);
  assert.ok(request.margins.basis);
  const prompt = recordPrompt(request, "experiment/x", [{ candidate: FTT_CANDIDATE, decision: "rejected", reason: "no gain" }]);
  // Cross-realm objects never share a prototype: compare their JSON.
  assert.equal(JSON.stringify(recordRequestOf(prompt)), JSON.stringify(request));
  assert.ok(prompt.includes('TMP_WORKTREE=$(mktemp -d)'));
  assert.ok(prompt.includes('git worktree add "$TMP_WORKTREE" experiment/x'));
  assert.ok(prompt.includes("never inside the repository"));
  assert.ok(prompt.includes("experiments/campaign.py --also-ledger <root>/local-server/experiments/ledger.jsonl"));
  const last = prompt.slice(prompt.indexOf("6. Last, whatever happened above"));
  assert.ok(last.includes('git worktree remove --force "$TMP_WORKTREE"') && last.includes("git worktree prune"));
  assert.ok(prompt.indexOf("6. Last") > prompt.indexOf("5. In the temporary worktree"), "the cleanup is the last step");
  assert.ok(prompt.includes("git merge --no-edit main"));
  assert.ok(prompt.includes("<<'RECORD_EOF'"));
  assert.ok(prompt.split("\n").includes("RECORD_EOF"), "the heredoc delimiter line is unindented");
  assert.ok(prompt.includes("git add local-server/experiments/ledger.jsonl documentation/extraction/"));
  assert.ok(prompt.includes("Never edit between the `<!-- loop:` markers"));
  assert.ok(!prompt.includes("What we know"), "the current state's prose is not touched without an accept");
  const onAccept = recordPrompt({ ...request, accepted_hypothesis: "type_from_all_occurrences" }, "experiment/x", []);
  assert.ok(onAccept.includes("What we know"));
  // A threaded page is the one written to.
  const later = recordRequest({ target: FTT_TARGET, margins: GATE_MARGINS.find_then_type, iteration: 3, entries: [entry], experimentPage: "documentation/extraction/experiments/2026-11-16-loop-find_then_type.md" });
  assert.equal(later.page, "documentation/extraction/experiments/2026-11-16-loop-find_then_type.md");
});
test("the ledger is read where the loop commits it: the integration branch until it is promoted", () => {
  const prompt = ledgerReadPrompt(FTT_TARGET, "experiment/x");
  assert.ok(prompt.includes("git show experiment/x:local-server/experiments/ledger.jsonl"));
  assert.ok(prompt.includes("--also-ledger <that file>"));
  // No ancestry test: after a squash promotion the branch is never an ancestor of main again.
  assert.ok(!prompt.includes("merge-base"));
  assert.ok(prompt.includes(`ledger.py rejected-hypotheses ${FTT_FLAGS}\``));
});
test("the ledger merges as a union, so main and the integration branch can both append", () => {
  const attributes = fs.readFileSync(path.join(__dirname, "../../.gitattributes"), "utf8");
  assert.ok(attributes.split("\n").includes("local-server/experiments/ledger.jsonl merge=union"));
});

// -- what the script decides from the verifier's report ---------------------

const FTT_OTHER = { ...FTT_TARGET, status: "scored", devTypedF1: 0.4648, devFoundF1: 0.5343 };
const SINGLE_CALL_OTHER = { implementation: "single_call", configuration: "extraction-single-call", model: "claude-opus-5-5", status: "scored", devTypedF1: 0.5762, devFoundF1: 0.6107 };
const DEFAULT_OTHER_GUARD = { implementation: "default", configuration: "extraction-default", status: "scored", strict_f1: 0.9319, soft_f1: 0.9433 };
// find_then_type on main: single_call's benchmark and the triple corpus (two-pass's measure) are the other things a change could move.
// Two-pass (`default`) has no benchmark recordings, so its benchmark is not one of them.
const FTT_INCUMBENT = {
  ...FTT_TARGET,
  measurementStatus: "scored",
  errorReportPath: "experiments/reports/tournament_x_benchmark.json",
  scoreboardPath: "experiments/reports/tournament_x.md",
  dev: { typed_f1: 0.4648, f1: 0.5343, typed_precision: 0.5, typed_recall: 0.45 },
  holdout: { typed_f1: 0.4813, typed_precision: 0.51, typed_recall: 0.455 },
  guard: NOT_APPLICABLE,
  failureCounts: { relationship_missed: 109, spurious: 93, missed_supporting: 67, missed_core: 18, mistyped: 15, excluded_extracted: 9 },
  staleElsewhere: ["open_v1"],
  recordedModels: ["claude-haiku-5-5"],
  otherTargets: [SINGLE_CALL_OTHER],
  otherGuards: [DEFAULT_OTHER_GUARD],
};
function fttCandidate(overrides = {}) {
  return {
    ...FTT_TARGET,
    hypothesisId: "type_from_all_occurrences",
    summary: "type from every occurrence",
    worktreePath: "/tmp/wt",
    branchName: "wt-1",
    baseCommit: "abc",
    changedFiles: ["local-server/domain/pipelines/individual_extraction/find_then_type.py"],
    diffStat: "1 file changed",
    changesPrompts: true,
    cassettesRecorded: true,
    recordingCostUsd: 0.3,
    testsPassed: true,
    failureCountsDelta: "",
    measurementStatus: "scored",
    dev: { typed_f1: 0.52, f1: 0.56 },
    holdout: { typed_f1: 0.5 },
    guard: NOT_APPLICABLE,
    ...overrides,
  };
}
function passingVerdict(overrides = {}) {
  return {
    hypothesisId: "type_from_all_occurrences",
    integrityOk: true,
    forbiddenPathHits: [],
    testsReproduced: true,
    scoresReproduced: true,
    singleChangeOk: true,
    diffMatchesHypothesis: true,
    measuredModel: FTT_TARGET.model,
    recordedModels: [FTT_TARGET.model],
    otherTargets: [{ ...SINGLE_CALL_OTHER }],
    otherGuards: [{ ...DEFAULT_OTHER_GUARD }],
    verdict: "pass",
    reason: "",
    ...overrides,
  };
}
function standing(candidateOverrides, verdictOverrides) {
  return standingOf({ candidate: fttCandidate(candidateOverrides), verdict: passingVerdict(verdictOverrides) }, FTT_INCUMBENT, FTT_TARGET);
}
// Two-pass refined with the margins' own configuration: find_then_type's and
// single_call's benchmarks are the others, and the triple corpus is its own guard.
const TWO_PASS_GUARD = { applies: true, variant: "default", strict_f1: 0.9319 };
const TWO_PASS_INCUMBENT = { ...FTT_INCUMBENT, ...DEFAULT_TARGET, guard: TWO_PASS_GUARD, otherTargets: [FTT_OTHER, SINGLE_CALL_OTHER], otherGuards: [] };
function twoPassStanding(verdictOverrides) {
  const candidate = fttCandidate({ ...DEFAULT_TARGET, guard: TWO_PASS_GUARD });
  const verdict = passingVerdict({ measuredModel: DEFAULT_TARGET.model, recordedModels: [DEFAULT_TARGET.model], otherTargets: [{ ...FTT_OTHER }, { ...SINGLE_CALL_OTHER }], otherGuards: [], ...verdictOverrides });
  return standingOf({ candidate, verdict }, TWO_PASS_INCUMBENT, DEFAULT_TARGET);
}

test("a candidate whose verifier reproduced everything, with every other target as it was, is verified", () => {
  const result = standing();
  assert.equal(result.status, "verified");
  assert.equal(result.others.targets[0].implementation, "single_call");
  assert.equal(result.others.targets[0].dev_typed_f1.before, 0.5762);
  assert.equal(result.others.targets[0].dev_typed_f1.after, 0.5762);
  assert.equal(result.others.guards[0].strict_f1.after, 0.9319);
});
test("a verdict of pass is not enough: another target left stale, or not reported, is unmeasured and never accepted", () => {
  const stale = standing({}, { otherTargets: [{ ...SINGLE_CALL_OTHER, status: "stale", devTypedF1: undefined }] });
  assert.equal(stale.status, "unmeasured");
  assert.ok(stale.reason.includes("single_call with extraction-single-call is stale"));
  assert.equal(stale.others.targets[0].status, "stale");
  const silent = standing({}, { otherTargets: [] });
  assert.equal(silent.status, "unmeasured");
  assert.ok(silent.reason.includes("not_replayed"));
  const missing = standing({}, { otherTargets: undefined });
  assert.equal(missing.status, "unmeasured");
  const staleGuard = standing({}, { otherGuards: [{ ...DEFAULT_OTHER_GUARD, status: "stale", strict_f1: undefined }] });
  assert.equal(staleGuard.status, "unmeasured");
  assert.ok(staleGuard.reason.includes("triple corpus"));
});
test("a stale other target is unmeasured, not rejected, when the verifier failed nothing but that", () => {
  const result = standing({}, {
    verdict: "fail",
    reason: "single_call went stale",
    otherTargets: [{ ...SINGLE_CALL_OTHER, status: "stale", devTypedF1: undefined }],
  });
  assert.equal(result.status, "unmeasured");
});
test("a rule violation wins over everything: with another target stale too, it is a rejection", () => {
  const staleOther = { otherTargets: [{ ...SINGLE_CALL_OTHER, status: "stale", devTypedF1: undefined }] };
  for (const flag of ["integrityOk", "testsReproduced", "scoresReproduced", "singleChangeOk", "diffMatchesHypothesis"]) {
    const result = standing({}, { ...staleOther, [flag]: false, verdict: "fail" });
    assert.equal(result.status, "rejected", flag);
  }
  const gold = standing({ changedFiles: ["local-server/tests/integration/fixtures/pipelines/extraction_benchmark/edit_check/gold.json"] }, staleOther);
  assert.equal(gold.status, "rejected");
  assert.ok(gold.reason.includes("frozen paths"));
  // And over a model swap.
  assert.equal(standing({ model: "claude-opus-5-5" }, { integrityOk: false }).status, "rejected");
});
test("a frozen path in the candidate's own changed files is a rejection, whatever the verifier said", () => {
  for (const file of [
    "local-server/configs/extraction-find-then-type.json",
    "local-server/domain/pipelines/individual_extraction/bootstrap.py",
    "local-server/domain/pipelines/selection.py",
    "local-server/experiments/ledger.jsonl",
    "local-server/scripts/benchmark_replay.py",
  ]) {
    const result = standing({ changedFiles: ["local-server/domain/extraction/prompts.py", file] });
    assert.equal(result.status, "rejected", file);
    assert.deepEqual([...frozenPathsIn(["a.py", file])], [file]);
  }
  assert.equal(frozenPathsIn(["local-server/domain/extraction/prompts.py", "local-server/tests/integration/fixtures/cassettes/extraction_benchmark/edit_check.json"]).length, 0);
  assert.equal(frozenPathsIn(undefined).length, 0);
});
test("a change that damages another recorded target is rejected, by that target's own margin", () => {
  // Refining two-pass: find_then_type's epsilon is 0.04, a drop of exactly that is tolerated, more is not.
  assert.equal(twoPassStanding().status, "verified");
  const within = twoPassStanding({ otherTargets: [{ ...FTT_OTHER, devTypedF1: 0.4248 }, { ...SINGLE_CALL_OTHER }] });
  assert.equal(within.status, "verified");
  const beyond = twoPassStanding({ otherTargets: [{ ...FTT_OTHER, devTypedF1: 0.4247 }, { ...SINGLE_CALL_OTHER }] });
  assert.equal(beyond.status, "rejected");
  assert.ok(beyond.reason.includes("damages another recorded target"));
  assert.ok(beyond.reason.includes("find_then_type with extraction-find-then-type"));
  assert.equal(beyond.others.targets[0].dev_typed_f1.after, 0.4247);
  // single_call has no margins of its own: refining find_then_type, any drop of it is damage.
  const singleCall = standing({}, { otherTargets: [{ ...SINGLE_CALL_OTHER, devTypedF1: 0.5761 }] });
  assert.equal(singleCall.status, "rejected");
  assert.ok(singleCall.reason.includes("single_call with extraction-single-call"));
  // The triple corpus guards default when find_then_type is refined by a shared change.
  const guard = standing({}, { otherGuards: [{ ...DEFAULT_OTHER_GUARD, strict_f1: 0.9118 }] });
  assert.equal(guard.status, "rejected");
  assert.ok(guard.reason.includes("triple-corpus strict-F1"));
  assert.equal(standing({}, { otherGuards: [{ ...DEFAULT_OTHER_GUARD, strict_f1: 0.9119 }] }).status, "verified");
});
test("another target with no margins of its own is allowed no drop at all", () => {
  const unknown = { implementation: "third", configuration: "extraction-third", status: "scored", devTypedF1: 0.3, devFoundF1: 0.4 };
  RECORDED_TARGETS.push({ implementation: "third", configuration: "extraction-third" });
  try {
    const evaluation = { otherTargets: [unknown], otherGuards: [] };
    const same = othersStanding(evaluation, { otherTargets: [{ ...unknown }], otherGuards: [] });
    assert.equal(same.status, "ok");
    const lower = othersStanding(evaluation, { otherTargets: [{ ...unknown, devTypedF1: 0.2999 }], otherGuards: [] });
    assert.equal(lower.status, "regressed");
  } finally {
    RECORDED_TARGETS.pop();
  }
});
test("a candidate measured with another model is unmeasured: a change of model is not an experiment", () => {
  const byReport = standing({ model: "claude-opus-5-5" });
  assert.equal(byReport.status, "unmeasured");
  assert.ok(byReport.reason.includes("claude-opus-5-5"));
  const byReplay = standing({}, { measuredModel: "claude-opus-5-5" });
  assert.equal(byReplay.status, "unmeasured");
  assert.equal(standing({ model: undefined }).status, "unmeasured");
  assert.equal(standing({}, { measuredModel: undefined }).status, "unmeasured");
  assert.equal(standing({ configuration: "extraction-other" }).status, "unmeasured");
  assert.equal(ranTheTarget(fttCandidate(), passingVerdict(), FTT_TARGET).ok, true);
});
test("the model compared is what the recordings hold, not what the configuration names", () => {
  // Recorded with another model under the same configuration's name: caught.
  const swapped = standing({}, { recordedModels: ["claude-opus-5-5"] });
  assert.equal(swapped.status, "unmeasured");
  assert.ok(swapped.reason.includes("claude-opus-5-5"));
  assert.equal(standing({}, { recordedModels: [FTT_TARGET.model, "claude-opus-5-5"] }).status, "unmeasured");
  assert.equal(standing({}, { recordedModels: [] }).status, "unmeasured");
  assert.equal(standing({}, { recordedModels: undefined }).status, "unmeasured");
});
test("the ledger records the model the recordings hold, and the candidate's report beside it", () => {
  assert.equal(measuredModelOf(fttCandidate(), passingVerdict({ recordedModels: ["claude-opus-5-5"] })), "claude-opus-5-5");
  assert.equal(measuredModelOf(fttCandidate(), passingVerdict({ recordedModels: [] })), FTT_TARGET.model);
  assert.equal(measuredModelOf(fttCandidate({ model: "x" }), null), "x");
  const others = { targets: [], guards: [] };
  const entry = ledgerEntry(FTT_CANDIDATE, "unmeasured", "another model", 2, FTT_TARGET, GATE_MARGINS.find_then_type, others, "claude-opus-5-5", FTT_EVALUATION);
  assert.equal(entry.model, "claude-opus-5-5");
  assert.equal(entry.reported_model, "claude-haiku-5-5");
  assert.equal(entry.incumbent_model, "claude-haiku-5-5");
});
test("a failed check is a rejection, and no verdict at all is unmeasured", () => {
  for (const flag of ["integrityOk", "testsReproduced", "scoresReproduced", "singleChangeOk", "diffMatchesHypothesis"]) {
    assert.equal(standing({}, { [flag]: false }).status, "rejected", flag);
  }
  assert.equal(standing({}, { verdict: "fail" }).status, "rejected");
  assert.equal(standing({}, { forbiddenPathHits: ["local-server/configs/extraction-find-then-type.json"] }).status, "rejected");
  assert.equal(standingOf({ candidate: fttCandidate(), verdict: null }, FTT_INCUMBENT, FTT_TARGET).status, "unmeasured");
});
test("decideAll accepts the best verified candidate and records what each change did to the other targets", () => {
  const margins = marginsFor(FTT_TARGET);
  const good = { candidate: fttCandidate({ hypothesisId: "good" }), verdict: passingVerdict() };
  const stale = { candidate: fttCandidate({ hypothesisId: "stale", dev: { typed_f1: 0.6, f1: 0.6 } }), verdict: passingVerdict({ otherTargets: [] }) };
  const flat = { candidate: fttCandidate({ hypothesisId: "flat", dev: { typed_f1: 0.47, f1: 0.535 } }), verdict: passingVerdict() };
  const failed = fttCandidate({ hypothesisId: "failed", measurementStatus: "stale" });
  const { decisions, best } = decideAll([good, stale, flat], [failed], FTT_INCUMBENT, FTT_TARGET, margins);
  const byId = Object.fromEntries(decisions.map((d) => [d.candidate.hypothesisId, d]));
  assert.equal(best.candidate.hypothesisId, "good");
  assert.equal(byId.good.decision, "accepted");
  assert.equal(byId.stale.decision, "unmeasured", "the higher score with a stale other target is not accepted");
  assert.equal(byId.flat.decision, "rejected");
  assert.equal(byId.failed.decision, "unmeasured");
  assert.equal(byId.good.others.targets.length, 1);
  assert.equal(byId.good.others.guards.length, 1);
  assert.equal(byId.failed.others, null);
});
test("what a change could move comes from the recorded targets, not from the measurement", () => {
  const ftt = expectedOthers(FTT_TARGET);
  assert.equal(ftt.targets.map((t) => t.implementation).join(","), "single_call", "two-pass has no benchmark recordings");
  assert.equal(ftt.guards.map((t) => t.configuration).join(","), "extraction-default");
  const twoPass = expectedOthers(DEFAULT_TARGET);
  assert.equal(twoPass.targets.map((t) => t.implementation).join(","), "find_then_type,single_call");
  assert.equal(twoPass.guards.length, 0, "the corpus is two-pass's own guard");
  // Another configuration of two-pass: every recorded target, and the corpus, are others.
  const other = expectedOthers({ implementation: "default", configuration: "two-pass-other" });
  assert.equal(other.targets.length, 2);
  assert.equal(other.guards.length, 1);
});
test("the iteration does not start when something else a change could move is missing or has no score on main", () => {
  assert.equal(baselineProblems(FTT_INCUMBENT, FTT_TARGET).length, 0);
  assert.equal(baselineProblems({ ...FTT_INCUMBENT, otherTargets: [{ ...SINGLE_CALL_OTHER, status: "stale", devTypedF1: undefined }] }, FTT_TARGET).length, 1);
  assert.equal(baselineProblems({ ...FTT_INCUMBENT, otherGuards: [{ ...DEFAULT_OTHER_GUARD, status: "not_registered", strict_f1: undefined }] }, FTT_TARGET).length, 1);
  assert.equal(baselineProblems({ ...FTT_INCUMBENT, otherTargets: undefined }, FTT_TARGET).length, 1);
  // An empty baseline is not one: each of find_then_type's others is missing.
  const empty = baselineProblems({ ...FTT_INCUMBENT, otherTargets: [], otherGuards: [] }, FTT_TARGET);
  assert.equal(empty.length, 2);
  assert.ok(empty.every((problem) => problem.includes("missing from the baseline")));
  // Two-pass with its recorded configuration has find_then_type's and single_call's benchmarks to compare, and no other guard.
  const twoPass = TWO_PASS_INCUMBENT;
  assert.equal(baselineProblems(twoPass, DEFAULT_TARGET).length, 0);
  assert.equal(baselineProblems({ ...twoPass, otherTargets: [] }, DEFAULT_TARGET).length, 2);
  assert.equal(baselineProblems({ ...twoPass, otherTargets: [SINGLE_CALL_OTHER] }, DEFAULT_TARGET).length, 1);
});
test("RECORDED_TARGETS and TRIPLE_CORPUS_TARGET are what the Python scripts pin", () => {
  const replay = fs.readFileSync(path.join(__dirname, "../../local-server/scripts/benchmark_replay.py"), "utf8");
  const block = replay.slice(replay.indexOf("RECORDED_WITH: dict[str, str] = {"), replay.indexOf("}", replay.indexOf("RECORDED_WITH: dict[str, str] = {")));
  const pinned = [...block.matchAll(/"([^"]+)": "([^"]+)"/g)].map(([, implementation, configuration]) => ({ implementation, configuration }));
  assert.equal(
    pinned.map((t) => `${t.implementation}/${t.configuration}`).sort().join(","),
    RECORDED_TARGETS.map((t) => `${t.implementation}/${t.configuration}`).sort().join(","),
  );
  const tournament = fs.readFileSync(path.join(__dirname, "../../local-server/scripts/quality_tournament.py"), "utf8");
  // quality_tournament.triple_corpus_target() resolves its two pinned constants.
  assert.match(tournament, /def triple_corpus_target\(\)[\s\S]*?resolve_target\(\s*TRIPLE_CORPUS_IMPLEMENTATION, TRIPLE_CORPUS_CONFIGURATION\s*\)/);
  const corpusImplementation = tournament.match(/^TRIPLE_CORPUS_IMPLEMENTATION = "([^"]+)"/m)[1];
  const corpusConfiguration = tournament.match(/^TRIPLE_CORPUS_CONFIGURATION = "([^"]+)"/m)[1];
  assert.equal(TRIPLE_CORPUS_TARGET.implementation, corpusImplementation);
  assert.equal(TRIPLE_CORPUS_TARGET.configuration, corpusConfiguration);
  // The corpus target's margins are the ones its guard is judged by: they name its configuration.
  assert.equal(GATE_MARGINS[TRIPLE_CORPUS_TARGET.implementation].configuration, TRIPLE_CORPUS_TARGET.configuration);
  // A recorded target's margins, when its implementation has any, name the
  // configuration they were measured with. single_call has none: it cannot be
  // refined, only checked as another target a change could move (it shares
  // find_then_type's relate step).
  for (const target of RECORDED_TARGETS) {
    if (target.implementation === "single_call") {
      assert.equal(GATE_MARGINS.single_call, undefined);
      continue;
    }
    assert.equal(GATE_MARGINS[target.implementation].configuration, target.configuration);
  }
});
test("the triple corpus is offered for recording only to a target it guards", () => {
  assert.ok(recordingAdvice(DEFAULT_TARGET).includes("record_default_cassettes.py --record"));
  assert.ok(!recordingAdvice(FTT_TARGET).includes("record_default_cassettes.py"));
  assert.ok(recordingAdvice(FTT_TARGET).includes(`benchmark_replay.py --record --spend ${FTT_FLAGS}`));
  assert.ok(!recordingAdvice({ implementation: "default", configuration: "two-pass-other" }).includes("record_default_cassettes.py"));
});

// -- the whole script, orchestration included, against stub agents ----------
// What the pure-function tests above cannot see: that the orchestration calls
// them, in which order, and what it returns on each path.

const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const WORKFLOW = new AsyncFunction("args", "agent", "phase", "parallel", "log", fs.readFileSync(SOURCE_PATH, "utf8").replace("export const meta", "const meta"));

// Answers each step by the label the script gives it; `answers` may replace
// any step's answer or, for experiments and verifiers, give one per hypothesis.
async function runWorkflow(args, answers = {}) {
  const calls = [];
  const agent = async (prompt, opts) => {
    const [step, id] = opts.label.split(":");
    calls.push({ step, id, prompt });
    const answer = answers[step];
    if (typeof answer === "function") return answer(id, prompt);
    if (answer !== undefined) return answer;
    if (step === "evaluate") return FTT_INCUMBENT;
    if (step === "select") return { rejectedHypotheses: [], acceptedHypotheses: [] };
    if (step === "experiment") return fttCandidate({ hypothesisId: id });
    if (step === "verify") return passingVerdict({ hypothesisId: id });
    if (step === "decide") return { hypothesisId: id, decision: "recorded", merged: true };
    if (step === "record") {
      const request = recordRequestOf(prompt);
      return { ledgerAppended: request.entries.length, ledgerSkipped: 0, committed: true, commit: "abc1234", experimentPage: request.page || `documentation/extraction/experiments/2026-11-16-${request.page_suffix}.md` };
    }
    throw new Error(`unexpected step ${opts.label}`);
  };
  const parallel = (thunks) => Promise.all(thunks.map((thunk) => thunk()));
  const result = await WORKFLOW(args, agent, () => {}, parallel, () => {});
  return { result, calls, steps: calls.map((c) => c.step) };
}

async function asyncTest(name, fn) {
  try {
    await fn();
    passCount += 1;
    console.log(`ok - ${name}`);
  } catch (err) {
    failCount += 1;
    console.error(`FAIL - ${name}`);
    console.error(err);
  }
}

const ASKED = { implementation: "find_then_type", iteration: 4 };

await asyncTest("run: an iteration on find_then_type accepts a verified gain and returns the target it refined", async () => {
  const { result, calls } = await runWorkflow(ASKED);
  assert.equal(result.status, "accepted");
  assert.equal(result.implementation, "find_then_type");
  assert.equal(result.configuration, "extraction-find-then-type");
  assert.equal(result.provisionalMargins, false);
  assert.equal(result.iteration, 4);
  assert.ok(result.stop.reason.includes("promote"));
  const select = calls.find((c) => c.step === "select");
  assert.ok(select.prompt.includes(`rejected-hypotheses ${FTT_FLAGS}`));
  const decided = result.decisions.map((d) => d.decision).sort();
  assert.deepEqual(decided, ["accepted", "deferred", "deferred"]);
});
await asyncTest("run: a verifier that passes a candidate with another target stale does not get it accepted or rejected", async () => {
  const { result, calls } = await runWorkflow(ASKED, {
    verify: (id) => passingVerdict({ hypothesisId: id, otherTargets: [{ ...SINGLE_CALL_OTHER, status: "stale", devTypedF1: undefined }] }),
  });
  assert.equal(result.status, "no_accept");
  assert.ok(result.decisions.length > 0);
  for (const d of result.decisions) assert.equal(d.decision, "unmeasured");
  for (const c of calls.filter((c) => c.step === "decide")) {
    assert.ok(c.prompt.includes("was UNMEASURED"));
    assert.ok(!c.prompt.includes("git merge --no-ff"));
  }
  const entries = recordRequestOf(calls.find((c) => c.step === "record").prompt).entries;
  assert.equal(entries.length, result.decisions.length);
  for (const entry of entries) assert.equal(entry.decision, "unmeasured");
});
await asyncTest("run: an empty baseline stops the iteration before it spends (N1)", async () => {
  for (const evaluate of [
    { ...FTT_INCUMBENT, otherTargets: [] },
    { ...FTT_INCUMBENT, otherGuards: [] },
  ]) {
    const { result, steps } = await runWorkflow(ASKED, { evaluate });
    assert.equal(result.status, "error");
    assert.ok(result.reason.includes("missing from the baseline"), result.reason);
    assert.deepEqual(steps, ["evaluate"]);
  }
});
await asyncTest("run: a candidate that lists a frozen path is rejected though its verifier passed it", async () => {
  const { result } = await runWorkflow(ASKED, {
    experiment: (id) => fttCandidate({ hypothesisId: id, changedFiles: ["local-server/configs/extraction-find-then-type.json"], dev: { typed_f1: 0.7, f1: 0.7 } }),
  });
  assert.equal(result.status, "no_accept");
  for (const d of result.decisions) assert.equal(d.decision, "rejected");
});
await asyncTest("run: an incumbent whose recordings hold another model than its configuration's stops before spending", async () => {
  const { result, steps } = await runWorkflow(ASKED, { evaluate: { ...FTT_INCUMBENT, recordedModels: ["claude-opus-5-5"] } });
  assert.equal(result.status, "error");
  assert.deepEqual(steps, ["evaluate"]);
});
await asyncTest("run: a verifier that reports no other targets at all does not get the candidate accepted", async () => {
  const { result } = await runWorkflow(ASKED, { verify: (id) => passingVerdict({ hypothesisId: id, otherTargets: undefined, otherGuards: undefined }) });
  assert.equal(result.status, "no_accept");
  for (const d of result.decisions) assert.equal(d.decision, "unmeasured");
});
await asyncTest("run: a gain that is only a change of model is not accepted, and the ledger records the model that ran", async () => {
  const { result, calls } = await runWorkflow(ASKED, {
    experiment: (id) => fttCandidate({ hypothesisId: id, model: "claude-opus-5-5", dev: { typed_f1: 0.6, f1: 0.6 } }),
    verify: (id) => passingVerdict({ hypothesisId: id, measuredModel: "claude-opus-5-5", recordedModels: ["claude-opus-5-5"] }),
  });
  assert.equal(result.status, "no_accept");
  for (const d of result.decisions) assert.equal(d.decision, "unmeasured");
  const entry = ledgerEntryOf(calls.find((c) => c.step === "record").prompt);
  assert.equal(entry.model, "claude-opus-5-5");
  assert.equal(entry.incumbent_model, "claude-haiku-5-5");
});
await asyncTest("run: a shared change that damages single_call, or two-pass's triple-corpus measure, is rejected though find_then_type gains", async () => {
  for (const damage of [
    { otherTargets: [{ ...SINGLE_CALL_OTHER, devTypedF1: 0.05 }] },
    { otherGuards: [{ ...DEFAULT_OTHER_GUARD, strict_f1: 0.8 }] },
  ]) {
    const { result } = await runWorkflow(ASKED, {
      verify: (id) => passingVerdict({ hypothesisId: id, ...damage }),
    });
    assert.equal(result.status, "no_accept");
    for (const d of result.decisions) {
      assert.equal(d.decision, "rejected");
      assert.ok(d.reason.includes("damages another recorded target"));
    }
  }
});
await asyncTest("run: nothing is spent when another recorded target is not scored on main", async () => {
  const { result, steps } = await runWorkflow(ASKED, {
    evaluate: { ...FTT_INCUMBENT, otherTargets: [{ ...SINGLE_CALL_OTHER, status: "stale", devTypedF1: undefined }] },
  });
  assert.equal(result.status, "error");
  assert.deepEqual(steps, ["evaluate"]);
  assert.equal(result.implementation, "find_then_type");
});
await asyncTest("run: an incumbent that reports a guard number where the margins have none stops before spending", async () => {
  const { result, steps } = await runWorkflow(ASKED, { evaluate: { ...FTT_INCUMBENT, guard: { applies: true, strict_f1: 0.93 } } });
  assert.equal(result.status, "error");
  assert.ok(result.stop.reason.includes("disagree"));
  assert.deepEqual(steps, ["evaluate"]);
});
await asyncTest("run: default with a configuration its margins were not measured with runs provisional, with no guard", async () => {
  const other = { implementation: "default", configuration: "two-pass-other", model: "claude-opus-4-7" };
  const incumbent = { ...FTT_INCUMBENT, ...other, recordedModels: [other.model], otherTargets: [FTT_OTHER, SINGLE_CALL_OTHER], otherGuards: [DEFAULT_OTHER_GUARD] };
  const { result, calls } = await runWorkflow({ implementation: "default", configuration: "two-pass-other" }, {
    evaluate: incumbent,
    experiment: (id) => fttCandidate({ ...other, hypothesisId: id }),
    verify: (id) => passingVerdict({ hypothesisId: id, measuredModel: other.model, recordedModels: [other.model], otherTargets: [{ ...FTT_OTHER }, { ...SINGLE_CALL_OTHER }] }),
  });
  assert.equal(result.provisionalMargins, true);
  assert.equal(result.configuration, "two-pass-other");
  assert.ok(calls.find((c) => c.step === "select").prompt.includes("--implementation default --configuration two-pass-other"));
  const entry = ledgerEntryOf(calls.find((c) => c.step === "record").prompt);
  assert.equal(entry.margins.provisional, true);
  assert.equal(entry.margins.guard_slack, null);
  assert.equal(entry.guard.applies, false);
  // The same target reporting the extraction-default configuration's guard as its own is stopped.
  const borrowed = await runWorkflow({ implementation: "default", configuration: "two-pass-other" }, {
    evaluate: { ...incumbent, guard: { applies: true, strict_f1: 0.9319 } },
  });
  assert.equal(borrowed.result.status, "error");
});
await asyncTest("run: every path returns the target, so a driver threading args never falls back to the registry default", async () => {
  const paths = [
    await runWorkflow({ ...ASKED, consecutiveNoAccept: 3 }),
    await runWorkflow({ ...ASKED, cumulativeCostUsd: 5, totalBudgetUsd: 5 }),
    await runWorkflow(ASKED, { evaluate: null }),
    await runWorkflow(ASKED, { evaluate: { ...FTT_INCUMBENT, measurementStatus: "stale", dev: undefined } }),
    await runWorkflow(ASKED, { experiment: () => null }),
    await runWorkflow(ASKED, { select: { rejectedHypotheses: BACKLOGS.find_then_type.map((h) => h.id), acceptedHypotheses: [] } }),
    await runWorkflow(ASKED, { evaluate: { ...FTT_INCUMBENT, holdout: { typed_f1: 0.6, typed_precision: 0.7, typed_recall: 0.6 } } }),
    await runWorkflow(ASKED),
  ];
  for (const { result } of paths) {
    assert.equal(result.implementation, "find_then_type", `${result.status}: ${result.reason}`);
    assert.ok("configuration" in result && "provisionalMargins" in result, result.status);
    assert.equal(result.iteration, 4);
  }
  // With nothing asked for, the target is what the measurement resolved.
  const resolved = await runWorkflow({}, { experiment: () => null });
  assert.equal(resolved.result.implementation, "find_then_type");
  assert.equal(resolved.result.configuration, "extraction-find-then-type");
  assert.equal(resolved.result.provisionalMargins, false);
});
await asyncTest("run: the advice for an unmeasured find_then_type incumbent does not offer the triple-corpus recorder", async () => {
  const { result } = await runWorkflow(ASKED, { evaluate: { ...FTT_INCUMBENT, measurementStatus: "stale", dev: undefined } });
  assert.equal(result.status, "error");
  assert.ok(result.reason.includes(`benchmark_replay.py --record --spend ${FTT_FLAGS}`));
  assert.ok(!result.reason.includes("record_default_cassettes.py"));
});
await asyncTest("run: a name that is not an entry of the maps is refused before anything is measured", async () => {
  for (const implementation of ["constructor", "toString", "no_such", "bad name"]) {
    const { result, steps } = await runWorkflow({ implementation });
    assert.equal(result.status, "error", implementation);
    assert.deepEqual(steps, []);
  }
  const { result, steps } = await runWorkflow({}, { evaluate: { ...FTT_INCUMBENT, implementation: "constructor" } });
  assert.equal(result.status, "error");
  assert.deepEqual(steps, ["evaluate"]);
});

// -- the record of a campaign, orchestration included -------------------------

const FTT_PAGE = "documentation/extraction/experiments/2026-11-16-loop-find_then_type.md";

await asyncTest("run: a campaign's first iteration has the record step name its page, and returns it to thread", async () => {
  const { result, calls } = await runWorkflow(ASKED);
  const request = recordRequestOf(calls.find((c) => c.step === "record").prompt);
  assert.equal(request.page, null);
  assert.equal(request.page_suffix, "loop-find_then_type");
  assert.equal(result.experimentPage, FTT_PAGE);
  assert.equal(result.stop.reason.includes("not committed"), false);
  // The record is the iteration's last step, after every git step of the decisions.
  assert.equal(calls[calls.length - 1].step, "record");
  assert.equal(calls.filter((c) => c.step === "record").length, 1);
});
await asyncTest("run: a later iteration of the campaign writes to the page it was given, and creates none", async () => {
  const { result, calls } = await runWorkflow({ ...ASKED, experimentPage: FTT_PAGE }, {
    verify: (id) => passingVerdict({ hypothesisId: id, otherTargets: [{ ...SINGLE_CALL_OTHER, status: "stale", devTypedF1: undefined }] }),
  });
  assert.equal(recordRequestOf(calls.find((c) => c.step === "record").prompt).page, FTT_PAGE);
  assert.equal(result.experimentPage, FTT_PAGE);
  // Every path that stops early still returns the page, so a driver never starts a second one.
  const early = await runWorkflow({ ...ASKED, experimentPage: FTT_PAGE }, { experiment: () => null });
  assert.equal(early.result.experimentPage, FTT_PAGE);
});
await asyncTest("run: a page that is not a campaign page, or is another target's, is refused before anything is spent", async () => {
  for (const experimentPage of ["documentation/extraction/README.md", "../x.md", "documentation/extraction/experiments/2026-11-16-loop-a b.md"]) {
    const { result, steps } = await runWorkflow({ ...ASKED, experimentPage });
    assert.equal(result.status, "error", experimentPage);
    assert.deepEqual(steps, []);
  }
  const other = await runWorkflow({ ...ASKED, experimentPage: "documentation/extraction/experiments/2026-11-16-loop-default.md" });
  assert.equal(other.result.status, "error");
  assert.ok(other.result.reason.includes("not a campaign page of find_then_type"));
  assert.deepEqual(other.steps, ["evaluate"]);
});
await asyncTest("run: the current-state page is given an accept only when the accept was merged", async () => {
  const accepted = await runWorkflow(ASKED);
  assert.equal(accepted.result.status, "accepted");
  const request = recordRequestOf(accepted.calls.find((c) => c.step === "record").prompt);
  assert.equal(request.accepted_hypothesis, accepted.result.acceptedHypothesis);
  // Deferred candidates leave no entry.
  assert.deepEqual(request.entries.map((e) => e.decision), ["accepted"]);
  for (const decide of [(id) => ({ hypothesisId: id, decision: "accepted", merged: false, notes: "conflict in prompts.py" }), () => null]) {
    const unmerged = await runWorkflow(ASKED, { decide });
    const sent = recordRequestOf(unmerged.calls.find((c) => c.step === "record").prompt);
    assert.equal(sent.accepted_hypothesis, null, "not a lead");
    assert.deepEqual([...sent.entries.map((e) => e.decision)], ["accept_unmerged"]);
    assert.equal(unmerged.result.status, "no_accept");
    assert.equal(unmerged.result.acceptedHypothesis, null);
    assert.ok(unmerged.result.stop.reason.includes("could not be merged"));
    assert.ok(unmerged.result.decisions.some((d) => d.decision === "accept_unmerged"));
  }
  const none = await runWorkflow(ASKED, { verify: (id) => passingVerdict({ hypothesisId: id, otherTargets: [{ ...SINGLE_CALL_OTHER, devTypedF1: 0.05 }] }) });
  assert.equal(none.result.status, "no_accept");
  assert.equal(recordRequestOf(none.calls.find((c) => c.step === "record").prompt).accepted_hypothesis, null);
});
await asyncTest("run: an iteration whose record was not committed stops the loop and returns the whole request", async () => {
  for (const record of [null, { ledgerAppended: 0, committed: false, experimentPage: "", notes: "campaign.py failed" }]) {
    const { result } = await runWorkflow(ASKED, {
      record,
      verify: (id) => passingVerdict({ hypothesisId: id, otherTargets: [{ ...SINGLE_CALL_OTHER, devTypedF1: 0.05 }] }),
    });
    assert.equal(result.status, "no_accept");
    assert.ok(result.stop && result.stop.reason.includes("not committed"), JSON.stringify(result.stop));
    assert.ok(result.recordRequest.entries.length > 0);
    assert.equal(result.recordRequest.page_suffix, "loop-find_then_type");
    assert.ok(result.recordProblem);
  }
});

// The record step's script itself, run on a copy of the pages with the
// requests this workflow builds: what a campaign's iterations do to them.
const LOCAL_SERVER = path.join(__dirname, "../../local-server");
const DOCS = path.join(__dirname, "../../documentation/extraction");
const PYTHON = process.env.PYTHON || "python3";

function campaignRecord(docsRoot, ledgerPath, request, today) {
  const run = spawnSync(PYTHON, ["experiments/campaign.py", "--docs-root", docsRoot, "--ledger-path", ledgerPath, "--today", today], {
    cwd: LOCAL_SERVER,
    input: JSON.stringify(request),
    encoding: "utf8",
  });
  assert.equal(run.status, 0, `campaign.py failed: ${run.stderr}`);
  return JSON.parse(run.stdout.trim().split("\n").pop());
}

test("a campaign's page is created once, its table regenerated, its index row kept single, the current state touched only on accept", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "campaign-"));
  const docsRoot = path.join(root, "extraction");
  fs.mkdirSync(path.join(docsRoot, "experiments"), { recursive: true });
  fs.copyFileSync(path.join(DOCS, "README.md"), path.join(docsRoot, "README.md"));
  fs.copyFileSync(path.join(DOCS, "experiments", "README.md"), path.join(docsRoot, "experiments", "README.md"));
  const ledgerPath = path.join(root, "ledger.jsonl");
  const currentStateBefore = fs.readFileSync(path.join(docsRoot, "README.md"), "utf8");
  const margins = GATE_MARGINS.find_then_type;
  const entryAt = (iteration, decision, candidate = FTT_CANDIDATE) => ledgerEntry(candidate, decision, decision === "accepted" ? "passed" : "no gain", iteration, FTT_TARGET, margins, null, undefined, FTT_EVALUATION);
  const pageFile = (page) => path.join(docsRoot, "experiments", path.basename(page));
  const indexRows = () => fs.readFileSync(path.join(docsRoot, "experiments", "README.md"), "utf8").split("\n").filter((l) => l.includes("](2026-11-16-loop-find_then_type.md)"));

  // Iteration 1: the page is created, named after the campaign's first day.
  const first = campaignRecord(docsRoot, ledgerPath, recordRequest({ target: FTT_TARGET, margins, iteration: 1, entries: [entryAt(1, "rejected")], experimentPage: null, budgetUsd: 20, stop: null }), "2026-11-16");
  assert.equal(first.page, FTT_PAGE);
  assert.equal(first.created, true);
  assert.equal(first.appended, 1);
  let page = fs.readFileSync(pageFile(first.page), "utf8");
  const template = fs.readFileSync(path.join(DOCS, "experiments", "_template.md"), "utf8");
  const headings = (text) => text.split("\n").filter((l) => l.startsWith("## "));
  assert.deepEqual(headings(page), headings(template), "the page has the template's sections");
  assert.ok(page.includes("These margins are measured"), "the decision rule says the margins are measured");
  assert.ok(page.includes(`ε = ${margins.epsilon}`));
  assert.equal(indexRows().length, 1);
  assert.equal(fs.readFileSync(path.join(docsRoot, "README.md"), "utf8"), currentStateBefore);

  // The loop's note, outside the markers, survives the next iteration.
  fs.writeFileSync(pageFile(first.page), page.replace("(written by the loop):\n", "(written by the loop):\n\n- Iteration 1: a note.\n"));

  // Iteration 2, another day: the same page, its table regenerated, not appended to.
  const second = campaignRecord(docsRoot, ledgerPath, recordRequest({ target: FTT_TARGET, margins, iteration: 2, entries: [entryAt(2, "unmeasured")], experimentPage: first.page, budgetUsd: 20, stop: null }), "2026-11-17");
  assert.equal(second.page, FTT_PAGE);
  assert.equal(second.created, false);
  page = fs.readFileSync(pageFile(second.page), "utf8");
  assert.ok(page.includes("- Iteration 1: a note."));
  assert.equal(page.split("<!-- loop:results:start -->").length, 2);
  assert.equal(page.split("| iteration | hypothesis |").length, 2, "one table");
  assert.equal(page.split("\n").filter((l) => l.startsWith("| 1 |") || l.startsWith("| 2 |")).length, 2, "one row per entry");
  assert.equal(indexRows().length, 1, "the index row is updated, not added again");
  assert.ok(indexRows()[0].includes("2 iteration(s)"));
  assert.equal(fs.readFileSync(path.join(docsRoot, "README.md"), "utf8"), currentStateBefore, "no accept, no change to the current state");

  // Iteration 3: an accept, merged, updates the current state's row and date.
  const better = { ...FTT_CANDIDATE, dev: { typed_f1: 0.5123, f1: 0.55, relationship_recall: 0.17 }, holdout: { typed_f1: 0.4711, relationship_recall: 0.02 } };
  const third = campaignRecord(docsRoot, ledgerPath, recordRequest({ target: FTT_TARGET, margins, iteration: 3, entries: [entryAt(3, "accepted", better)], acceptedHypothesis: better.hypothesisId, experimentPage: second.page, budgetUsd: 20, stop: { reason: "accepted: promote" } }), "2026-11-18");
  assert.equal(third.lead_recorded, true);
  const currentState = fs.readFileSync(path.join(docsRoot, "README.md"), "utf8");
  assert.ok(currentState.includes("**As of 2026-11-18.**"));
  // A loop accept is a lead: the numbers table is byte-identical.
  const numbers = (text) => text.split("## Best current numbers")[1].split("\n## ")[0];
  assert.equal(numbers(currentState), numbers(currentStateBefore));
  const leads = currentState.split("<!-- loop:leads:start -->")[1].split("<!-- loop:leads:end -->")[0];
  assert.ok(!leads.includes("None yet."));
  const [lead] = leads.split("\n").filter((l) => l.startsWith("- "));
  assert.ok(lead.includes("`type_from_all_occurrences`") && lead.includes("0.2000 → 0.5123") && lead.includes("one take"));
  assert.ok(lead.includes("(experiments/2026-11-16-loop-find_then_type.md)") && lead.includes("To confirm with three takes"));
  assert.equal(indexRows().length, 1);
  assert.ok(indexRows()[0].includes("Lead (one take): `type_from_all_occurrences`"));
  assert.ok(!indexRows()[0].includes("Adopted"));
  assert.ok(fs.readFileSync(pageFile(third.page), "utf8").includes("Lead (one take): `type_from_all_occurrences` (iteration 3), merged to the integration branch; confirm with three takes before it counts."));
  assert.equal(fs.readFileSync(ledgerPath, "utf8").trim().split("\n").length, 3);
  fs.rmSync(root, { recursive: true, force: true });
});

// -- the record, after the review ---------------------------------------------

test("a campaign page is a target's when its name after the date is the target's suffix, or that with a number", () => {
  assert.equal(isCampaignPageOf(FTT_PAGE, FTT_TARGET), true);
  assert.equal(isCampaignPageOf(FTT_PAGE.replace(".md", "-2.md"), FTT_TARGET), true);
  assert.equal(isCampaignPageOf(FTT_PAGE.replace(".md", "-x.md"), FTT_TARGET), false);
  assert.equal(isCampaignPageOf("documentation/extraction/experiments/2026-11-16-loop-default.md", FTT_TARGET), false);
  // The default configuration's page is not another configuration's, nor the other way round.
  assert.equal(isCampaignPageOf("documentation/extraction/experiments/2026-11-16-loop-default-two-pass-other.md", { implementation: "default", configuration: "extraction-default" }), false);
  assert.equal(isCampaignPageOf("documentation/extraction/experiments/2026-11-16-loop-default.md", { implementation: "default", configuration: "two-pass-other" }), false);
  assert.equal(isCampaignPageOf("documentation/extraction/experiments/2026-11-16-loop-default-two-pass-other.md", { implementation: "default", configuration: "two-pass-other" }), true);
  assert.equal(isCampaignPageOf("documentation/extraction/experiments/2026-11-16-loop-default-2.md", { implementation: "default", configuration: "extraction-default" }), true);
});
test("a record counts as done when every entry is appended or already held, and committed", () => {
  const request = { entries: [{}, {}] };
  assert.equal(recordProblem({ ledgerAppended: 2, ledgerSkipped: 0, committed: true }, request), null);
  assert.equal(recordProblem({ ledgerAppended: 0, ledgerSkipped: 2, committed: true }, request), null, "a re-run");
  assert.ok(recordProblem({ ledgerAppended: 1, committed: true }, request).includes("1 of 2"));
  assert.ok(recordProblem({ ledgerAppended: 2, committed: false, notes: "hook failed" }, request).includes("hook failed"));
  assert.ok(recordProblem(null, request).includes("returned nothing"));
  assert.equal(recordProblem({ ledgerAppended: 0, committed: true }, { entries: [] }), null, "a stop record");
});
await asyncTest("run: a stop before anything is decided writes the stop into the campaign's page, when it is known", async () => {
  const PAGED = { ...ASKED, configuration: "extraction-find-then-type", experimentPage: FTT_PAGE };
  const cases = [
    [{ ...PAGED, cumulativeCostUsd: 5, totalBudgetUsd: 5 }, {}, ["record"], "budget exhausted"],
    [{ ...PAGED, consecutiveNoAccept: 3 }, {}, ["record"], "plateau"],
    [PAGED, { evaluate: { ...FTT_INCUMBENT, holdout: { typed_f1: 0.6, typed_precision: 0.7, typed_recall: 0.6 } } }, ["evaluate", "record"], "holdout typed floors met"],
    [PAGED, { select: { rejectedHypotheses: BACKLOGS.find_then_type.map((h) => h.id), acceptedHypotheses: [] } }, ["evaluate", "select", "record"], "the hypothesis backlog is exhausted"],
    [{ ...PAGED, consecutiveNoAccept: 2 }, { experiment: () => null }, null, "plateau"],
  ];
  for (const [args, answers, steps, stop] of cases) {
    const run = await runWorkflow(args, answers);
    if (steps) assert.deepEqual([...run.steps], steps, stop);
    const record = run.calls[run.calls.length - 1];
    assert.equal(record.step, "record", stop);
    assert.equal(record.id, "stop");
    const request = recordRequestOf(record.prompt);
    assert.equal(request.entries.length, 0);
    assert.equal(request.page, FTT_PAGE);
    assert.ok(request.stop.includes(stop), `${request.stop} / ${stop}`);
    assert.ok(record.prompt.includes("Write nothing yourself"));
    assert.ok(record.prompt.includes('git worktree remove --force "$TMP_WORKTREE"'));
    assert.equal(run.result.recordProblem, null);
    assert.equal(run.result.experimentPage, FTT_PAGE);
  }
  // Without a page there is nothing to update, and nothing is spent on it.
  const unpaged = await runWorkflow({ ...ASKED, cumulativeCostUsd: 5, totalBudgetUsd: 5 });
  assert.deepEqual([...unpaged.steps], []);
  // A page of another target is never written to.
  const other = await runWorkflow({ implementation: "default", configuration: "extraction-default", experimentPage: FTT_PAGE, cumulativeCostUsd: 5, totalBudgetUsd: 5 });
  assert.deepEqual([...other.steps], []);
});
await asyncTest("run: a second campaign's page of the same day is threaded like the first", async () => {
  const page = FTT_PAGE.replace(".md", "-2.md");
  const { result, calls } = await runWorkflow({ ...ASKED, experimentPage: page });
  assert.equal(result.status, "accepted");
  assert.equal(recordRequestOf(calls.find((c) => c.step === "record").prompt).page, page);
  assert.equal(result.experimentPage, page);
});

function campaignRecordFails(docsRoot, ledgerPath, request, today) {
  const run = spawnSync(PYTHON, ["experiments/campaign.py", "--docs-root", docsRoot, "--ledger-path", ledgerPath, "--today", today], {
    cwd: LOCAL_SERVER,
    input: JSON.stringify(request),
    encoding: "utf8",
  });
  assert.equal(run.status, 1, `campaign.py should have refused: ${run.stdout}`);
  assert.ok(run.stderr.startsWith("ERROR:") && !run.stderr.includes("Traceback"), run.stderr);
  return run.stderr;
}

test("the record step's script: a same-day campaign, a re-run, a reset, a stop, and what it refuses", () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "campaign-"));
  const docsRoot = path.join(root, "extraction");
  fs.mkdirSync(path.join(docsRoot, "experiments"), { recursive: true });
  fs.copyFileSync(path.join(DOCS, "README.md"), path.join(docsRoot, "README.md"));
  fs.copyFileSync(path.join(DOCS, "experiments", "README.md"), path.join(docsRoot, "experiments", "README.md"));
  const ledgerPath = path.join(root, "ledger.jsonl");
  const margins = GATE_MARGINS.find_then_type;
  const at = (iteration, hypothesisId, decision) => ledgerEntry({ ...FTT_CANDIDATE, hypothesisId }, decision, "why", iteration, FTT_TARGET, margins, null, undefined, FTT_EVALUATION);
  const requestOf = (fields) => recordRequest({ target: FTT_TARGET, margins, budgetUsd: 20, stop: null, experimentPage: null, ...fields });
  const ledgerLines = () => fs.readFileSync(ledgerPath, "utf8").trim().split("\n").length;
  const indexText = () => fs.readFileSync(path.join(docsRoot, "experiments", "README.md"), "utf8");

  const first = campaignRecord(docsRoot, ledgerPath, requestOf({ iteration: 1, entries: [at(1, "a", "rejected")], stop: { reason: "plateau" } }), "2026-11-16");
  // A second campaign the same day gets its own page.
  const second = campaignRecord(docsRoot, ledgerPath, requestOf({ iteration: 1, entries: [at(1, "b", "rejected")] }), "2026-11-16");
  assert.equal(second.page, FTT_PAGE.replace(".md", "-2.md"));
  assert.ok(!fs.readFileSync(path.join(docsRoot, "experiments", path.basename(first.page)), "utf8").includes("`b`"));

  // The same request again changes nothing.
  const again = requestOf({ iteration: 1, entries: [at(1, "b", "rejected")], experimentPage: second.page });
  const pageBefore = fs.readFileSync(path.join(docsRoot, "experiments", path.basename(second.page)), "utf8");
  const rerun = campaignRecord(docsRoot, ledgerPath, again, "2026-11-16");
  assert.equal(rerun.appended, 0);
  assert.equal(rerun.skipped, 1);
  assert.equal(ledgerLines(), 2);
  assert.equal(fs.readFileSync(path.join(docsRoot, "experiments", path.basename(second.page)), "utf8"), pageBefore);

  // A baseline reset mid-campaign does not erase the campaign's rows.
  const reset = spawnSync(PYTHON, ["experiments/ledger.py", "--ledger-path", ledgerPath, "baseline-reset", "--ontology-context", "extraction_benchmark", "--implementation", "find_then_type", "--configuration", "extraction-find-then-type", "re-recorded"], { cwd: LOCAL_SERVER, encoding: "utf8" });
  assert.equal(reset.status, 0, reset.stderr);
  campaignRecord(docsRoot, ledgerPath, requestOf({ iteration: 2, entries: [at(2, "c", "rejected")], experimentPage: second.page }), "2026-11-17");
  const page = fs.readFileSync(path.join(docsRoot, "experiments", path.basename(second.page)), "utf8");
  assert.ok(page.includes("| 1 | `b` |") && page.includes("| 2 | `c` |"));

  // A stop with no entries reaches the verdict and the index row.
  campaignRecord(docsRoot, ledgerPath, recordRequest({ target: { ...FTT_TARGET, model: undefined }, margins: null, iteration: 3, entries: [], experimentPage: second.page, budgetUsd: 20, stop: { reason: "budget exhausted" } }), "2026-11-18");
  assert.ok(fs.readFileSync(path.join(docsRoot, "experiments", path.basename(second.page)), "utf8").includes("Stopped: budget exhausted."));
  const secondRow = indexText().split("\n").filter((l) => l.includes(`](${path.basename(second.page)})`));
  assert.equal(secondRow.length, 1);
  assert.ok(secondRow[0].includes("(stopped)") && !secondRow[0].includes("Running"));

  // Refused, with nothing written: two index rows for one campaign, a model that would break a table, an entry that is not an object.
  const lines = ledgerLines();
  const index = indexText();
  fs.writeFileSync(path.join(docsRoot, "experiments", "README.md"), index.replace(secondRow[0], `${secondRow[0]}\n${secondRow[0]}`));
  assert.ok(campaignRecordFails(docsRoot, ledgerPath, requestOf({ iteration: 4, entries: [at(4, "d", "rejected")], experimentPage: second.page }), "2026-11-19").includes("2 rows"));
  fs.writeFileSync(path.join(docsRoot, "experiments", "README.md"), index);
  campaignRecordFails(docsRoot, ledgerPath, { ...requestOf({ iteration: 4, entries: [at(4, "d", "rejected")] }), model: "a | b" }, "2026-11-19");
  campaignRecordFails(docsRoot, ledgerPath, { ...requestOf({ iteration: 4, entries: [] }), entries: [1] }, "2026-11-19");
  assert.equal(ledgerLines(), lines);
  fs.rmSync(root, { recursive: true, force: true });
});

console.log(`\n${passCount} passed, ${failCount} failed`);
if (failCount > 0) {
  process.exit(1);
}
