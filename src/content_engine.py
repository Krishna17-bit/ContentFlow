from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from typing import Any

import pandas as pd

from src.ai_client import AITextClient


@dataclass
class CreativeBrief:
    topic: str
    platform: str
    audience: str
    tone: str
    video_length: int
    brand_voice: str
    goal: str
    product_or_offer: str
    call_to_action: str
    niche: str = "general"
    keywords: str = ""
    competitor_style: str = ""
    compliance_notes: str = "avoid unsupported claims"
    offer_details: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ContentPlan:
    brief: CreativeBrief
    hooks: list[dict[str, Any]] = field(default_factory=list)
    script: str = ""
    long_form_script: str = ""
    scenes: list[dict[str, Any]] = field(default_factory=list)
    subtitles: list[dict[str, Any]] = field(default_factory=list)
    video_prompts: list[dict[str, Any]] = field(default_factory=list)
    image_prompts: list[dict[str, Any]] = field(default_factory=list)
    broll_suggestions: list[dict[str, Any]] = field(default_factory=list)
    thumbnail_prompt: str = ""
    titles: list[str] = field(default_factory=list)
    descriptions: dict[str, str] = field(default_factory=dict)
    hashtags: list[str] = field(default_factory=list)
    repurposed_posts: dict[str, str] = field(default_factory=dict)
    carousel_slides: list[dict[str, Any]] = field(default_factory=list)
    email_newsletter: str = ""
    blog_outline: list[str] = field(default_factory=list)
    landing_page_copy: dict[str, str] = field(default_factory=dict)
    content_calendar: list[dict[str, Any]] = field(default_factory=list)
    campaign_funnel: list[dict[str, Any]] = field(default_factory=list)
    ad_variants: list[dict[str, Any]] = field(default_factory=list)
    ugc_script: str = ""
    influencer_brief: str = ""
    creative_testing_matrix: list[dict[str, Any]] = field(default_factory=list)
    brand_voice_score: dict[str, Any] = field(default_factory=dict)
    provider_prompt_pack: dict[str, Any] = field(default_factory=dict)
    shot_list: list[dict[str, Any]] = field(default_factory=list)
    production_checklist: list[str] = field(default_factory=list)
    distribution_plan: list[dict[str, Any]] = field(default_factory=list)
    analytics_plan: list[dict[str, Any]] = field(default_factory=list)
    seo_pack: dict[str, Any] = field(default_factory=dict)
    safety_check: dict[str, Any] = field(default_factory=dict)
    asset_manifest: list[dict[str, Any]] = field(default_factory=list)
    edit_decision_list: list[dict[str, Any]] = field(default_factory=list)
    ai_warning: str = ""
    raw_ai_output: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["brief"] = self.brief.to_dict()
        return data


def _chunks(text: str, max_words: int = 10) -> list[str]:
    words = [w for w in str(text).replace("\n", " ").split() if w]
    out = []
    for i in range(0, len(words), max_words):
        out.append(" ".join(words[i : i + max_words]))
    return out or [str(text)[:80]]


def _duration_scenes(length: int, n: int) -> list[tuple[float, float]]:
    n = max(3, min(12, n))
    seg = max(2.0, float(length) / n)
    spans = []
    t = 0.0
    for i in range(n):
        end = min(float(length), t + seg)
        if i == n - 1:
            end = float(length)
        spans.append((round(t, 1), round(max(t + 1.5, end), 1)))
        t = end
    return spans


def make_hashtags(topic: str, platform: str, niche: str = "") -> list[str]:
    words = [w.strip("#,.!?:;()[]{}\"'").lower() for w in f"{topic} {niche}".split() if len(w) > 2]
    base = ["#ai", "#content", "#automation", "#marketing", "#shorts"]
    if "linkedin" in platform.lower():
        base = ["#business", "#innovation", "#strategy", "#growth", "#ai"]
    if "tiktok" in platform.lower():
        base = ["#tiktok", "#fyp", "#learnontiktok", "#creator", "#viral"]
    topic_tags = ["#" + w.replace("-", "") for w in words[:8]]
    return list(dict.fromkeys(topic_tags + base))[:18]


