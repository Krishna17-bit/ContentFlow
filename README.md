# ContentFlow AI — Video & Social Content Automation Studio

ContentFlow AI is a local-first video and social content automation studio. It has two workflows in one tool:

1. **Free local faceless MP4 mode** — creates real vertical MP4 videos locally without Runway, Veo, Luma, or paid video-generation credits.
2. **Optional video API / prompt-pack mode** — prepares provider-ready prompts, payloads, cURL commands, and workflows for Replicate, Hugging Face, fal.ai, Generic REST APIs, Runway, Luma, Veo, Pika, Kling, and similar tools.

It is designed for freelancers, agencies, creators, founders, marketing teams, education teams, e-commerce brands, and social media operators who need a complete content production system instead of a simple prompt-to-video demo.

---

## Features

### Strategy and content planning

- campaign brief intake
- audience, niche, offer, CTA, tone, goal, and compliance notes
- viral hook generation
- hook scoring
- title options
- hashtag generation
- SEO pack
- campaign funnel
- distribution plan
- analytics plan

### Script and storyboard

- short voiceover script
- long-form script
- scene-by-scene storyboard
- scene timing
- on-screen text
- motion direction
- transitions
- asset requirements
- shot list
- edit decision list
- subtitle timing

### Mode 1 — Local faceless MP4 builder

- real local MP4 generation
- no paid video API needed
- 9:16 vertical formats
- 720x1280, 540x960, and 1080x1920 options
- animated scene cards
- uploaded background image support
- dark premium templates
- cinematic / grid / minimal templates
- text overlays
- scene progress bar
- watermark/footer
- brand name overlay
- optional safe-zone guide
- SRT export
- VTT export

### Local asset factory

- thumbnail PNG generation
- first-frame image ZIP generation
- shot list CSV
- EDL export
- B-roll suggestions
- image-to-video first-frame prompts
- Runway-style scene motion prompts

### Mode 2 — Optional API video studio

- provider-ready payloads
- text-to-video payloads
- image-to-video payloads
- cURL generation
- Generic REST endpoint support
- Replicate prediction support
- Hugging Face inference endpoint support
- fal.ai endpoint support
- Runway manual image-to-video workflow pack
- Luma manual prompt workflow pack
- Veo manual/API prompt pack
- Pika/Kling prompt pack
- provider catalog
- all-provider payload JSON export

### Prompt pack

- video prompts per scene
- first-frame image prompts
- thumbnail prompts
- motion prompts
- negative prompts
- provider-specific prompt packs
- Midjourney/first-frame prompt support

### Multi-platform repurposing

- LinkedIn post
- X/Twitter thread
- Instagram caption
- YouTube Shorts description
- TikTok caption angle
- carousel outline
- email newsletter
- blog outline
- landing page copy

### Ads and UGC

- UGC ad script
- influencer brief
- ad creative variants
- A/B creative testing matrix
- pain-point angle
- proof angle
- founder-led angle
- objection-handling angle

### Campaign and batch workflows

- 14-day content calendar
- campaign funnel map
- distribution plan
- analytics plan
- batch topic generation
- upload CSV of topics/products
- generate batch hooks, captions, thumbnail prompts, ad angles, and hashtag sets

### Brand QA and safety

- brand voice score
- brand strengths and risks
- safety/compliance checklist
- human review flags
- production checklist
- asset manifest

### Exports

- MP4 video
- thumbnail PNG
- first-frame ZIP
- SRT captions
- VTT captions
- EDL
- storyboard CSV
- calendar CSV
- ad variants CSV
- asset manifest CSV
- prompt pack JSON
- full creative package JSON
- creative brief Markdown
- full export ZIP

---

## Run locally

### Windows

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
streamlit run app.py
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

---

## Optional Gemini setup

The app works in local template mode without an API key. To enable richer AI strategy and writing, edit `.env`:

```env
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.5-pro
```

The UI does not show provider/model names.

---

## Two workflow modes

ContentFlow now shows a clear top-level selector before the campaign brief:

1. **Mode 1 — Local Faceless MP4 Builder**  
   Builds a real vertical MP4 locally using generated scripts, scene cards, captions, uploaded images/backgrounds, text overlays, watermark, templates, and simple animation. This mode needs no Runway, Veo, Luma, Replicate, or other paid video API credits.

2. **Mode 2 — Text/Image-to-Video API Workflow**  
   For users who already have video API access or credits. This mode generates text-to-video and image-to-video provider payloads, cURL commands, and prompt packs for Generic REST, Replicate, Hugging Face, fal.ai, Runway-style, Luma-style, Veo/Gemini Video, Pika, Kling, and similar tools.

3. **Both Modes — Local MP4 + API Prompt Pack**  
   Best agency workflow: create a free local MP4 draft and also export prompt packs/payloads for high-end video providers.

---

## Optional video/API provider setup

These are optional. The local MP4 builder does not need them. Add only the providers you actually use.

```env
# Generic REST video provider
VIDEO_API_PROVIDER=generic
VIDEO_API_ENDPOINT=
VIDEO_API_URL=
VIDEO_API_KEY=
GENERIC_VIDEO_API_URL=
GENERIC_VIDEO_API_ENDPOINT=
GENERIC_VIDEO_API_KEY=

# Replicate
REPLICATE_API_TOKEN=
REPLICATE_MODEL=
REPLICATE_MODEL_VERSION=

# Hugging Face Inference API / Endpoint
HF_API_TOKEN=
HF_VIDEO_ENDPOINT=
HF_VIDEO_MODEL=
HUGGINGFACE_API_TOKEN=

# fal.ai
FAL_KEY=
FAL_VIDEO_MODEL=
FAL_VIDEO_ENDPOINT=

# Runway image-to-video / video workflows
RUNWAY_API_KEY=
RUNWAY_VIDEO_MODEL=
RUNWAY_API_ENDPOINT=

# Luma
LUMA_API_KEY=
LUMA_VIDEO_MODEL=
LUMA_API_ENDPOINT=

# Google Veo / Gemini Video
VEO_API_KEY=
VEO_MODEL=veo-3.1-lite-generate-preview
VEO_API_ENDPOINT=

# Pika
PIKA_API_KEY=
PIKA_VIDEO_MODEL=
PIKA_API_ENDPOINT=

# Kling
KLING_API_KEY=
KLING_VIDEO_MODEL=
KLING_API_ENDPOINT=
```

Runway/Luma/Veo/Pika/Kling workflows can be used as prompt-pack/manual-workflow exports if the provider API is not configured. The app will not spend paid provider credits unless the user explicitly presses an API call button and has configured keys.

---

## Quick test

1. Run the app.
2. Choose **Mode 1 — Local Faceless MP4 Builder** at the top.
3. Keep the default topic or enter your own.
4. Click **Generate full content system**.
5. Open **Mode 1 Local MP4**.
6. Click **Build local MP4** to create a real video locally.
7. Open **Local Asset Factory** and generate thumbnail / first frames.
8. Switch to **Mode 2 API Studio** to inspect text-to-video and image-to-video payloads.
9. Open **Export Center** and download the full ZIP.

---

## Suggested repo name

```text
ContentFlow-AI
```

## Suggested GitHub description

```text
AI video and social content automation studio for local faceless MP4 generation, scripts, storyboards, prompt packs, captions, campaign calendars, ad variants, batch content, and optional video API workflows.
```

---

## Safety note

Do not commit `.env`, API keys, paid provider tokens, or private client data. The `.gitignore` protects `.env`, `.venv`, outputs, and logs.
