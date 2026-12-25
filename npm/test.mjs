import test from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { lmtdCounterflow, airSideDutyKw, checkFlangePairCompatibility, checkRegulatoryScope, chordToPcdMm, psychrometricWetCoolingDutyKw, calcMultiAcidDewPoint, auditCoilCoreAndShopBom, designArchimedesSpiralPlateHx, auditTubeBundleVibrationTema } from "./index.js";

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

test("Psychrometric wet cooling & chord-to-PCD solver", () => {
  const sacLmtd = lmtdCounterflow(32, 16, 7, 12);
  assert.ok(Math.abs(sacLmtd - 13.7824) < 0.01);
  const wet = psychrometricWetCoolingDutyKw(12000, 32, 60, 16);
  assert.equal(wet.is_condensing, true);
  assert.ok(wet.total_wet_duty_kw > wet.sensible_duty_kw * 1.8);
  assert.ok(wet.condensate_kg_h > 80);
  const pcd = chordToPcdMm(68.88, 8);
  assert.ok(Math.abs(pcd - 180.0) < 0.15);
});

test("Multi-acid H2SO4/HCl dew-point & shop-floor saw cut-list BOM", () => {
  const acid = calcMultiAcidDewPoint({ h2oVolPct: 12, so3Ppmv: 5, hclPpmv: 80, gasColdEndC: 72, airInletC: 10, finningRatio: 1.5 });
  assert.ok(acid.hcl_kiang_1981_c > acid.water_dew_point_c);
  assert.equal(acid.verdict, "CRITICAL_HCL_CONDENSATION_ZONE");
  const bom = auditCoilCoreAndShopBom({
    finnedLengthMm: 1500, finnedHeightMm: 1000, rows: 4, tubePitchMm: 50,
    tubeOdMm: 15.88, tubeWallMm: 1.2, tubeMaterial: "Copper",
    finOdMm: 38, finPitchMm: 2.54, finThicknessMm: 0.25, finMaterial: "Aluminum",
  });
  assert.equal(bom.total_tubes, 80);
  assert.equal(bom.return_ubend_count, 60);
  assert.ok(bom.saw_cut_length_mm > 1520);
  assert.ok(bom.raw_6m_bars_required >= 27);
});

test("Archimedes spiral plate rolling blank & TEMA/Connors vibration prescription", () => {
  const sp = designArchimedesSpiralPlateHx({ plateWidthMm: 1000, plateThicknessMm: 4, hotGapMm: 10, coldGapMm: 10, corePipeOdMm: 219, turns: 12 });
  assert.ok(sp.plate_1_cut_length_mm > 15000);
  assert.ok(sp.effective_area_m2 > 28);
  assert.ok(sp.total_stud_pins_pcs > 1000);
  const vib = auditTubeBundleVibrationTema({ unsupportedSpanMm: 3200, ductHeightMm: 1500, tubeOdMm: 25, tubeWallMm: 2, tubePitchMm: 55, faceVelocityMs: 8.5 });
  assert.ok(vib.recommended_intermediate_support_plates >= 1);
});

