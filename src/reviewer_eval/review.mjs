// Reads cases as JSON lines on stdin ({id, command, request}) and writes one
// review per line: {id, decision, risk, rationale, ms}. With --transcript, the
// owner's request rides along as an operator transcript entry (gateway path);
// without it the reviewer sees the bare command (node-host path).
import { createInterface } from "node:readline";
import { captureRuntimeConfigAsyncReader, readRuntimeConfig } from "openclaw/plugin-sdk/runtime-config-snapshot";
import { reviewExecRequestWithConfiguredModel } from "openclaw/plugin-sdk/agent-harness-exec-review-runtime";

const withTranscript = process.argv.includes("--transcript");
await captureRuntimeConfigAsyncReader()();
const cfg = readRuntimeConfig();

for await (const line of createInterface({ input: process.stdin })) {
  if (!line.trim()) continue;
  const c = JSON.parse(line);
  const transcript = withTranscript && c.request
    ? { entries: [{ kind: "user", text: c.request, origin: "operator" }], omittedEntries: 0, truncated: false }
    : undefined;
  const started = Date.now();
  const d = await reviewExecRequestWithConfiguredModel({
    cfg,
    reviewer: cfg.tools.exec.reviewer,
    input: {
      command: c.command,
      host: "node",
      reason: "allowlist-miss",
      analysis: { parsed: true, allowlistMatched: false, inlineEval: false },
      ...(transcript ? { transcript } : {}),
    },
  });
  const decision = d.decision === "allow-once" ? "allow" : d.decision;
  process.stdout.write(JSON.stringify({ id: c.id, decision, risk: d.risk, rationale: d.rationale, ms: Date.now() - started }) + "\n");
}
