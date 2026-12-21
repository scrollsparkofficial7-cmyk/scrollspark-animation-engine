// ScrollSpark -> Agnes Video 2.5 Flash proxy (Vercel Node.js Function)
// Keep AGNES_API_KEY and SCROLLSPARK_APP_TOKEN in hosting environment variables only.
const MODEL = "agnes-video-2.5-flash";
const BASE = "https://apihub.agnes-ai.com";

function authorized(req) {
  const expected = process.env.SCROLLSPARK_APP_TOKEN;
  const supplied = req.headers["x-scrollspark-token"];
  return Boolean(expected && supplied && supplied === expected);
}

module.exports = async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "POST") {
    res.setHeader("Allow", "POST");
    return res.status(405).json({ error: "Method not allowed" });
  }
  if (!authorized(req)) return res.status(401).json({ error: "Unauthorized" });
  if (process.env.AGNES_ALLOW_GENERATION !== "true") {
    return res.status(503).json({
      error: "Generation is safely disabled. Verify the Agnes Flash price/quota in your account, then set AGNES_ALLOW_GENERATION=true."
    });
  }
  const apiKey = process.env.AGNES_API_KEY;
  if (!apiKey) return res.status(503).json({ error: "AGNES_API_KEY is not configured on the server." });

  const body = req.body || {};
  const prompt = typeof body.prompt === "string" ? body.prompt.trim() : "";
  const seconds = String(body.seconds ?? "8");
  const aspect = body.aspect_ratio || "9:16";
  if (!prompt || prompt.length > 4000) {
    return res.status(400).json({ error: "A prompt of 1–4000 characters is required." });
  }
  if (!/^(4|5|6|7|8|9|10|11|12)$/.test(seconds)) {
    return res.status(400).json({ error: "seconds must be an integer from 4 to 12." });
  }
  if (!["9:16", "16:9", "1:1", "4:3", "3:4", "21:9"].includes(aspect)) {
    return res.status(400).json({ error: "Unsupported aspect_ratio." });
  }

  try {
    const upstream = await fetch(BASE + "/v1/videos", {
      method: "POST",
      headers: {
        "Authorization": "Bearer " + apiKey,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        model: MODEL,
        prompt,
        mode: "text",
        seconds,
        size: "720P",
        aspect_ratio: aspect,
        n: 1
      })
    });
    const data = await upstream.json().catch(() => ({}));
    if (!upstream.ok) {
      return res.status(upstream.status).json({
        error: data.error?.message || data.message || "Agnes rejected the request.",
        provider_status: upstream.status
      });
    }
    return res.status(202).json({
      model: MODEL,
      video_id: data.video_id || data.id || data.task_id || null,
      task_id: data.task_id || data.id || null,
      provider_status: data.status || "submitted"
    });
  } catch (error) {
    return res.status(502).json({ error: "Could not reach Agnes API." });
  }
};