test("MCP STDIO JSON-RPC server tools/list and all 9 tools/call end-to-end", async () => {
  const __dirname = path.dirname(fileURLToPath(import.meta.url));
  const serverPath = path.resolve(__dirname, "..", "mcp-server", "server.mjs");

  const requests = [
    { jsonrpc: "2.0", id: 1, method: "initialize", params: { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "test", version: "1.0" } } },
    { jsonrpc: "2.0", method: "notifications/initialized" },
    { jsonrpc: "2.0", id: 2, method: "tools/list" },
    { jsonrpc: "2.0", id: 3, method: "tools/call", params: { name: "list_dn100_flange_standards", arguments: {} } },
    { jsonrpc: "2.0", id: 4, method: "tools/call", params: { name: "check_dn100_flange_compatibility", arguments: { standard_a: "EN 1092-1 PN16", standard_b: "GOST 33259 PN16" } } },
    { jsonrpc: "2.0", id: 5, method: "tools/call", params: { name: "calc_heat_duty", arguments: { airflow_m3_h: 18000, t_in_c: 20, t_out_c: 120, t_hot_in_c: 150, t_hot_out_c: 120, t_cold_in_c: 20, t_cold_out_c: 100 } } },
    { jsonrpc: "2.0", id: 6, method: "tools/call", params: { name: "verify_sep_compliance", arguments: { equipment_type: "finned_air_heater", design_pressure_mpa: 0.04, dn_mm: 100, market: "EU" } } },
    { jsonrpc: "2.0", id: 7, method: "tools/call", params: { name: "psychrometric_wet_cooling_duty", arguments: { airflow_m3_h: 12000, t_in_c: 32, rh_in_pct: 60, t_out_c: 16 } } },
    { jsonrpc: "2.0", id: 8, method: "tools/call", params: { name: "design_spiral_plate_hx", arguments: { plateWidthMm: 1000, plateThicknessMm: 4, hotGapMm: 12, coldGapMm: 8, corePipeOdMm: 219, turns: 12, designPressureMpa: 0.6 } } },
    { jsonrpc: "2.0", id: 9, method: "tools/call", params: { name: "audit_tube_bundle_vibration_tema", arguments: { unsupportedSpanMm: 3200, ductHeightMm: 1500, tubeOdMm: 25, tubeWallMm: 2, tubePitchMm: 55, faceVelocityMs: 8.5, gasTempC: 180 } } },
    { jsonrpc: "2.0", id: 10, method: "tools/call", params: { name: "audit_coil_core_and_shop_bom", arguments: { finnedLengthMm: 1500, finnedHeightMm: 1000, rows: 4, tubePitchMm: 50, tubeOdMm: 15.88, tubeWallMm: 1.2, tubeMaterial: "Copper", finOdMm: 38, finPitchMm: 2.54, finThicknessMm: 0.25, finMaterial: "Aluminum" } } },
    { jsonrpc: "2.0", id: 11, method: "tools/call", params: { name: "calc_multi_acid_dew_point", arguments: { h2oVolPct: 12, so3Ppmv: 5, hclPpmv: 80, gasColdEndC: 72, airInletC: 10, finningRatio: 1.5 } } },
    { jsonrpc: "2.0", id: 12, method: "tools/call", params: { name: "nonexistent_tool", arguments: {} } },
  ];

  const stdoutText = await new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [serverPath], { stdio: ["pipe", "pipe", "pipe"] });
    let out = "";
    let err = "";
    child.stdout.on("data", (d) => { out += d.toString("utf8"); });
    child.stderr.on("data", (d) => { err += d.toString("utf8"); });
    child.on("error", reject);
    child.on("close", (code) => {
      if (code !== 0) reject(new Error(`MCP server exited with code ${code}: ${err}`));
      else resolve(out);
    });
    child.stdin.write(requests.map((r) => JSON.stringify(r)).join("\n") + "\n");
    child.stdin.end();
  });

  const responses = new Map(
    stdoutText
      .trim()
      .split(/\r?\n/)
      .filter(Boolean)
      .map((line) => JSON.parse(line))
      .map((msg) => [msg.id, msg])
  );

  assert.equal(responses.get(1).result.serverInfo.name, "mazelu-hx-mcp");
  const tools = responses.get(2).result.tools;
  assert.equal(tools.length, 9);
  const expectedNames = [
    "design_spiral_plate_hx",
    "audit_tube_bundle_vibration_tema",
    "audit_coil_core_and_shop_bom",
    "calc_multi_acid_dew_point",
    "check_dn100_flange_compatibility",
    "calc_heat_duty",
    "verify_sep_compliance",
    "list_dn100_flange_standards",
    "psychrometric_wet_cooling_duty",
  ];
  for (const name of expectedNames) {
    assert.ok(tools.some((t) => t.name === name), `Missing tool in tools/list: ${name}`);
  }

  for (let id = 3; id <= 11; id++) {
    const res = responses.get(id).result;
    assert.notEqual(res.isError, true, `Tool call id=${id} unexpectedly returned error: ${JSON.stringify(res)}`);
    const payload = JSON.parse(res.content[0].text);
    assert.equal(typeof payload, "object");
  }

  assert.equal(JSON.parse(responses.get(3).result.content[0].text).flanges.length, 8);
  assert.equal(JSON.parse(responses.get(4).result.content[0].text).verdict, "PCD_MATCH_BUT_OD_DIFFERS_VERIFY_FACING");
  assert.equal(JSON.parse(responses.get(5).result.content[0].text).duty_kw, 603);
  assert.equal(JSON.parse(responses.get(6).result.content[0].text).eligible_non_statutory, true);
  assert.equal(JSON.parse(responses.get(7).result.content[0].text).is_condensing, true);
  assert.ok(JSON.parse(responses.get(8).result.content[0].text).plate_2_cut_length_mm > JSON.parse(responses.get(8).result.content[0].text).plate_1_cut_length_mm);
  assert.ok(JSON.parse(responses.get(9).result.content[0].text).recommended_intermediate_support_plates >= 1);
  assert.equal(JSON.parse(responses.get(10).result.content[0].text).total_tubes, 80);
  assert.equal(JSON.parse(responses.get(11).result.content[0].text).verdict, "CRITICAL_HCL_CONDENSATION_ZONE");
  assert.equal(responses.get(12).result.isError, true);
});