def fallback_plan(brief: CreativeBrief) -> ContentPlan:
    topic = brief.topic.strip() or "your offer"
    audience = brief.audience.strip() or "busy decision-makers"
    offer = brief.product_or_offer.strip() or topic
    cta = brief.call_to_action.strip() or "Learn more"
    length = int(brief.video_length or 45)

    hook_templates = [
        (94, f"Most {audience.split(',')[0]} miss this about {topic}."),
        (91, f"If you care about {topic}, watch this before your next decision."),
        (88, f"Here is the simple way to understand {topic} in under {length} seconds."),
        (86, f"This is why {offer} is becoming harder to ignore."),
        (83, f"Three signs your current approach to {topic} is already outdated."),
        (80, f"The hidden cost of ignoring {topic} is bigger than you think."),
    ]
    hooks = [
        {"rank": i + 1, "score": s, "hook": h, "angle": a, "why": "Clear pain/curiosity/benefit in the first two seconds."}
        for i, ((s, h), a) in enumerate(zip(hook_templates, ["curiosity", "risk", "education", "trend", "diagnostic", "cost"]))
    ]
    spans = _duration_scenes(length, 7 if length <= 60 else 10)
    scene_ideas = [
        ("Pattern interrupt", hooks[0]["hook"], "Fast zoom into bold title text; subtle blue glow."),
        ("Problem", f"Most teams treat {topic} like a side task.", "Show messy notes, dashboards, or scattered content blocks."),
        ("Consequence", "That creates slow execution, weak consistency, and missed opportunities.", "Split screen: manual workflow vs automated system."),
        ("Solution", f"{offer} turns the idea into a repeatable workflow.", "Clean timeline cards appear one by one."),
        ("Proof / mechanism", "Script, storyboard, prompt pack, captions, calendar, and exports come from one brief.", "Show connected modules flowing into a final package."),
        ("Objection handling", "You do not need paid video credits to test the local faceless mode.", "Show local MP4 card and provider prompt pack card."),
        ("CTA", cta, "End card with button-style CTA and brand line."),
    ]
    scenes = []
    subtitles = []
    video_prompts = []
    image_prompts = []
    broll = []
    shot_list = []
    edl = []
    for i, (start, end) in enumerate(spans, 1):
        idea = scene_ideas[min(i - 1, len(scene_ideas) - 1)]
        visual, voice, motion = idea
        scene = {
            "scene": i,
            "start": start,
            "end": end,
            "purpose": visual,
            "visual": visual,
            "onscreen_text": voice[:90],
            "voiceover": voice,
            "motion": motion,
            "transition": "quick push" if i < len(spans) else "fade out",
            "asset_needed": "background image/video + text overlay",
            "safe_zone_note": "Keep key text centered inside 9:16 safe area.",
        }
        scenes.append(scene)
        subtitles.append({"index": i, "start": start, "end": end, "text": voice})
        video_prompts.append({
            "scene": i,
            "provider_prompt": f"Vertical 9:16 {brief.tone} video scene about {topic}. Visual: {visual}. On-screen text: {voice}. Camera motion: {motion}. Premium cinematic lighting, clean composition, no unreadable text.",
            "camera": "slow push-in" if i % 2 else "side parallax",
            "motion": motion,
            "negative_prompt": "blurry, low quality, distorted hands, unreadable captions, watermark, extra logos, noisy background",
            "runway_image_to_video_note": "Use the matching first-frame image prompt, then paste this as the motion prompt.",
        })
        image_prompts.append({
            "scene": i,
            "first_frame_prompt": f"Premium vertical first frame for {topic}; {visual}; clean cinematic lighting, high contrast, room for captions, no text artifacts.",
            "thumbnail_variant": f"Bold thumbnail concept: {voice[:60]}",
        })
        broll.append({"scene": i, "suggestion": f"Stock-style b-roll for {visual.lower()}: hands, screens, product use, audience reaction, clean transitions."})
        shot_list.append({"scene": i, "shot_type": "9:16 close/medium", "camera": video_prompts[-1]["camera"], "props": "brand colors, laptop/phone/mock product", "notes": motion})
        edl.append({"scene": i, "start": start, "end": end, "track": "V1/A1", "edit": scene["transition"], "caption": voice[:80]})

    script = " ".join([s["voiceover"] for s in scenes])
    titles = [
        f"{topic}: The 45-Second Breakdown",
        f"Why {topic} Matters Now",
        f"Stop Doing {topic} Manually",
        f"A Smarter Way to Handle {topic}",
        f"The {topic} Workflow Most Teams Need",
    ]
    descriptions = {
        "youtube": f"A quick breakdown of {topic}, why it matters, and how {offer} helps. {cta}.",
        "instagram": f"{topic} made simple. Save this workflow and {cta.lower()}.",
        "linkedin": f"Most teams do not need more content ideas; they need a repeatable system. This video shows how {topic} can be turned into a structured workflow.",
        "tiktok": f"Quick guide to {topic}. Watch till the end for the workflow.",
        "x_thread": f"Thread: why {topic} matters and how to turn it into a repeatable content system.",
    }
    repurposed_posts = {
        "linkedin_post": f"Most teams overcomplicate {topic}. The real gap is not ideas — it is execution. A strong workflow turns one brief into scripts, storyboards, captions, prompts, calendars, and exports. That is the difference between random posting and a content system.",
        "x_thread": "\n".join([f"{i+1}/ {line}" for i, line in enumerate([hooks[0]["hook"], "A good content workflow starts with the audience, not the tool.", "Then it maps hooks, scenes, proof, CTA, prompt pack, and distribution.", f"CTA: {cta}"])]),
        "instagram_caption": f"One idea. Full content system. {cta}.\n\n" + " ".join(make_hashtags(topic, brief.platform, brief.niche)[:10]),
        "youtube_short_description": descriptions["youtube"],
        "carousel_outline": "Slide 1: Hook\nSlide 2: Problem\nSlide 3: Hidden cost\nSlide 4: Workflow\nSlide 5: Proof\nSlide 6: CTA",
        "email_intro": f"Subject: A faster way to handle {topic}\n\nHi — I put together a simple workflow showing how {topic} can become a repeatable content system. {cta}.",
    }
    calendar = []
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    assets = ["Short video", "LinkedIn post", "Carousel", "UGC ad", "X thread", "Story poll", "Case-study post"]
    for i in range(14):
        calendar.append({"day": days[i % 7], "asset": assets[i % len(assets)], "topic": topic if i < 7 else f"{topic} variation {i-6}", "platform": [brief.platform, "LinkedIn", "Instagram", "X/Twitter"][i % 4], "goal": brief.goal, "cta": cta, "status": "draft"})
    ad_variants = [
        {"variant": "A", "angle": "pain-point", "hook": hooks[0]["hook"], "body": f"Manual {topic} costs time and consistency. Use a structured content workflow.", "cta": cta},
        {"variant": "B", "angle": "proof", "hook": f"One brief can become ten assets for {audience}.", "body": "Generate scripts, storyboards, prompts, captions, and calendars from one place.", "cta": cta},
        {"variant": "C", "angle": "founder-led", "hook": f"Here is what I would build if I had to scale {topic} this week.", "body": "Start with audience and CTA, then generate platform-specific assets.", "cta": cta},
        {"variant": "D", "angle": "objection", "hook": "You do not need paid video API credits to start.", "body": "Use local faceless MP4 generation first, then move high-value scenes to Runway/Luma/Veo.", "cta": cta},
    ]
    provider_pack = {
        "veo": f"Create a {length}s vertical 9:16 {brief.tone} video about {topic}. Use cinematic cuts, clear story progression, premium educational feel, and end with: {cta}.",
        "runway_image_to_video": [{"scene": s["scene"], "first_frame": image_prompts[i]["first_frame_prompt"], "motion_prompt": video_prompts[i]["provider_prompt"]} for i, s in enumerate(scenes)],
        "luma": f"Vertical 9:16 cinematic scene sequence about {topic}, clean motion, realistic lighting, no text artifacts, smooth camera movement.",
        "pika": f"Short social video prompt: {topic}. Style: {brief.tone}. Hook: {hooks[0]['hook']}. CTA: {cta}.",
        "kling": f"High-quality vertical commercial style short about {offer}, with smooth realistic camera movement and strong emotional hook.",
        "midjourney_first_frames": [x["first_frame_prompt"] for x in image_prompts],
        "negative_prompt": "low quality, watermark, unreadable text, extra fingers, distorted face, noisy image, bad anatomy, off-brand colors",
    }
    carousel = [
        {"slide": 1, "headline": hooks[0]["hook"], "body": "Start with the pain point."},
        {"slide": 2, "headline": "The problem", "body": f"Most teams treat {topic} as random content, not a system."},
        {"slide": 3, "headline": "The workflow", "body": "Brief → hooks → script → storyboard → prompts → calendar → exports."},
        {"slide": 4, "headline": "The benefit", "body": "Consistent output, faster execution, better testing."},
        {"slide": 5, "headline": "Next step", "body": cta},
    ]
    campaign_funnel = [
        {"stage": "awareness", "asset": "short video + hook variants", "metric": "watch time, hook retention"},
        {"stage": "consideration", "asset": "carousel + LinkedIn post", "metric": "saves, comments, clicks"},
        {"stage": "conversion", "asset": "UGC ad + landing page copy", "metric": "CTR, lead rate, demo bookings"},
        {"stage": "retention", "asset": "email/newsletter", "metric": "reply rate, repeat engagement"},
    ]
    testing_matrix = []
    for hook in hooks[:4]:
        for visual in ["founder talking head", "faceless b-roll", "animated cards"]:
            testing_matrix.append({"hook": hook["hook"], "visual_style": visual, "cta": cta, "test_metric": "3-sec hold + CTR"})
    production_checklist = [
        "First two seconds contain a clear hook.",
        "On-screen text is readable on mobile.",
        "Every claim is supported or phrased as opinion.",
        "No generated-video prompt asks for unreadable text inside the clip.",
        "CTA appears in final scene and caption.",
        "Subtitle SRT is exported.",
        "Prompt pack includes image-to-video instructions for Runway-style tools.",
        "A/B hooks and creative variants are ready for testing.",
        "Brand voice score is reviewed before publishing.",
        "Export ZIP includes storyboard, prompts, calendar, captions, and assets.",
    ]
    distribution_plan = [
        {"platform": "Instagram Reels", "format": "9:16 short", "posting_note": "Use strong cover text, pin CTA comment."},
        {"platform": "YouTube Shorts", "format": "9:16 short", "posting_note": "Use keyword title and description."},
        {"platform": "LinkedIn", "format": "native video + text post", "posting_note": "Lead with business insight, avoid hype."},
        {"platform": "X/Twitter", "format": "thread", "posting_note": "Break workflow into steps."},
    ]
    analytics_plan = [
        {"metric": "hook retention", "target": ">70% through 3 seconds", "action_if_low": "Rewrite first line and reduce intro."},
        {"metric": "average watch time", "target": ">45% of video length", "action_if_low": "Shorten scenes and increase visual changes."},
        {"metric": "CTR", "target": "improving week over week", "action_if_low": "Test CTA placement and offer clarity."},
        {"metric": "saves/shares", "target": "stronger than baseline", "action_if_low": "Add checklist or practical template."},
    ]
    seo_pack = {"keywords": [topic, offer, brief.goal, brief.niche, "AI video automation"], "youtube_tags": make_hashtags(topic, "youtube", brief.niche), "title_formula": "Outcome + audience + time frame", "description_formula": "Problem → solution → proof → CTA"}
    safety = {"risk_level": "medium" if any(w in topic.lower() for w in ["health", "finance", "legal", "investment"]) else "low", "checks": ["avoid unsupported claims", "avoid fake testimonials", "review brand/legal requirements", brief.compliance_notes], "human_review_required": True}
    assets = [
        {"asset": "vertical_mp4", "status": "created in local mode after render", "notes": "9:16 faceless video"},
        {"asset": "srt_captions", "status": "ready", "notes": "subtitle timing"},
        {"asset": "prompt_pack", "status": "ready", "notes": "for Veo/Runway/Luma/Pika/Kling"},
        {"asset": "calendar_csv", "status": "ready", "notes": "Notion/social scheduler friendly"},
        {"asset": "creative_brief_md", "status": "ready", "notes": "client-ready delivery"},
    ]

    return ContentPlan(
        brief=brief,
        hooks=hooks,
        script=script,
        long_form_script=f"Intro: {hooks[0]['hook']}\n\nProblem: Manual execution around {topic} creates inconsistent output.\n\nSolution: Use a repeatable workflow for strategy, scripting, prompting, publishing, and reporting.\n\nCTA: {cta}",
        scenes=scenes,
        subtitles=subtitles,
        video_prompts=video_prompts,
        image_prompts=image_prompts,
        broll_suggestions=broll,
        thumbnail_prompt=f"High-contrast vertical thumbnail for {topic}; bold central object, clean premium background, emotional curiosity, no small text.",
        titles=titles,
        descriptions=descriptions,
        hashtags=make_hashtags(topic, brief.platform, brief.niche),
        repurposed_posts=repurposed_posts,
        carousel_slides=carousel,
        email_newsletter=repurposed_posts["email_intro"],
        blog_outline=["Hook", "Problem", "Why it matters", "The workflow", "Examples", "CTA"],
        landing_page_copy={"hero": hooks[0]["hook"], "subhero": f"Turn {topic} into a repeatable content and video workflow.", "cta": cta, "proof_blocks": "Scripts, prompts, MP4, calendar, exports."},
        content_calendar=calendar,
        campaign_funnel=campaign_funnel,
        ad_variants=ad_variants,
        ugc_script=f"Creator: I used to overthink {topic}. Then I started using a simple workflow: brief, hooks, storyboard, captions, prompts, and calendar. Now one idea becomes a full campaign. {cta}.",
        influencer_brief=f"Create a 30-60s vertical video explaining {topic} to {audience}. Keep it natural, show the pain, demonstrate the workflow, and end with: {cta}.",
        creative_testing_matrix=testing_matrix,
        brand_voice_score={"score": 86, "strengths": ["clear", "practical", "audience-aware"], "risks": ["review claims", "avoid overpromising"], "rewrite_tip": "Make the CTA more specific if conversion is the goal."},
        provider_prompt_pack=provider_pack,
        shot_list=shot_list,
        production_checklist=production_checklist,
        distribution_plan=distribution_plan,
        analytics_plan=analytics_plan,
        seo_pack=seo_pack,
        safety_check=safety,
        asset_manifest=assets,
        edit_decision_list=edl,
    )


