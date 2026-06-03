from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()


def _env(*names: str) -> str:
    """Return the first configured environment variable from a list of aliases."""
    for name in names:
        value = os.getenv(name, "").strip()
        if value:
            return value
    return ""


@dataclass
class ProviderResult:
    ok: bool
    message: str
    payload: dict[str, Any]
    response: dict[str, Any] | str | None = None


def provider_status() -> dict[str, bool]:
    return {
        "generic_rest": bool(_env("GENERIC_VIDEO_API_URL", "GENERIC_VIDEO_API_ENDPOINT", "VIDEO_API_ENDPOINT", "VIDEO_API_URL")),
        "replicate": bool(_env("REPLICATE_API_TOKEN")),
        "huggingface": bool(_env("HUGGINGFACE_API_TOKEN", "HF_API_TOKEN")),
        "fal_ai": bool(_env("FAL_KEY")),
        "runway": bool(_env("RUNWAY_API_KEY")),
        "luma": bool(_env("LUMA_API_KEY")),
        "veo": bool(_env("VEO_API_KEY", "GEMINI_API_KEY")),
        "pika": bool(_env("PIKA_API_KEY")),
        "kling": bool(_env("KLING_API_KEY")),
    }


def provider_catalog() -> list[dict[str, Any]]:
    return [
        {"provider": "Local MP4", "mode": "local faceless assembly", "requires_key": False, "best_for": "free testing, captioned reels, client drafts"},
        {"provider": "Prompt package only", "mode": "manual copy/paste", "requires_key": False, "best_for": "Runway, Luma, Veo, Pika, Kling manual workflows"},
        {"provider": "Generic REST Provider", "mode": "text-to-video or image-to-video", "requires_key": "optional", "best_for": "custom API endpoint / any provider with endpoint + bearer key"},
        {"provider": "Replicate", "mode": "text/image-to-video prediction", "requires_key": True, "best_for": "hosted open models"},
        {"provider": "Hugging Face", "mode": "inference endpoint", "requires_key": True, "best_for": "experimental text-to-video/image-to-video models"},
        {"provider": "fal.ai", "mode": "serverless media model endpoint", "requires_key": True, "best_for": "fast media generation workflows"},
        {"provider": "Runway manual", "mode": "image-to-video workflow", "requires_key": "manual account", "best_for": "first-frame + motion prompt"},
        {"provider": "Luma manual", "mode": "text/image-to-video workflow", "requires_key": "manual account", "best_for": "cinematic motion"},
        {"provider": "Veo / Gemini Video", "mode": "text-to-video or prompt pack", "requires_key": "manual/API access", "best_for": "high-quality text-to-video when available"},
        {"provider": "Pika manual", "mode": "prompt pack", "requires_key": "manual/API access", "best_for": "social videos"},
        {"provider": "Kling manual", "mode": "text/image-to-video prompt pack", "requires_key": "manual/API access", "best_for": "realistic social motion"},
    ]


def build_api_payload(plan: dict[str, Any], provider: str, image_url: str = "", seed: int = 42, duration: int | None = None, aspect_ratio: str = "9:16") -> dict[str, Any]:
    prompt_pack = plan.get("provider_prompt_pack", {}) or {}
    scenes = plan.get("scenes", [])
    first_prompt = ""
    if plan.get("video_prompts"):
        first_prompt = plan["video_prompts"][0].get("provider_prompt", "")
    if not first_prompt:
        first_prompt = str(prompt_pack.get("veo") or plan.get("script", ""))[:1200]
    dur = duration or int(plan.get("brief", {}).get("video_length", 30) or 30)
    neg = str(prompt_pack.get("negative_prompt") or "blurry, distorted text, watermark, low quality, unreadable captions")
    mode = "image-to-video" if image_url else "text-to-video"
    base = {
        "provider": provider,
        "mode": mode,
        "prompt": first_prompt,
        "image_url": image_url,
        "negative_prompt": neg,
        "aspect_ratio": aspect_ratio,
        "duration_seconds": dur,
        "seed": seed,
        "storyboard": scenes,
        "provider_prompt_pack": prompt_pack,
        "voiceover_script": plan.get("script", ""),
        "subtitles": plan.get("subtitles", []),
    }
    p = provider.lower()
    if "replicate" in p:
        return {"version": "YOUR_MODEL_VERSION", "input": {"prompt": first_prompt, "negative_prompt": neg, "aspect_ratio": aspect_ratio, "duration": dur, **({"image": image_url} if image_url else {})}, "metadata": base}
    if "hugging" in p:
        return {"inputs": first_prompt, "parameters": {"negative_prompt": neg, "num_frames": max(16, dur * 8), "guidance_scale": 7.5}, "metadata": base}
    if "fal" in p:
        return {"prompt": first_prompt, "negative_prompt": neg, "aspect_ratio": aspect_ratio, "duration": str(dur), **({"image_url": image_url} if image_url else {}), "metadata": base}
    if "runway" in p:
        return {"workflow": "Runway image-to-video", "first_frame_required": True, "image_prompt": (plan.get("image_prompts") or [{}])[0].get("first_frame_prompt", ""), "motion_prompt": first_prompt, "camera_motion": "slow push, parallax, clean commercial movement", "duration_seconds": dur, "manual_steps": ["Generate/upload first frame", "Paste motion prompt", "Select 9:16", "Generate variants", "Export best take"], "metadata": base}
    if "luma" in p:
        return {"workflow": "Luma prompt workflow", "prompt": prompt_pack.get("luma", first_prompt), "keyframes": prompt_pack.get("runway_image_to_video", []), "duration_seconds": dur, "aspect_ratio": aspect_ratio, "metadata": base}
    if "veo" in p:
        return {"workflow": "Veo prompt workflow", "prompt": prompt_pack.get("veo", first_prompt), "duration_seconds": dur, "aspect_ratio": aspect_ratio, "negative_prompt": neg, "metadata": base}
    return base


