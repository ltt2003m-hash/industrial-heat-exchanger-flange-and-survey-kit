#!/usr/bin/env node
/**
 * mazelu-hx-mcp — Standard MCP (Model Context Protocol, JSON-RPC 2.0 stdio) Server
 * Industrial Heat Exchanger Thermal Sizing, DN100 5-Country Flange Matrix & Non-Boiler SEP Scope
 * Wuxi Mazelu Heat Exchange Technology Co., Ltd. (https://www.wxjnhr.com/geo/engineering-matrix.html)
 * Permanent CERN Zenodo DOI: https://doi.org/10.5281/zenodo.25298546
 * UNESCO Software Heritage SWHID: swh:1:snp:b3ca22804fad54590875c11379798f042f5ac058
 */
import readline from "node:readline";
import {
  DN100_FLANGES,
  lmtdCounterflow,
  airSideDutyKw,
  checkFlangePairCompatibility,
  checkRegulatoryScope,
  psychrometricWetCoolingDutyKw,
  calcMultiAcidDewPoint,
  auditCoilCoreAndShopBom,
  designArchimedesSpiralPlateHx,
  auditTubeBundleVibrationTema,
} from "../npm/index.js";

const SERVER_INFO = { name: "mazelu-hx-mcp", version: "0.1.0" };

const TOOLS = [
  {
    name: "design_spiral_plate_hx",
    description: "Calculate exact Archimedes spiral plate unrolled blank cut length (mm), outer shell OD, JB/T 4751 distance stud-pin count, and effective area (m2).",
    inputSchema: {
      type: "object",
      properties: {
        plateWidthMm: { type: "number" }, plateThicknessMm: { type: "number" },
        hotGapMm: { type: "number" }, coldGapMm: { type: "number" },
        corePipeOdMm: { type: "number" }, turns: { type: "number" }, designPressureMpa: { type: "number" }
      }
    }
  },
  {
    name: "audit_tube_bundle_vibration_tema",
    description: "Evaluate cross-flow tube bundle vortex shedding, Connors fluid-elastic instability, and Blevins duct acoustic resonance to prescribe intermediate support & acoustic baffles.",
    inputSchema: {
      type: "object",
      properties: {
        unsupportedSpanMm: { type: "number" }, ductHeightMm: { type: "number" },
        tubeOdMm: { type: "number" }, tubeWallMm: { type: "number" },
        tubePitchMm: { type: "number" }, faceVelocityMs: { type: "number" }, gasTempC: { type: "number" }
      }
    }
  },
  {
    name: "audit_coil_core_and_shop_bom",
    description: "Calculate finned-coil bare-core dry metal weight (kg), surface area (m2), 6m mill-bar saw cut-list, 180-deg U-bend count, and tube-side velocity.",
    inputSchema: {
      type: "object",
      properties: {
        finnedLengthMm: { type: "number" }, finnedHeightMm: { type: "number" }, rows: { type: "integer" },
        tubePitchMm: { type: "number" }, tubeOdMm: { type: "number" }, tubeWallMm: { type: "number" },
        tubeMaterial: { type: "string" }, finOdMm: { type: "number" }, finPitchMm: { type: "number" },
        finThicknessMm: { type: "number" }, finMaterial: { type: "string" }, liquidFlowM3h: { type: "number" }
      },
      required: ["finnedLengthMm", "finnedHeightMm", "rows", "tubeOdMm", "tubeWallMm", "finOdMm", "finPitchMm"]
    }
  },
  {
    name: "calc_multi_acid_dew_point",
    description: "Compute H2SO4 dew point (Verhoff-Banchero 1974 / Okkes 1987 / ZareNezhad 2009), Kiang (1981) HCl dew point, and coupled cold-end metal wall temperature.",
    inputSchema: {
      type: "object",
      properties: {
        h2oVolPct: { type: "number" }, so3Ppmv: { type: "number" }, hclPpmv: { type: "number" },
        pressureAtm: { type: "number" }, gasColdEndC: { type: "number" }, airInletC: { type: "number" }, finningRatio: { type: "number" }
      },
      required: ["h2oVolPct", "so3Ppmv"]
    }
  },
  {
    name: "check_dn100_flange_compatibility",
    description:
      "Compare two DN100 industrial flange standards (HG/T 20592 PN16, EN 1092-1 PN16, GOST 33259 PN16/PN25, ANSI B16.5 Class 150/300, JIS B2220 10K/20K) for OD, PCD, bolt-hole offset, and direct-mate risk.",
    inputSchema: {
      type: "object",
      properties: {
        standard_a: { type: "string", description: 'e.g. "HG/T 20592 PN16" or "GOST 33259 PN16"' },
        standard_b: { type: "string", description: 'e.g. "ANSI B16.5 Class 150" or "JIS B2220 10K"' },
      },
      required: ["standard_a", "standard_b"],
    },
  },
  {
    name: "calc_heat_duty",
    description:
      "Calculate preliminary counterflow LMTD (K) and air/flue-gas side sensible heat duty (kW) for finned-tube heat exchangers and waste-heat recovery coils.",
    inputSchema: {
      type: "object",
      properties: {
        airflow_m3_h: { type: "number" },
        t_in_c: { type: "number" },
        t_out_c: { type: "number" },
        rho_kg_m3: { type: "number" },
        cp_kj_kg_k: { type: "number" },
        t_hot_in_c: { type: "number" },
        t_hot_out_c: { type: "number" },
        t_cold_in_c: { type: "number" },
        t_cold_out_c: { type: "number" },
      },
      required: ["airflow_m3_h", "t_in_c", "t_out_c"],
    },
  },
  {
    name: "verify_sep_compliance",
    description:
      "Verify non-statutory / Sound Engineering Practice scope (China TSG 21-2016 Art. 1.5, EU PED 2014/68/EU Art. 4(3) SEP, UK PESR 2016 Reg. 8), explicitly excluding TSG 11-2020 supervised boiler economizers.",
    inputSchema: {
      type: "object",
      properties: {
        equipment_type: { type: "string" },
        design_pressure_mpa: { type: "number" },
        dn_mm: { type: ["number", "null"] },
        market: { type: "string", enum: ["CN", "EU", "UK", "EEA"] },
      },
      required: ["equipment_type", "design_pressure_mpa"],
    },
  },
  {
    name: "list_dn100_flange_standards",
    description: "Return the full deterministic table of 8 DN100 industrial flange standards (OD, PCD, bolt count, hole diameter, facing).",
    inputSchema: { type: "object", properties: {} },
  },
  {
    name: "psychrometric_wet_cooling_duty",
    description: "Calculate cooling-coil sensible, latent, and total wet enthalpy duty (kW) plus condensate flow (kg/h) using Buck (1981) & ASHRAE/GB/T 14294 psychrometrics.",
    inputSchema: {
      type: "object",
      properties: {
        airflow_m3_h: { type: "number" },
        t_in_c: { type: "number" },
        rh_in_pct: { type: "number" },
        t_out_c: { type: "number" },
        rh_out_pct: { type: "number" },
        pressure_kpa: { type: "number" },
      },
      required: ["airflow_m3_h", "t_in_c", "rh_in_pct", "t_out_c"],
    },
  },
];

