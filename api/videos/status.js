// Poll an Agnes Video 2.5 Flash task. No generation is triggered here.
const MODEL = "agnes-video-2.5-flash";
const BASE = "https://apihub.agnes-ai.com";

module.exports = async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET");
    return res.status(405).json({ error: "Method not allowed" });
  }
  const expected = process.env.SCROLLSPARK_APP_TOKEN;
  const supplied = req.headers["x-scrollspark-token"];
  if (!expected || !supplied || supplied !== expected) {
    return res.status(401).json({ error: "Unauthorized" });
  }
  const videoId = typeof req.query.video_id === "string" ? req.query.video_id : "";
  if (!/^[A-Za-z0-9_-]{4,200}$/.test(videoId)) {
    return res.status(400).json({ error: "A valid video_id is required." });
  }
  const apiKey = process.env.AGNES_API_KEY;
  if (!apiKey) return res.status(503).json({ error: "AGNES_API_KEY is not configured on the server." });

  try {
    const url = BASE + "/agnesapi?video_id=" + encodeURIComponent(videoId) +
      "&model_name=" + encodeURIComponent(MODEL);
    const upstream = await fetch(url, {
      headers: { "Authorization": "Bearer " + apiKey }
    });
    const data = await upstream.json().catch(() => ({}));
    if (!upstream.ok) {
      return res.status(upstream.status).json({
        error: data.error?.message || data.message || "Agnes status request failed."
      });
    }
    return res.status(200).json({
      model: MODEL,
      video_id: data.video_id || videoId,
      status: data.status || "unknown",
      progress: data.progress ?? null,
      url: data.status === "completed" ? (data.url || null) : null,
      error: data.status === "failed" ? (data.error || "Generation failed.") : null
    });
  } catch (error) {
    return res.status(502).json({ error: "Could not reach Agnes API." });
  }
};