def _schema_keys() -> str:
    return """
Return valid JSON with these keys:
hooks, script, long_form_script, scenes, subtitles, video_prompts, image_prompts, broll_suggestions, thumbnail_prompt, titles, descriptions, hashtags, repurposed_posts, carousel_slides, email_newsletter, blog_outline, landing_page_copy, content_calendar, campaign_funnel, ad_variants, ugc_script, influencer_brief, creative_testing_matrix, brand_voice_score, provider_prompt_pack, shot_list, production_checklist, distribution_plan, analytics_plan, seo_pack, safety_check, asset_manifest, edit_decision_list.
Do not include markdown. Keep every list non-empty.
"""


def generate_content_plan(client: AITextClient, brief: CreativeBrief) -> ContentPlan:
    fb = fallback_plan(brief)
    fallback = fb.to_dict()
    prompt = f"""
You are a senior creative strategist, short-form video producer, paid ads creative lead, and AI video workflow architect.
Create a full client-ready video/social campaign package.

Brief:
{json.dumps(brief.to_dict(), indent=2)}

Requirements:
- include two workflows: local faceless MP4 mode and optional video API mode
- include text-to-video, image-to-video, and prompt-pack instructions
- include hooks with numeric scores and reasons
- include storyboard scenes with start/end, visual, voiceover, onscreen text, motion, transition, asset_needed
- include prompts for Veo, Runway image-to-video, Luma, Pika, Kling, Replicate, Hugging Face, fal.ai style workflows
- include social repurposing for LinkedIn, Instagram, YouTube, TikTok, X/Twitter, email, carousel, blog, landing page
- include UGC ad script, influencer brief, ad variants, A/B creative matrix, campaign calendar, analytics plan
- include brand safety/compliance check and production checklist
{_schema_keys()}
"""
    data = client.generate_json(prompt, fallback)
    data = _merge_with_fallback(data, fallback)
    return plan_from_dict(data, brief)