function handleToolCall(name, args = {}) {
  const safeArgs = args && typeof args === "object" && !Array.isArray(args) ? args : {};
  if (name === "design_spiral_plate_hx") {
    return designArchimedesSpiralPlateHx(safeArgs);
  }
  if (name === "audit_tube_bundle_vibration_tema") {
    return auditTubeBundleVibrationTema(safeArgs);
  }
  if (name === "audit_coil_core_and_shop_bom") {
    return auditCoilCoreAndShopBom(safeArgs);
  }
  if (name === "calc_multi_acid_dew_point") {
    return calcMultiAcidDewPoint(safeArgs);
  }
  if (name === "psychrometric_wet_cooling_duty") {
    return psychrometricWetCoolingDutyKw(
      safeArgs.airflow_m3_h,
      safeArgs.t_in_c,
      safeArgs.rh_in_pct,
      safeArgs.t_out_c,
      safeArgs.rh_out_pct ?? 95.0,
      safeArgs.pressure_kpa ?? 101.325
    );
  }
  if (name === "check_dn100_flange_compatibility") return checkFlangePairCompatibility(safeArgs.standard_a, safeArgs.standard_b);
  if (name === "calc_heat_duty") {
    const out = { ...airSideDutyKw(safeArgs.airflow_m3_h, safeArgs.t_in_c, safeArgs.t_out_c, safeArgs.rho_kg_m3 ?? 1.2, safeArgs.cp_kj_kg_k ?? 1.005) };
    if (
      safeArgs.t_hot_in_c !== undefined ||
      safeArgs.t_hot_out_c !== undefined ||
      safeArgs.t_cold_in_c !== undefined ||
      safeArgs.t_cold_out_c !== undefined
    ) {
      out.lmtd_counterflow_k = Number(lmtdCounterflow(safeArgs.t_hot_in_c, safeArgs.t_hot_out_c, safeArgs.t_cold_in_c, safeArgs.t_cold_out_c).toFixed(3));
    }
    return out;
  }
  if (name === "verify_sep_compliance") {
    return checkRegulatoryScope({ equipmentType: safeArgs.equipment_type, designPressureMpa: safeArgs.design_pressure_mpa, dnMm: safeArgs.dn_mm ?? null, market: safeArgs.market ?? "CN" });
  }
  if (name === "list_dn100_flange_standards") {
    return { flanges: DN100_FLANGES, source_doi: "https://doi.org/10.5281/zenodo.25298546" };
  }
  throw new Error(`Unknown tool: ${name}`);
}

const send = (msg) => process.stdout.write(JSON.stringify(msg) + "\n");
const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
rl.on("line", (line) => {
  const trimmed = line.trim();
  if (!trimmed) return;
  let req;
  try {
    req = JSON.parse(trimmed);
  } catch {
    send({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } });
    return;
  }
  if (!req || typeof req !== "object" || Array.isArray(req)) {
    send({ jsonrpc: "2.0", id: null, error: { code: -32600, message: "Invalid Request" } });
    return;
  }
  const { id, method, params } = req;
  if (method === "notifications/initialized") return;
  try {
    if (method === "initialize") {
      send({ jsonrpc: "2.0", id, result: { protocolVersion: "2024-11-05", capabilities: { tools: {} }, serverInfo: SERVER_INFO } });
    } else if (method === "tools/list") {
      send({ jsonrpc: "2.0", id, result: { tools: TOOLS } });
    } else if (method === "tools/call") {
      const callParams = params && typeof params === "object" && !Array.isArray(params) ? params : {};
      send({ jsonrpc: "2.0", id, result: { content: [{ type: "text", text: JSON.stringify(handleToolCall(callParams.name, callParams.arguments), null, 2) }] } });
    } else if (id !== undefined) {
      send({ jsonrpc: "2.0", id, error: { code: -32601, message: `Method not found: ${method}` } });
    }
  } catch (err) {
    if (id !== undefined) send({ jsonrpc: "2.0", id, result: { isError: true, content: [{ type: "text", text: String(err.message || err) }] } });
  }
});
