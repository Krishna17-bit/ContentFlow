from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

from src.ai_client import AITextClient
from src.content_engine import (
    CreativeBrief,
    batch_generate,
    content_calendar_df,
    generate_content_plan,
    hooks_df,
    make_markdown_brief,
    scenes_df,
)
from src.export_utils import make_export_zip, save_df, save_json, save_text
from src.provider_plugins import (
    build_api_payload,
    call_fal,
    call_generic_rest,
    call_huggingface,
    call_replicate,
    make_curl,
    provider_catalog,
    provider_status,
)
from src.ui_styles import APP_CSS
from src.video_builder import (
    build_mp4,
    make_edl,
    make_first_frame_zip,
    make_shot_list_csv,
    make_srt,
    make_vtt,
    render_thumbnail,
)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

st.set_page_config(page_title="ContentFlow AI", page_icon="◼", layout="wide", initial_sidebar_state="expanded")
st.markdown(APP_CSS, unsafe_allow_html=True)


def metric_card(label: str, value: str, note: str = "") -> None:
    st.markdown(f"""
    <div class='metric-card'>
        <div class='metric-label'>{label}</div>
        <div class='metric-value'>{value}</div>
        <div class='metric-note'>{note}</div>
    </div>
    """, unsafe_allow_html=True)


def render_table(df: pd.DataFrame, height: int = 320) -> None:
    if df is None or df.empty:
        st.info("No rows to display.")
        return
    safe = df.copy()
    for col in safe.columns:
        safe[col] = safe[col].apply(lambda x: json.dumps(x, ensure_ascii=False) if isinstance(x, (list, dict)) else x)
    html = safe.to_html(index=False, escape=True)
    st.markdown(f"<div class='dark-table-scroll' style='max-height:{height}px'>{html}</div>", unsafe_allow_html=True)


def display_json(obj) -> None:
    st.code(json.dumps(obj, indent=2, ensure_ascii=False, default=str), language="json")


def get_plan():
    return st.session_state.get("plan")


client = AITextClient()

with st.sidebar:
    st.markdown("### ContentFlow AI")
    st.markdown("<span class='small-muted'>Full video and social content automation studio with free local MP4 generation plus optional provider/API video workflows.</span>", unsafe_allow_html=True)
    st.divider()
    st.markdown("**Connection status**")
    if client.configured:
        st.success("AI text engine configured")
    else:
        st.warning("Local template mode")
    st.caption("No video API is required for local faceless MP4 generation. Optional API mode only runs if provider keys are configured.")
    st.divider()
    st.markdown("**Provider status**")
    status = provider_status()
    st.markdown("\n".join([f"- {k.replace('_',' ').title()}: {'ready' if v else 'not configured'}" for k, v in status.items()]))
    st.divider()
    st.markdown("**Modes**")
    st.markdown("- Local faceless MP4 studio\n- Prompt-pack studio\n- Optional text/image-to-video API mode\n- Batch campaign factory\n- Repurposing and ad system")

st.markdown("""
<div class='hero'>
    <div class='hero-title'>ContentFlow AI</div>
    <div class='hero-subtitle'>
        AI video and social content automation studio for strategy, hooks, scripts, storyboards, subtitles, local faceless MP4 generation,
        image-to-video prompt packs, optional video API payloads, ad variants, UGC scripts, content calendars, brand QA, and client-ready exports.
    </div>
</div>
""", unsafe_allow_html=True)

MODE_DESCRIPTIONS = {
    "Mode 1 — Local Faceless MP4 Builder": "Creates a real vertical MP4 locally from scripts, scene cards, captions, uploaded images/backgrounds, text overlays, and simple animation. No paid video API credits needed.",
    "Mode 2 — Text/Image-to-Video API Workflow": "For users who already have video API access or credits. Generates text-to-video and image-to-video payloads for Generic REST, Replicate, Hugging Face, fal.ai, Runway-style, Luma-style, Veo, Pika, Kling, and similar providers.",
    "Both Modes — Local MP4 + API Prompt Pack": "Best client workflow: create a local MP4 draft for free and also export provider-ready prompt packs/payloads for higher-end video generation tools.",
}

