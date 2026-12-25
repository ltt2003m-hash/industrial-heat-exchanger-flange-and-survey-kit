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

function assertFiniteNumber(v, name) {
  if (typeof v !== "number" || !Number.isFinite(v)) {
    throw new Error(`${name} must be a finite number.`);
  }
  return v;
}

function assertPositiveFinite(v, name) {
  assertFiniteNumber(v, name);
  if (v <= 0) throw new Error(`${name} must be > 0.`);
  return v;
}

function assertNonNegativeFinite(v, name) {
  assertFiniteNumber(v, name);
  if (v < 0) throw new Error(`${name} must be >= 0.`);
  return v;
}

function assertPositiveInt(v, name, minimum = 1) {
  assertFiniteNumber(v, name);
  if (!Number.isInteger(v) || v < minimum) {
    throw new Error(`${name} must be an integer >= ${minimum}.`);
  }
  return v;
}

function assertTempC(v, name) {
  assertFiniteNumber(v, name);
  if (v < -273.15) throw new Error(`${name} must be >= -273.15 C.`);
  return v;
}

export function lmtdCounterflow(tHotIn, tHotOut, tColdIn, tColdOut) {
  assertTempC(tHotIn, "tHotIn");
  assertTempC(tHotOut, "tHotOut");
  assertTempC(tColdIn, "tColdIn");
  assertTempC(tColdOut, "tColdOut");
  const dt1 = tHotIn - tColdOut;
  const dt2 = tHotOut - tColdIn;
  if (dt1 <= 0 || dt2 <= 0) {
    throw new Error("Invalid temperature cross: dt1 and dt2 must be > 0.");
  }
  const lmtd = Math.abs(dt1 - dt2) < 1e-9 ? dt1 : (dt1 - dt2) / Math.log(dt1 / dt2);
  if (lmtd < Math.min(dt1, dt2) - 1e-7 || lmtd > Math.max(dt1, dt2) + 1e-7) throw new Error("LMTD thermodynamic bound violated.");
  return lmtd;
}

