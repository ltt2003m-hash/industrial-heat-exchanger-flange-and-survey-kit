/**
 * mazelu-hx-calc (ES Module)
 * 开源工业翅片管换热器初步热工校核、DN100 多国法兰互换检测与 TSG 21/11 + EU/UK SEP 边界判定器。
 */

export const DN100_FLANGES = [
  { code: "HG/T 20592 PN16", od_mm: 220.0, pcd_mm: 180.0, bolt_count: 8, bolt_hole_mm: 18.0, facing: "RF / MFM / TG" },
  { code: "EN 1092-1 PN16", od_mm: 220.0, pcd_mm: 180.0, bolt_count: 8, bolt_hole_mm: 18.0, facing: "Type B1 (RF)" },
  { code: "GOST 33259 PN16", od_mm: 215.0, pcd_mm: 180.0, bolt_count: 8, bolt_hole_mm: 18.0, facing: "Type B (1) / E" },
  { code: "GOST 33259 PN25", od_mm: 230.0, pcd_mm: 190.0, bolt_count: 8, bolt_hole_mm: 22.0, facing: "Type B / C / E" },
  { code: "ANSI B16.5 Class 150", od_mm: 228.6, pcd_mm: 190.5, bolt_count: 8, bolt_hole_mm: 19.1, facing: "RF / FF" },
  { code: "ANSI B16.5 Class 300", od_mm: 254.0, pcd_mm: 200.2, bolt_count: 8, bolt_hole_mm: 22.4, facing: "RF / RTJ" },
  { code: "JIS B2220 10K", od_mm: 210.0, pcd_mm: 175.0, bolt_count: 8, bolt_hole_mm: 19.0, facing: "RF / FF" },
  { code: "JIS B2220 20K", od_mm: 225.0, pcd_mm: 185.0, bolt_count: 8, bolt_hole_mm: 23.0, facing: "RF / FF" },
];

export function lmtdCounterflow(tHotIn, tHotOut, tColdIn, tColdOut) {
  const dt1 = tHotIn - tColdOut;
  const dt2 = tHotOut - tColdIn;
  if (dt1 <= 0 || dt2 <= 0) {
    throw new Error("Invalid temperature cross: dt1 and dt2 must be > 0.");
  }
  if (Math.abs(dt1 - dt2) < 1e-9) return dt1;
  return (dt1 - dt2) / Math.log(dt1 / dt2);
}

export function airSideDutyKw(airflowM3h, tInC, tOutC, rho = 1.2, cp = 1.005) {
  if (airflowM3h <= 0 || rho <= 0 || cp <= 0) throw new Error("Inputs must be > 0.");
  const massFlowKgS = (airflowM3h / 3600) * rho;
  const deltaT = Math.abs(tOutC - tInC);
  return {
    mass_flow_kg_s: Number(massFlowKgS.toFixed(4)),
    delta_t_k: Number(deltaT.toFixed(2)),
    duty_kw: Number((massFlowKgS * cp * deltaT).toFixed(3)),
    note: "Preliminary sensible-heat estimate only; final sizing per GB/T 151 engineering review.",
  };
}

export function checkFlangePairCompatibility(stdA, stdB) {
  const find = (s) => DN100_FLANGES.find((f) => f.code.toLowerCase() === String(s).trim().toLowerCase());
  const fa = find(stdA);
  const fb = find(stdB);
  if (!fa || !fb) throw new Error("Unknown DN100 flange standard designation.");
  const pcdDiff = Number(Math.abs(fa.pcd_mm - fb.pcd_mm).toFixed(2));
  const odDiff = Number(Math.abs(fa.od_mm - fb.od_mm).toFixed(2));
  const holeDiff = Number(Math.abs(fa.bolt_hole_mm - fb.bolt_hole_mm).toFixed(2));
  const boltMatch = pcdDiff === 0 && fa.bolt_count === fb.bolt_count && holeDiff === 0;
  let verdict = "NON_INTERCHANGEABLE";
  if (boltMatch && odDiff === 0) verdict = "BOLT_CIRCLE_MATCH_VERIFY_FACING";
  else if (boltMatch) verdict = "PCD_MATCH_BUT_OD_DIFFERS_VERIFY_FACING";
  return { standard_a: fa.code, standard_b: fb.code, pcd_diff_mm: pcdDiff, od_diff_mm: odDiff, verdict };
}

export function checkRegulatoryScope({ equipmentType, designPressureMpa, dnMm = null, market = "CN" }) {
  const eq = String(equipmentType || "").trim().toLowerCase();
  const mkt = String(market || "CN").trim().toUpperCase();
  const nonBoilerEcon = new Set([
    "non_boiler_kiln_economizer",
    "industrial_kiln_economizer",
    "non_boiler_flue_gas_economizer",
  ]);
  if (!nonBoilerEcon.has(eq) && (eq.includes("economizer") || eq === "boiler_pressure_part")) {
    return { eligible_non_statutory: false, rule_basis: "TSG 11-2020", reason: "Boiler pressure part excluded." };
  }
  if (mkt === "EU" || mkt === "UK" || mkt === "EEA") {
    if (designPressureMpa <= 0.05) {
      return { eligible_non_statutory: true, rule_basis: "EU 2014/68/EU & UK PESR 2016 (PS <= 0.5 bar)" };
    }
    if (dnMm !== null && dnMm <= 25) {
      return { eligible_non_statutory: true, rule_basis: "EU 2014/68/EU Art. 4(3) & UK PESR 2016 Reg. 8 (SEP <= DN25)" };
    }
    return { eligible_non_statutory: false, rule_basis: "EU 2014/68/EU & UK PESR 2016", reason: "Exceeds <=0.5 bar / <=DN25 boundary." };
  }
  if (nonBoilerEcon.has(eq)) {
    return {
      eligible_non_statutory: designPressureMpa < 0.1,
      rule_basis: designPressureMpa < 0.1 ? "TSG 21-2016 Art. 1.5 (<0.1 MPa non-boiler kiln scope)" : "TSG 21-2016 & TSG 11-2020 boundary",
    };
  }
  if (["air_cooler", "finned_air_heater", "atmospheric_air_preheater", "spiral_plate"].includes(eq)) {
    return { eligible_non_statutory: true, rule_basis: "TSG 21-2016 Art. 1.5" };
  }
  return { eligible_non_statutory: designPressureMpa < 0.1, rule_basis: "TSG 21-2016 (<0.1 MPa boundary)" };
}
