# ScrollSpark + Agnes API setup

This repository now contains a **server-side** Agnes Video 2.5 Flash proxy for Vercel.

## Safety defaults
- Video generation is **disabled by default**.
- The API key is read only from the server environment variable `AGNES_API_KEY`.
- Requests require a private `SCROLLSPARK_APP_TOKEN` header.
- The code pins the model to `agnes-video-2.5-flash` at `720P`; it does not expose the paid base model.
- No generation request is sent during deployment or setup.

## Deploy
1. Import this GitHub repository into Vercel and deploy the `agnes-api-integration` branch (or merge it after review).
2. In Vercel → Project → Settings → Environment Variables, add:
   - `AGNES_API_KEY`: your Agnes key (secret; never commit it)
   - `SCROLLSPARK_APP_TOKEN`: a long random private token you create
   - `AGNES_ALLOW_GENERATION`: leave unset or set to `false` initially
3. Redeploy after adding variables.

## Endpoints
- `POST /api/videos` with header `x-scrollspark-token: <SCROLLSPARK_APP_TOKEN>` and JSON body `{"prompt":"...","seconds":"8","aspect_ratio":"9:16"}`.
- `GET /api/videos/status?video_id=<ID>` with the same header.

To enable generation, first verify inside your Agnes account that `agnes-video-2.5-flash` is explicitly $0 for your account and that no paid credits or subscription will be consumed. Only then set `AGNES_ALLOW_GENERATION=true` and redeploy. A public promotional price can change, so the code intentionally does not enable generation automatically.

## Important limits
Agnes returns short clips (4–12 seconds per task). This API proxy does not yet create a complete 60-second story, join clips, add narration/subtitles, or publish to YouTube. Those are separate pipeline stages.