st.markdown("## 0. Choose video workflow mode")
workflow_mode = st.radio(
    "Select mode",
    list(MODE_DESCRIPTIONS.keys()),
    index=0,
    horizontal=True,
    help="Mode 1 builds an actual local MP4. Mode 2 prepares or calls text/image-to-video providers if the user has API keys. Both mode does both.",
)
st.session_state["workflow_mode"] = workflow_mode
st.markdown(
    f"""
    <div class='panel panel-blue'>
        <b>Selected workflow:</b> {workflow_mode}<br>
        <span class='small-muted'>{MODE_DESCRIPTIONS[workflow_mode]}</span>
    </div>
    """,
    unsafe_allow_html=True,
)

for key, value in {
    "plan": None,
    "video_path": None,
    "thumb_path": None,
    "first_frames_zip": None,
    "batch_df": pd.DataFrame(),
    "provider_result": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = value

st.markdown("## 1. Campaign brief")
left, right = st.columns([1.25, 1])
with left:
    topic = st.text_input("Topic", value="Space tourism program for schools")
    audience = st.text_input("Audience", value="school principals, students, and education founders")
    product_or_offer = st.text_input("Product / offer", value="school space lab and astronomy experience program")
    offer_details = st.text_area("Offer details / proof points", value="Hands-on astronomy, space lab setup, telescope nights, curriculum-linked activities, student engagement, demo session available.", height=90)
    brand_voice = st.text_area("Brand voice memory", value="Premium, educational, practical, inspiring, science-backed, clear for decision-makers. Avoid exaggerated claims.", height=100)
with right:
    platform = st.selectbox("Primary platform", ["Instagram Reels", "YouTube Shorts", "TikTok", "LinkedIn", "X/Twitter", "Multi-platform campaign", "Paid ad creative", "UGC campaign"])
    tone = st.selectbox("Tone", ["premium educational", "cinematic", "emotional", "funny", "direct response", "founder-led", "luxury", "technical but simple", "bold ad", "documentary"])
    video_length = st.slider("Video length seconds", 15, 180, 45, step=5)
    goal = st.selectbox("Campaign goal / business objective", ["awareness", "lead generation", "sales", "education", "community growth", "app installs", "event registration", "retargeting", "product launch"], help="What should this content achieve for the business?")
    campaign_objective = st.text_input("Specific objective", value="Generate inquiries from school principals and education founders", help="Example: Generate inquiries from school principals for our space tourism program")
    call_to_action = st.text_input("Call to action", value="Book a demo session")
    niche = st.text_input("Niche / industry", value="education, space, astronomy")
    keywords = st.text_input("Target keywords", value="space education, astronomy lab, astro-tourism, school activities")
    competitor_style = st.text_input("Competitor/style reference", value="premium science documentary + founder-led explainer")
    compliance_notes = st.text_input("Claims / compliance notes", value="Avoid unsupported learning outcome claims; keep benefits practical and reviewable.")

c1, c2, c3, c4, c5 = st.columns(5)
with c1: metric_card("Selected mode", workflow_mode.split("—")[0].strip(), "Local / API / Both")
with c2: metric_card("Exports", "15+", "MP4/CSV/JSON/MD/SRT/VTT/EDL")
with c3: metric_card("Providers", "10", "Prompt/cURL/API")
with c4: metric_card("Formats", "9:16", "Shorts/Reels/TikTok")
with c5: metric_card("Cost", "Free", "local render mode")

if st.button("Generate full content system", use_container_width=True):
    brief = CreativeBrief(topic=topic, platform=platform, audience=audience, tone=tone, video_length=video_length, brand_voice=brand_voice, goal=goal, product_or_offer=product_or_offer, call_to_action=call_to_action, niche=niche, keywords=keywords, competitor_style=competitor_style, compliance_notes=compliance_notes, offer_details=(offer_details + "\nCampaign objective: " + campaign_objective))
    with st.spinner("Generating strategy, hooks, scripts, storyboard, prompt packs, calendar, ads, UGC, QA, and exports..."):
        st.session_state.plan = generate_content_plan(client, brief)
        st.session_state.video_path = None
        st.session_state.thumb_path = None
        st.session_state.first_frames_zip = None
    st.success("Full content system generated.")

plan = get_plan()

if not plan:
    st.divider()
    with st.expander("How to test quickly", expanded=True):
        st.markdown("""
        1. Keep the default brief or enter your own.
        2. Click **Generate full content system**.
        3. At the top, choose **Mode 1** for a free local MP4, **Mode 2** for text/image-to-video API payloads, or **Both**.
        4. Use **Mode 1 — Local MP4 Studio** to create a real MP4 without Runway/Veo/Luma credits.
        5. Use **Mode 2 — Optional API Studio** if you have Runway/Luma/Veo/Replicate/fal/Hugging Face/Generic provider access.
        6. Download the full export ZIP from **Export Center**.
        """)
else:
    if plan.ai_warning:
        st.warning(plan.ai_warning)
    st.divider()
    st.markdown("## Workflow result")
    st.markdown(
        f"""
        <div class='panel panel-orange'>
            <b>Selected mode:</b> {workflow_mode}<br>
            <span class='small-muted'>{MODE_DESCRIPTIONS.get(workflow_mode, '')}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1: metric_card("Hooks", str(len(plan.hooks)), "scored")
    with k2: metric_card("Scenes", str(len(plan.scenes)), "storyboard")
    with k3: metric_card("Prompts", str(len(plan.video_prompts) + len(plan.image_prompts)), "video/image")
    with k4: metric_card("Calendar", str(len(plan.content_calendar)), "assets")
    with k5: metric_card("Ads", str(len(plan.ad_variants)), "variants")

    tabs = st.tabs([
        "Strategy", "Script + Storyboard", "Mode 1 Local MP4", "Local Asset Factory",
        "Mode 2 API Studio", "Provider Payloads", "Prompt Pack", "Repurpose Kit",
        "Ads + UGC", "Campaign Planner", "Batch Factory", "Brand QA", "Export Center"
    ])

    with tabs[0]:
        st.markdown("### Hook scoring and strategy")
        render_table(hooks_df(plan), height=320)
        a, b = st.columns(2)
        with a:
            st.markdown("### Titles")
            st.markdown(" ".join([f"<span class='status-pill'>{x}</span>" for x in plan.titles]), unsafe_allow_html=True)
            st.markdown("### Hashtags")
            st.markdown(" ".join([f"<span class='status-pill'>{x}</span>" for x in plan.hashtags]), unsafe_allow_html=True)
        with b:
            st.markdown("### SEO pack")
            display_json(plan.seo_pack)
        st.markdown("### Campaign funnel")
        render_table(pd.DataFrame(plan.campaign_funnel), height=280)

    with tabs[1]:
        st.markdown("### Short voiceover script")
        st.markdown(f"<div class='panel panel-orange'>{plan.script}</div>", unsafe_allow_html=True)
        with st.expander("Long-form script / extended narration", expanded=False):
            st.markdown(f"<div class='panel'>{plan.long_form_script}</div>", unsafe_allow_html=True)
        st.markdown("### Scene-by-scene storyboard")
        render_table(scenes_df(plan), height=440)
        st.markdown("### Subtitles")
        render_table(pd.DataFrame(plan.subtitles), height=280)
        st.markdown("### Shot list")
        render_table(pd.DataFrame(plan.shot_list), height=280)
        st.markdown("### Edit decision list")
        render_table(pd.DataFrame(plan.edit_decision_list), height=260)

    with tabs[2]:
        st.markdown("### Mode 1 — Free local faceless MP4 builder")
        st.caption("Creates a real vertical MP4 locally using scene cards, animated text, uploaded images, captions, templates, watermark, and transitions. No paid video API needed.")
        uploaded_images = st.file_uploader("Optional scene background images", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True)
        col_a, col_b, col_c, col_d = st.columns(4)
        with col_a: res = st.selectbox("Resolution", ["720x1280", "540x960", "1080x1920"])
        with col_b: fps = st.selectbox("FPS", [8, 10, 12, 15, 24], index=1)
        with col_c: template = st.selectbox("Visual template", ["cinematic", "grid", "minimal"])
        with col_d: transition = st.selectbox("Transition style", ["quick push", "fade", "slide", "jump cut"])
        col_e, col_f, col_g = st.columns(3)
        with col_e: max_seconds = st.slider("Max render seconds", 15, 180, min(75, plan.brief.video_length), step=5)
        with col_f: brand_name = st.text_input("Brand name on video", value=plan.brief.product_or_offer[:30])
        with col_g: watermark = st.text_input("Watermark/footer", value=os.getenv("CONTENTFLOW_DEFAULT_WATERMARK", "Generated by ContentFlow AI"))
        show_safe_zone = st.checkbox("Show 9:16 safe-zone guide", value=False)
        if st.button("Build local MP4", use_container_width=True):
            with st.spinner("Rendering MP4 locally. This may take a moment..."):
                tmp_dir = OUTPUT_DIR / "uploaded_backgrounds"
                tmp_dir.mkdir(parents=True, exist_ok=True)
                image_paths = []
                for i, f in enumerate(uploaded_images or []):
                    p = tmp_dir / f"bg_{i}_{f.name}"
                    p.write_bytes(f.read())
                    image_paths.append(p)
                width, height = [int(x) for x in res.split("x")]
                out = OUTPUT_DIR / "contentflow_faceless_video.mp4"
                st.session_state.video_path = build_mp4(plan.scenes, out, image_paths, width=width, height=height, fps=int(fps), max_seconds=max_seconds, template=template, transition_style=transition, brand_name=brand_name, watermark=watermark, show_safe_zone=show_safe_zone)
            st.success("MP4 created.")
        if st.session_state.video_path and Path(st.session_state.video_path).exists():
            st.video(str(st.session_state.video_path))
            st.download_button("Download MP4", data=Path(st.session_state.video_path).read_bytes(), file_name="contentflow_faceless_video.mp4", mime="video/mp4", use_container_width=True)
        st.download_button("Download SRT captions", data=make_srt(plan.subtitles), file_name="contentflow_captions.srt", mime="text/plain", use_container_width=True)
        st.download_button("Download VTT captions", data=make_vtt(plan.subtitles), file_name="contentflow_captions.vtt", mime="text/vtt", use_container_width=True)

    with tabs[3]:
        st.markdown("### Local asset factory")
        st.caption("Generate first frames, thumbnail, SRT/VTT, EDL, shot list, and image-to-video assets for manual tools like Runway/Luma.")
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("Generate thumbnail PNG", use_container_width=True):
                st.session_state.thumb_path = render_thumbnail(plan.to_dict(), OUTPUT_DIR / "contentflow_thumbnail.png")
                st.success("Thumbnail created.")
        with c2:
            if st.button("Generate first-frame ZIP", use_container_width=True):
                st.session_state.first_frames_zip = make_first_frame_zip(plan.scenes, OUTPUT_DIR / "contentflow_first_frames.zip")
                st.success("First-frame ZIP created.")
        with c3:
            shot_csv = make_shot_list_csv(plan.shot_list, OUTPUT_DIR / "contentflow_shot_list.csv")
            edl_text = make_edl(plan.edit_decision_list)
            st.download_button("Download shot list CSV", data=shot_csv.read_bytes(), file_name="contentflow_shot_list.csv", mime="text/csv", use_container_width=True)
        if st.session_state.thumb_path and Path(st.session_state.thumb_path).exists():
            st.image(str(st.session_state.thumb_path), caption="Generated thumbnail")
            st.download_button("Download thumbnail PNG", data=Path(st.session_state.thumb_path).read_bytes(), file_name="contentflow_thumbnail.png", mime="image/png", use_container_width=True)
        if st.session_state.first_frames_zip and Path(st.session_state.first_frames_zip).exists():
            st.download_button("Download first frames ZIP", data=Path(st.session_state.first_frames_zip).read_bytes(), file_name="contentflow_first_frames.zip", mime="application/zip", use_container_width=True)
        st.markdown("### B-roll suggestions")
        render_table(pd.DataFrame(plan.broll_suggestions), height=320)
        st.download_button("Download EDL", data=edl_text, file_name="contentflow_edit_decision_list.edl", mime="text/plain", use_container_width=True)

    with tabs[4]:
        st.markdown("### Mode 2 — Optional text/image-to-video API studio")
        st.caption("This mode prepares provider payloads for paid/API tools. It does not spend credits unless you press a provider call button and have keys configured.")
        provider = st.selectbox("Provider workflow", [x["provider"] for x in provider_catalog() if x["provider"] != "Local MP4"])
        api_generation_mode = st.radio(
            "API generation type",
            ["Text-to-video", "Image-to-video"],
            horizontal=True,
            help="Text-to-video uses only a prompt. Image-to-video uses a first-frame/image URL plus a motion prompt. Runway-style workflows often need image-to-video.",
        )
        image_url = ""
        if api_generation_mode == "Image-to-video":
            image_url = st.text_input("Image URL / first frame URL for image-to-video", value="", placeholder="https://example.com/first-frame.png")
            st.caption("For Runway-style workflows, generate/download first frames in Local Asset Factory, upload one to your provider, then paste its URL here.")
        else:
            st.caption("Text-to-video mode sends the generated scene/video prompt directly to providers that support text-to-video.")
        if "runway" in provider.lower() and api_generation_mode == "Text-to-video":
            st.warning("Many Runway workflows are image-to-video first. Use Image-to-video mode if your Runway plan/API requires a starting image.")
        c1, c2, c3 = st.columns(3)
        with c1: api_duration = st.slider("API duration seconds", 3, 120, min(10, plan.brief.video_length), step=1)
        with c2: aspect = st.selectbox("Aspect ratio", ["9:16", "16:9", "1:1", "4:5"])
        with c3: seed = st.number_input("Seed", value=42, step=1)
        payload = build_api_payload(plan.to_dict(), provider, image_url=image_url, seed=int(seed), duration=int(api_duration), aspect_ratio=aspect)
        payload["requested_generation_type"] = api_generation_mode
        st.markdown("#### Provider-ready payload")
        display_json(payload)
        st.markdown("#### cURL template")
        st.code(make_curl(payload, provider), language="bash")
        result = None
        if provider == "Generic REST Provider":
            if st.button("Call Generic REST Provider", use_container_width=True): result = call_generic_rest(payload)
        elif provider == "Replicate":
            model_version = st.text_input("Replicate model version", value="")
            if st.button("Create Replicate prediction", use_container_width=True): result = call_replicate(payload, model_version)
        elif provider == "Hugging Face":
            model_id = st.text_input("Hugging Face model id", value="")
            if st.button("Call Hugging Face endpoint", use_container_width=True): result = call_huggingface(payload, model_id)
        elif provider == "fal.ai":
            endpoint = st.text_input("fal.ai endpoint", value="fal-ai/fast-svd/text-to-video")
            if st.button("Call fal.ai endpoint", use_container_width=True): result = call_fal(payload, endpoint)
        if result:
            st.session_state.provider_result = result
        if st.session_state.provider_result:
            r = st.session_state.provider_result
            st.success(r.message) if r.ok else st.error(r.message)
            display_json(r.response if r.response is not None else {})
        with st.expander("Provider workflow notes", expanded=True):
            st.markdown("""
            - **Runway**: use first-frame image prompt + motion prompt, because many Runway workflows are image-to-video first.
            - **Veo/Luma/Pika/Kling**: use prompt pack manually or through their API if you have access.
            - **Replicate/Hugging Face/fal.ai**: paste model endpoint/version and call only when you have credits/API key.
            - **Generic REST**: use any provider by setting `GENERIC_VIDEO_API_URL` and `GENERIC_VIDEO_API_KEY` in `.env`.
            """)

    with tabs[5]:
        st.markdown("### Provider catalog")
        render_table(pd.DataFrame(provider_catalog()), height=340)
        st.markdown("### All provider payloads")
        providers = [x["provider"] for x in provider_catalog() if x["provider"] != "Local MP4"]
        packs = {p: build_api_payload(plan.to_dict(), p, duration=min(10, plan.brief.video_length)) for p in providers}
        display_json(packs)
        st.download_button("Download all provider payloads JSON", data=json.dumps(packs, indent=2, ensure_ascii=False), file_name="contentflow_provider_payloads.json", mime="application/json", use_container_width=True)

    with tabs[6]:
        st.markdown("### Video prompt pack")
        for item in plan.video_prompts:
            st.markdown(f"<div class='panel panel-blue'><b>Scene {item.get('scene')}</b><br>{item.get('provider_prompt')}<br><span class='small-muted'>Camera: {item.get('camera')} · Motion: {item.get('motion')}</span><br><span class='small-muted'>Negative: {item.get('negative_prompt')}</span></div>", unsafe_allow_html=True)
        st.markdown("### Image / first-frame prompts")
        render_table(pd.DataFrame(plan.image_prompts), height=340)
        st.markdown("### Raw provider prompt pack")
        display_json(plan.provider_prompt_pack)

    with tabs[7]:
        st.markdown("### Multi-platform repurposing kit")
        for name, text in plan.repurposed_posts.items():
            with st.expander(name.replace("_", " ").title(), expanded=False):
                st.markdown(f"<div class='panel'>{text}</div>", unsafe_allow_html=True)
        st.markdown("### Carousel slides")
        render_table(pd.DataFrame(plan.carousel_slides), height=300)
        st.markdown("### Email newsletter")
        st.markdown(f"<div class='panel panel-orange'>{plan.email_newsletter}</div>", unsafe_allow_html=True)
        st.markdown("### Landing page copy")
        display_json(plan.landing_page_copy)
        st.markdown("### Blog outline")
        st.markdown("\n".join([f"- {x}" for x in plan.blog_outline]))

    with tabs[8]:
        st.markdown("### UGC ad script")
        st.markdown(f"<div class='panel panel-orange'>{plan.ugc_script}</div>", unsafe_allow_html=True)
        st.markdown("### Influencer brief")
        st.markdown(f"<div class='panel'>{plan.influencer_brief}</div>", unsafe_allow_html=True)
        st.markdown("### Ad creative variants")
        render_table(pd.DataFrame(plan.ad_variants), height=330)
        st.markdown("### A/B creative testing matrix")
        render_table(pd.DataFrame(plan.creative_testing_matrix), height=360)

    with tabs[9]:
        st.markdown("### Content calendar")
        render_table(content_calendar_df(plan), height=360)
        st.markdown("### Campaign funnel")
        render_table(pd.DataFrame(plan.campaign_funnel), height=300)
        st.markdown("### Distribution plan")
        render_table(pd.DataFrame(plan.distribution_plan), height=300)
        st.markdown("### Analytics plan")
        render_table(pd.DataFrame(plan.analytics_plan), height=300)

    with tabs[10]:
        st.markdown("### Batch campaign factory")
        st.caption("Generate hooks, captions, thumbnail prompts, ad angles, and calendar-ready rows for many topics/products.")
        uploaded_batch = st.file_uploader("Optional CSV with a topic column", type=["csv"], key="batch_upload")
        default_topics = "Space lab for schools\nAstro-tourism weekend for students\nAI automation for small businesses\nScience fair campaign\nSTEM teacher training"
        if uploaded_batch:
            try:
                df_up = pd.read_csv(uploaded_batch)
                default_topics = "\n".join(df_up.iloc[:, 0].dropna().astype(str).head(50).tolist())
            except Exception:
                st.warning("Could not read CSV. Paste topics manually.")
        topics_text = st.text_area("Topics/products", value=default_topics, height=170)
        if st.button("Generate batch campaign", use_container_width=True):
            topics = [t.strip() for t in topics_text.splitlines() if t.strip()]
            with st.spinner("Generating batch campaign assets..."):
                st.session_state.batch_df = batch_generate(client, topics, plan.brief)
            st.success("Batch campaign generated.")
        if not st.session_state.batch_df.empty:
            render_table(st.session_state.batch_df, height=450)
            st.download_button("Download batch campaign CSV", data=st.session_state.batch_df.to_csv(index=False), file_name="contentflow_batch_campaign.csv", mime="text/csv", use_container_width=True)

    with tabs[11]:
        st.markdown("### Brand voice score")
        score = plan.brand_voice_score.get("score", "—") if isinstance(plan.brand_voice_score, dict) else "—"
        metric_card("Brand voice score", str(score), "Review before publishing")
        display_json(plan.brand_voice_score)
        st.markdown("### Safety / compliance check")
        display_json(plan.safety_check)
        st.markdown("### Production checklist")
        for item in plan.production_checklist:
            st.markdown(f"<span class='status-pill pill-ok'>✓</span> {item}", unsafe_allow_html=True)
        st.markdown("### Asset manifest")
        render_table(pd.DataFrame(plan.asset_manifest), height=280)

    with tabs[12]:
        st.markdown("### Export package")
        data = plan.to_dict()
        md = make_markdown_brief(plan)
        srt = make_srt(plan.subtitles)
        vtt = make_vtt(plan.subtitles)
        edl = make_edl(plan.edit_decision_list)
        json_path = save_json(data, OUTPUT_DIR / "contentflow_package.json")
        md_path = save_text(md, OUTPUT_DIR / "contentflow_creative_brief.md")
        srt_path = save_text(srt, OUTPUT_DIR / "contentflow_captions.srt")
        vtt_path = save_text(vtt, OUTPUT_DIR / "contentflow_captions.vtt")
        edl_path = save_text(edl, OUTPUT_DIR / "contentflow_edit_decision_list.edl")
        calendar_path = save_df(content_calendar_df(plan), OUTPUT_DIR / "contentflow_calendar.csv")
        scenes_path = save_df(scenes_df(plan), OUTPUT_DIR / "contentflow_storyboard.csv")
        prompts_path = save_text(json.dumps({"video_prompts": plan.video_prompts, "image_prompts": plan.image_prompts, "provider_prompt_pack": plan.provider_prompt_pack}, indent=2, ensure_ascii=False), OUTPUT_DIR / "contentflow_prompt_pack.json")
        assets_path = save_df(pd.DataFrame(plan.asset_manifest), OUTPUT_DIR / "contentflow_asset_manifest.csv")
        ads_path = save_df(pd.DataFrame(plan.ad_variants), OUTPUT_DIR / "contentflow_ad_variants.csv")
        files = [json_path, md_path, srt_path, vtt_path, edl_path, calendar_path, scenes_path, prompts_path, assets_path, ads_path]
        if st.session_state.video_path and Path(st.session_state.video_path).exists(): files.append(Path(st.session_state.video_path))
        if st.session_state.thumb_path and Path(st.session_state.thumb_path).exists(): files.append(Path(st.session_state.thumb_path))
        if st.session_state.first_frames_zip and Path(st.session_state.first_frames_zip).exists(): files.append(Path(st.session_state.first_frames_zip))
        zip_path = make_export_zip(files, OUTPUT_DIR / "contentflow_full_export_package.zip")
        e1, e2, e3, e4, e5 = st.columns(5)
        with e1: st.download_button("JSON", data=json_path.read_bytes(), file_name=json_path.name, mime="application/json", use_container_width=True)
        with e2: st.download_button("Creative brief MD", data=md_path.read_bytes(), file_name=md_path.name, mime="text/markdown", use_container_width=True)
        with e3: st.download_button("Calendar CSV", data=calendar_path.read_bytes(), file_name=calendar_path.name, mime="text/csv", use_container_width=True)
        with e4: st.download_button("Captions SRT", data=srt_path.read_bytes(), file_name=srt_path.name, mime="text/plain", use_container_width=True)
        with e5: st.download_button("Full ZIP", data=zip_path.read_bytes(), file_name=zip_path.name, mime="application/zip", use_container_width=True)
        st.markdown("### Markdown preview")
        st.code(md[:15000], language="markdown")
