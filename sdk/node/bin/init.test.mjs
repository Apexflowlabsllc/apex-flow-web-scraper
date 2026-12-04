import assert from "node:assert/strict";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import test from "node:test";
import { init } from "./cli.mjs";

test("init writes the four agent configs", () => {
  const root = mkdtempSync(join(tmpdir(), "apex-init-"));
  init(root);
  const claude = JSON.parse(readFileSync(join(root, ".mcp.json"), "utf8"));
  const cursor = JSON.parse(readFileSync(join(root, ".cursor/mcp.json"), "utf8"));
  const gemini = JSON.parse(readFileSync(join(root, ".gemini/settings.json"), "utf8"));
  const codex = readFileSync(join(root, ".codex/config.toml"), "utf8");
  assert.equal(claude.mcpServers["apex-scraper"].url, "https://webscraper.apexflowlabs.com/v1/mcp");
  assert.equal(cursor.mcpServers["apex-scraper"].url, "https://webscraper.apexflowlabs.com/v1/mcp");
  assert.equal(gemini.mcpServers["apex-scraper"].url, "https://webscraper.apexflowlabs.com/v1/mcp");
  assert.match(codex, /mcp_servers\.apex-scraper/);
  assert.match(readFileSync(join(root, "SKILL.md"), "utf8"), /auth\.md/);
});
