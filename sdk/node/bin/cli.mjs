#!/usr/bin/env node
/** `npx apex-scraper init` writes MCP config and a skill file for Claude Code, Cursor, Codex, and Gemini CLI. */
import { mkdirSync, readFileSync, writeFileSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";

const URL = "https://webscraper.apexflowlabs.com/v1/mcp";
const SKILL = `---
name: apex-flow-scraper
description: Read public web pages as Markdown with Apex Flow Web Scraper.
---

# Apex Flow Web Scraper

Remote MCP: ${URL}
Authorization: Bearer $APEX_SCRAPER_API_KEY
Skill and pricing: https://webscraper.apexflowlabs.com/SKILL.md
Signup without a browser: https://webscraper.apexflowlabs.com/auth.md
`;

function readJson(path, fallback) {
  if (!existsSync(path)) return fallback;
  try { return JSON.parse(readFileSync(path, "utf8")); } catch { return fallback; }
}

function writeJson(path, value) {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, JSON.stringify(value, null, 2) + "\n");
}

export function init(root) {
  const header = { Authorization: "Bearer ${APEX_SCRAPER_API_KEY}" };
  const http = { type: "http", url: URL, headers: header };
  const claude = readJson(join(root, ".mcp.json"), { mcpServers: {} });
  claude.mcpServers = claude.mcpServers || {};
  claude.mcpServers["apex-scraper"] = http;
  writeJson(join(root, ".mcp.json"), claude);

  const cursor = readJson(join(root, ".cursor/mcp.json"), { mcpServers: {} });
  cursor.mcpServers = cursor.mcpServers || {};
  cursor.mcpServers["apex-scraper"] = { url: URL, headers: header };
  writeJson(join(root, ".cursor/mcp.json"), cursor);

  mkdirSync(join(root, ".codex"), { recursive: true });
  writeFileSync(join(root, ".codex/config.toml"), `[mcp_servers.apex-scraper]\nurl = "${URL}"\nhttp_headers = { Authorization = "Bearer \${APEX_SCRAPER_API_KEY}" }\n`);

  const gemini = readJson(join(root, ".gemini/settings.json"), { mcpServers: {} });
  gemini.mcpServers = gemini.mcpServers || {};
  gemini.mcpServers["apex-scraper"] = http;
  writeJson(join(root, ".gemini/settings.json"), gemini);

  const skillPath = join(root, "SKILL.md");
  if (!existsSync(skillPath)) writeFileSync(skillPath, SKILL);
  return [" .mcp.json", ".cursor/mcp.json", ".codex/config.toml", ".gemini/settings.json", "SKILL.md"];
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const command = process.argv[2];
  if (command !== "init") {
    process.stderr.write("Usage: apex-scraper init\n");
    process.exit(1);
  }
  const wrote = init(process.cwd());
  process.stdout.write("Wrote " + wrote.join(", ") + "\n");
}