def plan_from_dict(data: dict[str, Any], brief: CreativeBrief) -> ContentPlan:
    fb = fallback_plan(brief).to_dict()
    data = _merge_with_fallback(data, fb)
    kwargs = {k: data.get(k, fb.get(k)) for k in ContentPlan.__dataclass_fields__.keys() if k not in {"brief"}}
    return ContentPlan(brief=brief, **kwargs)


def _merge_with_fallback(data: dict[str, Any], fallback: dict[str, Any]) -> dict[str, Any]:
    out = dict(fallback)
    if not isinstance(data, dict):
        return out
    for k, v in data.items():
        if v not in (None, "", [], {}):
            out[k] = v
    return out


def content_calendar_df(plan: ContentPlan) -> pd.DataFrame:
    return pd.DataFrame(plan.content_calendar)


def scenes_df(plan: ContentPlan) -> pd.DataFrame:
    return pd.DataFrame(plan.scenes)


def hooks_df(plan: ContentPlan) -> pd.DataFrame:
    return pd.DataFrame(plan.hooks)


def batch_generate(client: AITextClient, topics: list[str], base: CreativeBrief) -> pd.DataFrame:
    rows = []
    for topic in topics[:80]:
        brief = CreativeBrief(topic=topic, platform=base.platform, audience=base.audience, tone=base.tone, video_length=base.video_length, brand_voice=base.brand_voice, goal=base.goal, product_or_offer=base.product_or_offer, call_to_action=base.call_to_action, niche=base.niche, keywords=base.keywords, competitor_style=base.competitor_style, compliance_notes=base.compliance_notes, offer_details=base.offer_details)
        plan = generate_content_plan(client, brief)
        rows.append({
            "topic": topic,
            "primary_hook": plan.hooks[0].get("hook", "") if plan.hooks else "",
            "hook_score": plan.hooks[0].get("score", "") if plan.hooks else "",
            "best_title": plan.titles[0] if plan.titles else "",
            "platform": brief.platform,
            "thumbnail_prompt": plan.thumbnail_prompt,
            "short_caption": plan.descriptions.get("instagram", ""),
            "ugc_angle": plan.ad_variants[0].get("angle", "") if plan.ad_variants else "",
            "hashtags": " ".join(plan.hashtags[:10]),
            "cta": brief.call_to_action,
        })
    return pd.DataFrame(rows)


