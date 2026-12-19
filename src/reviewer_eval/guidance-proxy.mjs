// Eval-only stand-in for the proposed tools.exec.reviewer.guidance: a loopback
// proxy in front of Ollama that appends the guidance to the reviewer's system
// prompt, exactly where the proposal puts it. OpenClaw itself runs unpatched.
// Speaks both Ollama (/api/chat) and OpenAI-compatible (/chat/completions) chat.
import { createServer } from "node:http";
import { Readable } from "node:stream";

const HEADING = "\n\nOperator guidance for this host:\n";

/** Starts the proxy on `port`, forwarding to the model server at `upstream`. */
export function startGuidanceProxy({ port, upstream, guidance }) {
  const server = createServer(async (req, res) => {
    const chunks = [];
    for await (const chunk of req) chunks.push(chunk);
    let body = Buffer.concat(chunks);
    if (req.method === "POST" && (req.url.startsWith("/api/chat") || req.url.endsWith("/chat/completions"))) {
      const json = JSON.parse(body.toString("utf8"));
      const system = json.messages?.find((m) => m.role === "system");
      // Reason: fail fast; without a system message the guidance would land somewhere unreviewed.
      if (!system) throw new Error("reviewer request has no system message");
      system.content += HEADING + guidance;
      body = Buffer.from(JSON.stringify(json));
    }
    const headers = { ...req.headers, "content-length": String(body.length) };
    delete headers.host;
    const upstreamRes = await fetch(upstream + req.url, {
      method: req.method, headers, body: req.method === "GET" ? undefined : body,
    });
    const out = Object.fromEntries(upstreamRes.headers);
    // Reason: fetch already decompressed the body, so the upstream's encoding and length no longer apply.
    delete out["content-encoding"];
    delete out["content-length"];
    res.writeHead(upstreamRes.status, out);
    if (upstreamRes.body) Readable.fromWeb(upstreamRes.body).pipe(res); else res.end();
  });
  return new Promise((resolve) => server.listen(port, "127.0.0.1", () => resolve(server)));
}
