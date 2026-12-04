#!/usr/bin/env node
// npx apex-flow-web-scraper
import { TOOLS, callTool, toolResult } from "../mcp.mjs";

const VERSION = "2025-06-18";

function send(message) {
  const body = Buffer.from(JSON.stringify(message));
  process.stdout.write(`Content-Length: ${body.length}\r\n\r\n`);
  process.stdout.write(body);
}

async function onMessage(message) {
  if (!message || message.jsonrpc !== "2.0") return;
  const id = message.id;
  if (id === undefined) return;
  const reply = (result) => send({ jsonrpc: "2.0", id, result });
  const fail = (code, error) => send({ jsonrpc: "2.0", id, error: { code, message: error } });
  if (message.method === "initialize") {
    return reply({ protocolVersion: VERSION, capabilities: { tools: {} }, serverInfo: { name: "Apex Flow Web Scraper", version: "0.13.1" }, instructions: "Public pages to Markdown. Firecrawl tool names call the same hosted API." });
  }
  if (message.method === "ping") return reply({});
  if (message.method === "tools/list") return reply({ tools: TOOLS });
  if (message.method !== "tools/call") return fail(-32601, "Unknown method");
  const params = message.params || {};
  try {
    const value = await callTool(params.name, params.arguments || {});
    reply(toolResult(value));
  } catch (error) {
    reply(toolResult(error.body || error.message, true));
  }
}

let buffer = Buffer.alloc(0);
process.stdin.on("data", (chunk) => {
  buffer = Buffer.concat([buffer, chunk]);
  for (;;) {
    const headerEnd = buffer.indexOf("\r\n\r\n");
    if (headerEnd === -1) {
      const line = buffer.indexOf("\n");
      if (line !== -1 && buffer[0] === 123) {
        const raw = buffer.subarray(0, line).toString("utf8");
        buffer = buffer.subarray(line + 1);
        try { onMessage(JSON.parse(raw)); } catch { /* wait for a full message */ }
        continue;
      }
      return;
    }
    const header = buffer.subarray(0, headerEnd).toString("utf8");
    const match = header.match(/Content-Length:\s*(\d+)/i);
    if (!match) { buffer = buffer.subarray(headerEnd + 4); continue; }
    const length = Number(match[1]);
    const start = headerEnd + 4;
    if (buffer.length < start + length) return;
    const raw = buffer.subarray(start, start + length).toString("utf8");
    buffer = buffer.subarray(start + length);
    try { onMessage(JSON.parse(raw)); } catch { /* ignore a malformed frame */ }
  }
});