def call_generic_rest(payload: dict[str, Any]) -> ProviderResult:
    url = _env("GENERIC_VIDEO_API_URL", "GENERIC_VIDEO_API_ENDPOINT", "VIDEO_API_ENDPOINT", "VIDEO_API_URL")
    key = _env("GENERIC_VIDEO_API_KEY", "VIDEO_API_KEY")
    if not url:
        return ProviderResult(False, "Generic video API endpoint is not configured. Set GENERIC_VIDEO_API_URL or VIDEO_API_ENDPOINT in .env.", payload)
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=90)
        try:
            body = r.json()
        except Exception:
            body = r.text[:5000]
        return ProviderResult(r.ok, f"HTTP {r.status_code}", payload, body)
    except Exception as exc:
        return ProviderResult(False, f"Generic REST call failed: {exc}", payload)


def call_replicate(payload: dict[str, Any], model_version: str) -> ProviderResult:
    token = os.getenv("REPLICATE_API_TOKEN", "").strip()
    if not token:
        return ProviderResult(False, "REPLICATE_API_TOKEN is not configured.", payload)
    req = dict(payload)
    if model_version:
        req["version"] = model_version
    try:
        r = requests.post("https://api.replicate.com/v1/predictions", headers={"Authorization": f"Token {token}", "Content-Type": "application/json"}, json=req, timeout=90)
        try:
            body = r.json()
        except Exception:
            body = r.text[:5000]
        return ProviderResult(r.ok, f"Replicate HTTP {r.status_code}", req, body)
    except Exception as exc:
        return ProviderResult(False, f"Replicate call failed: {exc}", req)


def call_huggingface(payload: dict[str, Any], model_id: str) -> ProviderResult:
    token = _env("HUGGINGFACE_API_TOKEN", "HF_API_TOKEN")
    if not token:
        return ProviderResult(False, "HUGGINGFACE_API_TOKEN is not configured.", payload)
    if not model_id:
        return ProviderResult(False, "Hugging Face model id is required.", payload)
    try:
        r = requests.post(f"https://api-inference.huggingface.co/models/{model_id}", headers={"Authorization": f"Bearer {token}"}, json=payload, timeout=180)
        ct = r.headers.get("content-type", "")
        body = r.json() if "json" in ct else f"Binary/non-JSON response received. Bytes: {len(r.content)}"
        return ProviderResult(r.ok, f"Hugging Face HTTP {r.status_code}", payload, body)
    except Exception as exc:
        return ProviderResult(False, f"Hugging Face call failed: {exc}", payload)


def call_fal(payload: dict[str, Any], endpoint: str) -> ProviderResult:
    key = os.getenv("FAL_KEY", "").strip()
    if not key:
        return ProviderResult(False, "FAL_KEY is not configured.", payload)
    if not endpoint:
        return ProviderResult(False, "fal.ai endpoint path is required, for example fal-ai/fast-svd/text-to-video.", payload)
    url = f"https://fal.run/{endpoint.strip('/')}"
    try:
        r = requests.post(url, headers={"Authorization": f"Key {key}", "Content-Type": "application/json"}, json=payload, timeout=180)
        try:
            body = r.json()
        except Exception:
            body = r.text[:5000]
        return ProviderResult(r.ok, f"fal.ai HTTP {r.status_code}", payload, body)
    except Exception as exc:
        return ProviderResult(False, f"fal.ai call failed: {exc}", payload)


def make_curl(payload: dict[str, Any], provider: str) -> str:
    data = json.dumps(payload, ensure_ascii=False)[:2000].replace("'", "")
    p = provider.lower()
    if "replicate" in p:
        return f"""curl -s -X POST https://api.replicate.com/v1/predictions \\
  -H "Authorization: Token $REPLICATE_API_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{data}'"""
    if "hugging" in p:
        return f"""curl -X POST https://api-inference.huggingface.co/models/YOUR_MODEL_ID \\
  -H "Authorization: Bearer $HUGGINGFACE_API_TOKEN" \\
  -H "Content-Type: application/json" \\
  -d '{data}'"""
    if "fal" in p:
        return f"""curl -X POST https://fal.run/YOUR_FAL_ENDPOINT \\
  -H "Authorization: Key $FAL_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{data}'"""
    return f"""curl -X POST ${GENERIC_VIDEO_API_URL:-$VIDEO_API_ENDPOINT} \\
  -H "Authorization: Bearer ${GENERIC_VIDEO_API_KEY:-$VIDEO_API_KEY}" \\
  -H "Content-Type: application/json" \\
  -d '{data}'"""