def make_markdown_brief(plan: ContentPlan) -> str:
    b = plan.brief
    lines = [
        f"# ContentFlow AI Creative Package — {b.topic}", "",
        "## Campaign Brief",
        f"- **Topic:** {b.topic}", f"- **Platform:** {b.platform}", f"- **Audience:** {b.audience}", f"- **Tone:** {b.tone}", f"- **Video Length:** {b.video_length}s", f"- **Goal:** {b.goal}", f"- **CTA:** {b.call_to_action}", f"- **Offer:** {b.product_or_offer}", "",
        "## Hook Options",
    ]
    for h in plan.hooks:
        lines.append(f"- **Score {h.get('score','')}** — {h.get('hook','')} ({h.get('angle','')})")
        if h.get("why"):
            lines.append(f"  - {h.get('why')}")
    lines += ["", "## Voiceover Script", plan.script, "", "## Storyboard"]
    for s in plan.scenes:
        lines.append(f"### Scene {s.get('scene')} ({s.get('start')}s–{s.get('end')}s)")
        for key in ["purpose", "visual", "onscreen_text", "voiceover", "motion", "transition", "asset_needed"]:
            lines.append(f"- **{key.replace('_',' ').title()}:** {s.get(key, '')}")
    lines += ["", "## Provider Prompt Pack"]
    for k, v in plan.provider_prompt_pack.items():
        lines.append(f"### {k}")
        lines.append(json.dumps(v, indent=2, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v))
    lines += ["", "## Repurposing Kit"]
    for k, v in plan.repurposed_posts.items():
        lines.append(f"### {k}")
        lines.append(str(v))
    lines += ["", "## UGC Script", plan.ugc_script, "", "## Ad Variants"]
    for a in plan.ad_variants:
        lines.append(f"- **{a.get('variant','')} / {a.get('angle','')}**: {a.get('hook','')} — {a.get('body','')} CTA: {a.get('cta','')}")
    lines += ["", "## Production Checklist"] + [f"- [ ] {x}" for x in plan.production_checklist]
    lines += ["", "## Analytics Plan"] + [f"- **{x.get('metric','')}** target: {x.get('target','')} — action: {x.get('action_if_low','')}" for x in plan.analytics_plan]
    return "\n".join(lines)