export function airSideDutyKw(airflowM3h, tInC, tOutC, rho = 1.2, cp = 1.005) {
  assertPositiveFinite(airflowM3h, "airflowM3h");
  assertTempC(tInC, "tInC");
  assertTempC(tOutC, "tOutC");
  assertPositiveFinite(rho, "rho");
  assertPositiveFinite(cp, "cp");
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
  if (typeof stdA !== "string" || typeof stdB !== "string") {
    throw new Error("Flange standard designations must be strings.");
  }
  const find = (s) => DN100_FLANGES.find((f) => f.code.toLowerCase() === s.trim().toLowerCase());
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
  if (typeof equipmentType !== "string" || !equipmentType.trim()) {
    throw new Error("equipmentType must be a non-empty string.");
  }
  assertFiniteNumber(designPressureMpa, "designPressureMpa");
  if (dnMm !== null && dnMm !== undefined) {
    assertPositiveFinite(dnMm, "dnMm");
  }
  if (typeof market !== "string" || !market.trim()) {
    throw new Error("market must be a non-empty string.");
  }
  const eq = equipmentType.trim().toLowerCase();
  const mkt = market.trim().toUpperCase();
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

export function chordToPcdMm(adjacentHoleMm, boltCount) {
  assertPositiveFinite(adjacentHoleMm, "adjacentHoleMm");
  assertPositiveInt(boltCount, "boltCount", 3);
  return Number((adjacentHoleMm / Math.sin(Math.PI / boltCount)).toFixed(2));
}

export function psychrometricWetCoolingDutyKw(airflowM3h, tInC, rhInPct, tOutC, rhOutPct = 95.0, pressureKpa = 101.325) {
  assertPositiveFinite(airflowM3h, "airflowM3h");
  assertTempC(tInC, "tInC");
  assertFiniteNumber(rhInPct, "rhInPct");
  assertTempC(tOutC, "tOutC");
  assertFiniteNumber(rhOutPct, "rhOutPct");
  assertPositiveFinite(pressureKpa, "pressureKpa");
  if (!(tOutC < tInC) || !(rhInPct > 0 && rhInPct <= 100) || !(rhOutPct > 0 && rhOutPct <= 100) || pressureKpa <= 20) {
    throw new Error("Valid cooling inputs required (airflowM3h > 0, tOutC < tInC, 0 < rhInPct/rhOutPct <= 100, pressureKpa > 20).");
  }
  const satKpa = (t) => 0.61121 * Math.exp((18.678 - t / 234.5) * (t / (257.14 + t)));
  const pwIn = (rhInPct / 100) * satKpa(tInC);
  if (pwIn >= pressureKpa * 0.95) {
    throw new Error("Invalid psychrometric state: vapor partial pressure approaches total pressure.");
  }
  const wIn = (0.621945 * pwIn) / (pressureKpa - pwIn);
  const lnR = Math.log(pwIn / 0.61121);
  const tDpIn = (243.04 * lnR) / (17.625 - lnR);
  const isCondensing = tOutC < tDpIn;
  const pwOut = isCondensing ? Math.min(pwIn, (rhOutPct / 100) * satKpa(tOutC)) : pwIn;
  const wOut = isCondensing ? Math.min(wIn, (0.621945 * pwOut) / (pressureKpa - pwOut)) : wIn;
  const vSpec = (0.287042 * (tInC + 273.15) * (1 + 1.607858 * wIn)) / pressureKpa;
  const mDa = (airflowM3h / 3600) / vSpec;
  const hIn = 1.006 * tInC + wIn * (2501 + 1.86 * tInC);
  const hOut = 1.006 * tOutC + wOut * (2501 + 1.86 * tOutC);
  const hSens = 1.006 * tOutC + wIn * (2501 + 1.86 * tOutC);
  const qTot = Math.max(0, mDa * (hIn - hOut));
  const qSens = Math.max(0, mDa * (hIn - hSens));
  return {
    inlet_dew_point_c: Number(tDpIn.toFixed(2)),
    is_condensing: isCondensing,
    sensible_duty_kw: Number(qSens.toFixed(3)),
    latent_duty_kw: Number(Math.max(0, qTot - qSens).toFixed(3)),
    total_wet_duty_kw: Number(qTot.toFixed(3)),
    condensate_kg_h: Number((Math.max(0, mDa * (wIn - wOut)) * 3600).toFixed(2)),
  };
}

export function calcMultiAcidDewPoint({ h2oVolPct, so3Ppmv, hclPpmv = 0, pressureAtm = 1.0, gasColdEndC = 145.0, airInletC = 25.0, finningRatio = 8.5 } = {}) {
  assertFiniteNumber(h2oVolPct, "h2oVolPct");
  assertFiniteNumber(so3Ppmv, "so3Ppmv");
  assertNonNegativeFinite(hclPpmv, "hclPpmv");
  assertPositiveFinite(pressureAtm, "pressureAtm");
  assertTempC(gasColdEndC, "gasColdEndC");
  assertTempC(airInletC, "airInletC");
  assertPositiveFinite(finningRatio, "finningRatio");
  if (!(h2oVolPct > 0 && h2oVolPct < 100) || !(so3Ppmv > 0 && so3Ppmv <= 10000)) {
    throw new Error("Require 0 < h2oVolPct < 100, 0 < so3Ppmv <= 10000, pressureAtm > 0.");
  }
  const pH2OMmhg = (h2oVolPct / 100) * pressureAtm * 760;
  const pSO3Mmhg = (so3Ppmv / 1e6) * pressureAtm * 760;
  const lnH = Math.log(pH2OMmhg), lnS = Math.log(pSO3Mmhg);
  const invT = 2.276 - 0.02943 * lnH - 0.0858 * lnS + 0.0062 * lnH * lnS;
  if (!(invT > 0)) throw new Error("Partial pressures out of Verhoff-Banchero valid domain.");
  let tVbC = 1000 / invT - 273.15;
  const pH2OBar = (h2oVolPct / 100) * pressureAtm * 1.01325, pSO3Bar = (so3Ppmv / 1e6) * pressureAtm * 1.01325;
  const tOkkesC = 203.25 + 27.6 * Math.log10(pH2OBar) + 10.83 * Math.log10(pSO3Bar) + 1.06 * Math.pow(Math.max(1e-6, Math.log10(pSO3Bar) + 8), 2.19);
  const tZnC = 150.0 + 11.664 * lnS + 8.1328 * lnH - 0.383226 * lnS * lnH;
  const lnRw = Math.log(((h2oVolPct / 100) * pressureAtm * 101.325) / 0.61121);
  const tWaterDpC = (243.04 * lnRw) / (17.625 - lnRw);
  if (tVbC < tWaterDpC - 0.5) {
    throw new Error("Acid dew point fell below pure water dew point; partial pressures out of Verhoff-Banchero valid domain.");
  }
  if (tVbC < tWaterDpC) tVbC = tWaterDpC;
  let tHclC = null;
  if (hclPpmv > 0) {
    const lnCl = Math.log((hclPpmv / 1e6) * pressureAtm * 760);
    tHclC = Math.max(tWaterDpC, 1000 / (3.7368 - 0.1591 * lnH - 0.0326 * lnCl + 0.00269 * lnH * lnCl) - 273.15);
  }
  const gGas = 0.82 * Math.max(1, finningRatio) * 42.0, gAir = 65.0;
  const tWallC = (gGas * gasColdEndC + gAir * airInletC) / (gGas + gAir);
  const verdict = (tHclC !== null && tWallC - tHclC <= 10)
    ? "CRITICAL_HCL_CONDENSATION_ZONE"
    : (tWallC - tVbC <= 15 ? "SULFURIC_ACID_DEW_POINT_ZONE_USE_09CRCUSB" : "ABOVE_ACID_DEW_POINT_SAFE_ZONE");
  return {
    verhoff_banchero_1974_c: Number(tVbC.toFixed(2)),
    okkes_1987_c: Number(tOkkesC.toFixed(2)),
    zarenezhad_2009_c: Number(tZnC.toFixed(2)),
    hcl_kiang_1981_c: tHclC !== null ? Number(tHclC.toFixed(2)) : null,
    water_dew_point_c: Number(tWaterDpC.toFixed(2)),
    coupled_cold_end_wall_c: Number(tWallC.toFixed(2)),
    verdict,
  };
}

export function auditCoilCoreAndShopBom({
  finnedLengthMm, finnedHeightMm, rows, tubePitchMm = 50, tubeOdMm, tubeWallMm,
  tubeMaterial = "316L", finOdMm, finPitchMm, finThicknessMm = 0.35, finMaterial = "Aluminum",
  finBond = "plate_collar", liquidFlowM3h = 18.0
} = {}) {
  const RHO = { Copper: 8960, "304": 7930, "316L": 7980, "20#": 7850, "09CrCuSb": 7850, Aluminum: 2700 };
  if (!RHO[tubeMaterial] || !RHO[finMaterial]) throw new Error("Unsupported alloy.");
  assertPositiveFinite(finnedLengthMm, "finnedLengthMm");
  assertPositiveFinite(finnedHeightMm, "finnedHeightMm");
  assertPositiveInt(rows, "rows", 1);
  assertPositiveFinite(tubePitchMm, "tubePitchMm");
  assertPositiveFinite(tubeOdMm, "tubeOdMm");
  assertPositiveFinite(tubeWallMm, "tubeWallMm");
  assertPositiveFinite(finOdMm, "finOdMm");
  assertPositiveFinite(finPitchMm, "finPitchMm");
  assertPositiveFinite(finThicknessMm, "finThicknessMm");
  assertPositiveFinite(liquidFlowM3h, "liquidFlowM3h");
  if (!(tubePitchMm > tubeOdMm && tubeOdMm > 2 * tubeWallMm && finOdMm > tubeOdMm && finPitchMm > finThicknessMm)) {
    throw new Error("Invalid physical tube/fin geometry.");
  }
  const tpr = Math.max(1, Math.floor((finnedHeightMm + 1e-6) / tubePitchMm));
  const totalTubes = tpr * rows;
  const lM = finnedLengthMm / 1000, odM = tubeOdMm / 1000, idM = (tubeOdMm - 2 * tubeWallMm) / 1000;
  const fodM = finOdMm / 1000, fpM = finPitchMm / 1000, ftM = finThicknessMm / 1000;
  const tubeCross = (Math.PI / 4) * (odM * odM - idM * idM);
  const finsPerM = 1 / fpM;
  const finRing = (Math.PI / 4) * (fodM * fodM - odM * odM);
  const extArea = totalTubes * lM * (Math.max(0, 1 - finsPerM * ftM) * Math.PI * odM + finsPerM * (2 * finRing + Math.PI * fodM * ftM));
  const tubeMass = totalTubes * lM * tubeCross * RHO[tubeMaterial];
  const finMass = totalTubes * lM * finsPerM * finRing * ftM * RHO[finMaterial];
  const cutLenMm = Number((finnedLengthMm + 5.0 + 2 * (finBond === "plate_collar" ? 12.0 : 16.0)).toFixed(1));
  const pcsPer6m = cutLenMm <= 6000 ? Math.max(1, Math.floor(6003 / (cutLenMm + 3))) : 0;
  const bars6m = pcsPer6m > 0 ? Math.ceil(totalTubes / pcsPer6m) : Math.ceil((totalTubes * cutLenMm) / 6000);
  const circuits = tpr;
  const uBends = totalTubes - circuits;
  const tubeVel = (liquidFlowM3h / 3600) / (circuits * (Math.PI * idM * idM / 4));
  return {
    tubes_per_row: tpr,
    total_tubes: totalTubes,
    external_area_m2: Number(extArea.toFixed(2)),
    bare_core_mass_kg: Number((tubeMass + finMass).toFixed(2)),
    saw_cut_length_mm: cutLenMm,
    raw_6m_bars_required: bars6m,
    return_ubend_count: uBends,
    header_feed_stubs: 2 * circuits,
    tube_side_velocity_m_s: Number(tubeVel.toFixed(3)),
  };
}

export function designArchimedesSpiralPlateHx({
  plateWidthMm = 1000, plateThicknessMm = 4, hotGapMm = 10, coldGapMm = 10,
  corePipeOdMm = 219, turns = 14, densityKgM3 = 7980, designPressureMpa = 0.6
} = {}) {
  assertPositiveFinite(plateWidthMm, "plateWidthMm");
  assertPositiveFinite(plateThicknessMm, "plateThicknessMm");
  assertPositiveFinite(hotGapMm, "hotGapMm");
  assertPositiveFinite(coldGapMm, "coldGapMm");
  assertPositiveFinite(corePipeOdMm, "corePipeOdMm");
  assertPositiveFinite(turns, "turns");
  assertPositiveFinite(densityKgM3, "densityKgM3");
  assertNonNegativeFinite(designPressureMpa, "designPressureMpa");
  if (!(plateWidthMm > 50 && plateThicknessMm > 0.8 && hotGapMm > 2 && coldGapMm > 2 && corePipeOdMm >= 80 && turns >= 2)) {
    throw new Error("Invalid spiral plate geometry.");
  }
  const pitch = hotGapMm + coldGapMm + 2 * plateThicknessMm;
  const a = pitch / (2 * Math.PI), thMax = 2 * Math.PI * turns;
  const F = (u) => { const s = Math.sqrt(u * u + 1); return u * s + Math.log(u + s); };
  const arc = (r0) => 0.5 * a * (F((r0 + a * thMax) / a) - F(r0 / a));
  const r1 = corePipeOdMm / 2 + plateThicknessMm / 2;
  const r2 = r1 + hotGapMm + plateThicknessMm;
  const l1 = arc(r1), l2 = arc(r2);
  const shellId = 2 * (r2 + turns * pitch + plateThicknessMm / 2);
  const outerOd = shellId + 2 * Math.max(6, plateThicknessMm + 2);
  const areaM2 = 2 * ((l1 + l2) / 2000) * (plateWidthMm / 1000) * ((turns - 0.5) / turns);
  const studPitchMm = Math.round(Math.max(70, Math.min(200, plateThicknessMm * Math.sqrt(137 / (0.36 * Math.max(0.08, designPressureMpa))))));
  const totalStudPins = Math.ceil(((l1 + l2) * plateWidthMm) / (studPitchMm * studPitchMm));
  const platesMassKg = ((l1 + l2) / 1000) * (plateWidthMm / 1000) * (plateThicknessMm / 1000) * densityKgM3;
  return {
    plate_1_cut_length_mm: Number(l1.toFixed(1)),
    plate_2_cut_length_mm: Number(l2.toFixed(1)),
    outer_shell_od_mm: Number(outerOd.toFixed(1)),
    effective_area_m2: Number(areaM2.toFixed(2)),
    stud_pin_pitch_mm: studPitchMm,
    total_stud_pins_pcs: totalStudPins,
    spiral_plates_mass_kg: Number(platesMassKg.toFixed(1)),
  };
}

export function auditTubeBundleVibrationTema({
  unsupportedSpanMm = 2200, ductHeightMm = 1400, tubeOdMm = 25, tubeWallMm = 2,
  tubePitchMm = 55, faceVelocityMs = 5.0, gasTempC = 180
} = {}) {
  assertPositiveFinite(unsupportedSpanMm, "unsupportedSpanMm");
  assertPositiveFinite(ductHeightMm, "ductHeightMm");
  assertPositiveFinite(tubeOdMm, "tubeOdMm");
  assertPositiveFinite(tubeWallMm, "tubeWallMm");
  assertPositiveFinite(tubePitchMm, "tubePitchMm");
  assertPositiveFinite(faceVelocityMs, "faceVelocityMs");
  assertTempC(gasTempC, "gasTempC");
  if (!(unsupportedSpanMm > 100 && ductHeightMm > 100 && tubeOdMm > 2 * tubeWallMm && tubePitchMm > tubeOdMm && faceVelocityMs > 0)) {
    throw new Error("Invalid vibration inputs.");
  }
  const doM = tubeOdMm / 1000, diM = (tubeOdMm - 2 * tubeWallMm) / 1000, ptM = tubePitchMm / 1000;
  const ePa = 206e9, iM4 = (Math.PI / 64) * (Math.pow(doM, 4) - Math.pow(diM, 4));
  const tK = gasTempC + 273.15, rhoG = 101325 / (287.058 * tK), cSound = Math.sqrt(1.38 * 287.058 * tK);
  const mEff = (Math.PI / 4) * ((doM * doM - diM * diM) * 7850 + diM * diM * 1.1 + 1.5 * doM * doM * rhoG);
  const vGap = faceVelocityMs * (ptM / Math.max(0.1 * ptM, ptM - doM));
  const st = Math.min(0.55, Math.max(0.18, 1 / (1.73 * (tubePitchMm / tubeOdMm))));
  const fVs = (st * vGap) / doM;
  const cn = (mEff * 0.03) / (rhoG * doM * doM);
  let recSup = 0, fn = 0, vCrit = 0;
  while (recSup < 12) {
    const lSub = (unsupportedSpanMm / 1000) / (recSup + 1);
    fn = (Math.PI / (2 * lSub * lSub)) * Math.sqrt((ePa * iM4) / mEff);
    vCrit = 2.4 * fn * doM * Math.sqrt(cn);
    if (fn >= 1.5 * fVs && vGap <= 0.7 * vCrit) break;
    recSup++;
  }
  let recAc = 0;
  while (recAc < 8) {
    const fa = cSound / (2 * ((ductHeightMm / 1000) / (recAc + 1)));
    if ((fVs / fa) < 0.78 || fa > 1.22 * fVs) break;
    recAc++;
  }
  return {
    gap_velocity_m_s: Number(vGap.toFixed(2)),
    vortex_shedding_hz: Number(fVs.toFixed(2)),
    safe_natural_freq_hz: Number(fn.toFixed(2)),
    connors_critical_vel_m_s: Number(vCrit.toFixed(2)),
    recommended_intermediate_support_plates: recSup,
    recommended_acoustic_detuning_baffles: recAc,
  };
}
