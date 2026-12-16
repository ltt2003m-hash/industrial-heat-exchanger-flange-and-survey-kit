import test from "node:test";
import assert from "node:assert/strict";
import { lmtdCounterflow, airSideDutyKw, checkFlangePairCompatibility, checkRegulatoryScope } from "./index.js";

test("LMTD & air-side duty calculation", () => {
  const lmtd = lmtdCounterflow(150, 120, 20, 100);
  assert.ok(Math.abs(lmtd - 72.13475) < 0.01);
  const duty = airSideDutyKw(18000, 20, 120);
  assert.equal(duty.duty_kw, 603);
});

test("DN100 flange non-interchangeability", () => {
  const res = checkFlangePairCompatibility("HG/T 20592 PN16", "ANSI B16.5 Class 150");
  assert.equal(res.verdict, "NON_INTERCHANGEABLE");
  assert.equal(res.pcd_diff_mm, 10.5);
});

test("TSG 11-2020 & EU/UK SEP boundaries", () => {
  assert.equal(checkRegulatoryScope({ equipmentType: "boiler_economizer", designPressureMpa: 1.6 }).eligible_non_statutory, false);
  assert.equal(checkRegulatoryScope({ equipmentType: "non_boiler_kiln_economizer", designPressureMpa: 0.04, market: "CN" }).eligible_non_statutory, true);
  assert.equal(checkRegulatoryScope({ equipmentType: "non_boiler_kiln_economizer", designPressureMpa: 0.2, market: "CN" }).eligible_non_statutory, false);
  assert.equal(checkRegulatoryScope({ equipmentType: "non_boiler_kiln_economizer", designPressureMpa: 0.04, market: "EU" }).eligible_non_statutory, true);
  assert.equal(checkRegulatoryScope({ equipmentType: "finned_air_heater", designPressureMpa: 0.04, market: "EU" }).eligible_non_statutory, true);
  assert.equal(checkRegulatoryScope({ equipmentType: "finned_air_heater", designPressureMpa: 0.6, dnMm: 25, market: "UK" }).eligible_non_statutory, true);
  assert.equal(checkRegulatoryScope({ equipmentType: "finned_air_heater", designPressureMpa: 0.8, dnMm: 100, market: "EU" }).eligible_non_statutory, false);
});