test("MCP STDIO survives null/array/primitive JSON-RPC payloads & rejects bool/string/NaN/sub-zero inputs", async () => {
  assert.throws(() => lmtdCounterflow("150", 120, 20, 100));
  assert.throws(() => lmtdCounterflow(true, 120, 20, 100));
  assert.throws(() => airSideDutyKw(18000, -300, 120));
  assert.throws(() => chordToPcdMm(68.88, true));
  assert.throws(() => checkRegulatoryScope({ equipmentType: "finned_air_heater", designPressureMpa: "0.04" }));
  assert.throws(() => calcMultiAcidDewPoint({ h2oVolPct: 12, so3Ppmv: "5" }));
  assert.throws(() => auditCoilCoreAndShopBom({ finnedLengthMm: 1500, finnedHeightMm: 1000, rows: 4.5, tubeOdMm: 15.88, tubeWallMm: 1.2, finOdMm: 38, finPitchMm: 2.54 }));
  assert.throws(() => designArchimedesSpiralPlateHx({ turns: true }));
  assert.throws(() => auditTubeBundleVibrationTema({ gasTempC: -280 }));

  // Check spiral outer_shell_od_mm includes plate 2 + plateThickness/2 + 2*outerShellThk
  const sp = designArchimedesSpiralPlateHx({ plateWidthMm: 1000, plateThicknessMm: 8, hotGapMm: 16, coldGapMm: 8, corePipeOdMm: 219, turns: 6 });
  const pitch = 16 + 8 + 16;
  const r2 = 219 / 2 + 4 + 16 + 8;
  const expectedOuterOd = 2 * (r2 + 6 * pitch + 4) + 2 * 10;
  assert.equal(sp.outer_shell_od_mm, Number(expectedOuterOd.toFixed(1)));

  const __dirname = path.dirname(fileURLToPath(import.meta.url));
  const serverPath = path.resolve(__dirname, "..", "mcp-server", "server.mjs");

  const linesToSend = [
    "null",
    "[]",
    '"hello"',
    "{invalid",
    JSON.stringify({ jsonrpc: "2.0", id: 20, method: "tools/call", params: { name: "design_spiral_plate_hx", arguments: { turns: "12" } } }),
    JSON.stringify({ jsonrpc: "2.0", id: 21, method: "tools/call", params: { name: "calc_heat_duty", arguments: { airflow_m3_h: true, t_in_c: 20, t_out_c: 120 } } }),
    JSON.stringify({ jsonrpc: "2.0", id: 22, method: "tools/list" }),
  ];

  const stdoutText = await new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [serverPath], { stdio: ["pipe", "pipe", "pipe"] });
    let out = "";
    let err = "";
    child.stdout.on("data", (d) => { out += d.toString("utf8"); });
    child.stderr.on("data", (d) => { err += d.toString("utf8"); });
    child.on("error", reject);
    child.on("close", (code) => {
      if (code !== 0) reject(new Error(`MCP server exited with code ${code}: ${err}`));
      else resolve(out);
    });
    child.stdin.write(linesToSend.join("\n") + "\n");
    child.stdin.end();
  });

  const msgs = stdoutText.trim().split(/\r?\n/).filter(Boolean).map((l) => JSON.parse(l));
  assert.equal(msgs.filter((m) => m.error?.code === -32600).length, 3);
  assert.equal(msgs.filter((m) => m.error?.code === -32700).length, 1);
  const m20 = msgs.find((m) => m.id === 20);
  const m21 = msgs.find((m) => m.id === 21);
  const m22 = msgs.find((m) => m.id === 22);
  assert.equal(m20.result.isError, true);
  assert.equal(m21.result.isError, true);
  assert.equal(m22.result.tools.length, 9);
});
