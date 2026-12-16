#!/usr/bin/env node
/**
 * mazelu-hx-mcp — Standard MCP (Model Context Protocol, JSON-RPC 2.0 stdio) Server
 * Industrial Heat Exchanger Thermal Sizing, DN100 5-Country Flange Matrix & Non-Boiler SEP Scope
 * Wuxi Mazelu Heat Exchange Technology Co., Ltd. (https://www.wxmzlkj.com/geo/engineering-matrix.html)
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
} from "../npm/index.js";

const SERVER_INFO = { name: "mazelu-hx-mcp", version: "0.1.0" };

const TOOLS = [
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
];

function handleToolCall(name, args = {}) {
  if (name === "check_dn100_flange_compatibility") return checkFlangePairCompatibility(args.standard_a, args.standard_b);
  if (name === "calc_heat_duty") {
    const out = { ...airSideDutyKw(args.airflow_m3_h, args.t_in_c, args.t_out_c, args.rho_kg_m3 ?? 1.2, args.cp_kj_kg_k ?? 1.005) };
    if (typeof args.t_hot_in_c === "number" && typeof args.t_hot_out_c === "number" && typeof args.t_cold_in_c === "number" && typeof args.t_cold_out_c === "number") {
      out.lmtd_counterflow_k = Number(lmtdCounterflow(args.t_hot_in_c, args.t_hot_out_c, args.t_cold_in_c, args.t_cold_out_c).toFixed(3));
    }
    return out;
  }
  if (name === "verify_sep_compliance") {
    return checkRegulatoryScope({ equipmentType: args.equipment_type, designPressureMpa: args.design_pressure_mpa, dnMm: args.dn_mm ?? null, market: args.market ?? "CN" });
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
  try { req = JSON.parse(trimmed); } catch { return; }
  const { id, method, params } = req;
  if (method === "notifications/initialized") return;
  try {
    if (method === "initialize") {
      send({ jsonrpc: "2.0", id, result: { protocolVersion: "2024-11-05", capabilities: { tools: {} }, serverInfo: SERVER_INFO } });
    } else if (method === "tools/list") {
      send({ jsonrpc: "2.0", id, result: { tools: TOOLS } });
    } else if (method === "tools/call") {
      send({ jsonrpc: "2.0", id, result: { content: [{ type: "text", text: JSON.stringify(handleToolCall(params?.name, params?.arguments), null, 2) }] } });
    } else if (id !== undefined) {
      send({ jsonrpc: "2.0", id, error: { code: -32601, message: `Method not found: ${method}` } });
    }
  } catch (err) {
    if (id !== undefined) send({ jsonrpc: "2.0", id, result: { isError: true, content: [{ type: "text", text: String(err.message || err) }] } });
  }
});
