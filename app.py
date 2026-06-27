import streamlit as st
import anthropic
import json

# ── Page config ───────────────────────────────────────────────
st.set_page_config(
    page_title="AI Email Assistant",
    page_icon="📧",
    layout="centered"
)

# ── Styles ────────────────────────────────────────────────────
st.markdown("""
<style>
    .block-container { padding-top: 2rem; max-width: 780px; }

    .category-badge {
        display: inline-block;
        border-radius: 20px;
        padding: 4px 16px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-bottom: 0.5rem;
    }
    .urgent    { background: #FEE2E2; color: #991B1B; }
    .follow-up { background: #FEF3C7; color: #92400E; }
    .spam      { background: #F3F4F6; color: #374151; }
    .normal    { background: #DBEAFE; color: #1E40AF; }
    .info      { background: #D1FAE5; color: #065F46; }

    .result-card {
        background: #F8FAFF;
        border: 1px solid #E0E7FF;
        border-radius: 10px;
        padding: 1.2rem 1.5rem;
        margin-top: 0.8rem;
    }
    .stButton > button {
        background: #4F46E5;
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        width: 100%;
        padding: 0.6rem;
    }
    .stButton > button:hover { background: #4338CA; color: white; }
    .stTextArea textarea { font-size: 0.95rem; }
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────
st.title("📧 AI Email Assistant")
st.caption("Paste any email — get an instant category, summary, priority, and a ready-to-send reply draft.")
st.divider()

# ── API key ───────────────────────────────────────────────────
api_key = ""
if hasattr(st, "secrets"):
    api_key = st.secrets.get("ANTHROPIC_API_KEY", "")
if not api_key:
    api_key = st.sidebar.text_input("🔑 Anthropic API Key", type="password")

# ── Sidebar ───────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Settings")
    tone = st.selectbox("Reply Tone", ["Professional", "Friendly", "Concise", "Formal"])
    your_name = st.text_input("Your Name (for sign-off)", placeholder="e.g. Tobi")
    your_role = st.text_input("Your Role (optional)", placeholder="e.g. Data Scientist")
    model = st.selectbox("Model", ["claude-haiku-4-5-20251001", "claude-sonnet-4-6"])
    st.divider()
    st.markdown("**Categories**")
    st.markdown("🔴 Urgent &nbsp; 🟡 Follow-up")
    st.markdown("🔵 Normal &nbsp; 🟢 Informational")
    st.markdown("⚪ Spam")

# ── Sample emails ─────────────────────────────────────────────
SAMPLES = {
    "Select a sample...": "",
    "Urgent client issue": """From: sarah.johnson@clientcorp.com
Subject: URGENT - Production system down

Hi,

Our production system has been down for 2 hours and we're losing thousands of dollars per minute.
We need your team to respond immediately. This is a critical issue affecting all our customers.

Please call me at +1-555-0123 right now.

Sarah Johnson
CTO, ClientCorp""",

    "Meeting follow-up": """From: mark.chen@partner.io
Subject: Following up on yesterday's meeting

Hey,

Just wanted to follow up on our discussion yesterday about the Q3 partnership proposal.
Have you had a chance to review the terms we sent over? Let me know if you need any
clarifications before we proceed.

Looking forward to hearing from you.

Mark""",

    "Spam / promo": """From: noreply@deals-unlimited.biz
Subject: YOU HAVE BEEN SELECTED!!! Claim your $5000 prize NOW!!!

CONGRATULATIONS!!! You have been randomly selected to receive a $5000 Amazon gift card!
Click here NOW to claim your prize before it expires in 24 hours!
Limited time offer. Act fast!!!"""
}

sample_choice = st.selectbox("Or try a sample email:", list(SAMPLES.keys()))

# ── Email input ───────────────────────────────────────────────
default_text = SAMPLES[sample_choice]
email_input = st.text_area(
    "Paste the email here:",
    value=default_text,
    height=220,
    placeholder="Paste the full email content here, including subject and sender if available..."
)

# ── Classify & Draft ──────────────────────────────────────────
BADGE_CLASSES = {
    "Urgent": "urgent",
    "Follow-up": "follow-up",
    "Spam": "spam",
    "Normal": "normal",
    "Informational": "info"
}

PRIORITY_ICONS = {
    "High": "🔴",
    "Medium": "🟡",
    "Low": "🟢"
}

if email_input.strip() and api_key:
    if st.button("✨ Analyse & Draft Reply"):
        with st.spinner("Claude is reading your email..."):
            client = anthropic.Anthropic(api_key=api_key)

            sign_off = your_name if your_name else "Me"
            role_line = f"\nMy role: {your_role}" if your_role else ""

            prompt = f"""You are an expert email analyst and professional writer.

Analyse the email below and respond in valid JSON only, with no extra text, using this exact structure:
{{
  "category": one of ["Urgent", "Follow-up", "Normal", "Informational", "Spam"],
  "priority": one of ["High", "Medium", "Low"],
  "summary": "One sentence summary of what the email is about",
  "key_points": ["point 1", "point 2", "point 3"],
  "sentiment": one of ["Positive", "Neutral", "Negative", "Hostile"],
  "reply_needed": true or false,
  "draft_reply": "A complete, ready-to-send email reply. Sign off as {sign_off}.{role_line} Tone: {tone}. If spam or no reply needed, write an empty string."
}}

Email:
{email_input[:8000]}"""

            try:
                msg = client.messages.create(
                    model=model,
                    max_tokens=1024,
                    messages=[{"role": "user", "content": prompt}]
                )
                raw = msg.content[0].text.strip()

                # Strip markdown code block if present
                if raw.startswith("```"):
                    raw = raw.split("```")[1]
                    if raw.startswith("json"):
                        raw = raw[4:]
                raw = raw.strip()

                data = json.loads(raw)

                # ── Results ──
                st.divider()
                st.markdown("### Analysis")

                col1, col2, col3 = st.columns(3)
                category = data.get("category", "Normal")
                priority = data.get("priority", "Medium")
                sentiment = data.get("sentiment", "Neutral")
                badge_class = BADGE_CLASSES.get(category, "normal")
                priority_icon = PRIORITY_ICONS.get(priority, "🟡")

                col1.markdown(f'<div class="category-badge {badge_class}">{category}</div><br><span style="font-size:12px;color:#6B7280">Category</span>', unsafe_allow_html=True)
                col2.markdown(f'<div style="font-size:1.6rem">{priority_icon}</div><span style="font-size:12px;color:#6B7280">Priority: {priority}</span>', unsafe_allow_html=True)
                col3.markdown(f'<div style="font-size:1rem;font-weight:500;padding-top:4px">{sentiment}</div><span style="font-size:12px;color:#6B7280">Sentiment</span>', unsafe_allow_html=True)

                st.markdown(f'<div class="result-card"><strong>Summary</strong><br>{data.get("summary", "")}</div>', unsafe_allow_html=True)

                key_points = data.get("key_points", [])
                if key_points:
                    st.markdown("**Key Points**")
                    for pt in key_points:
                        st.markdown(f"- {pt}")

                # ── Draft reply ──
                draft = data.get("draft_reply", "")
                if draft and data.get("reply_needed", False):
                    st.divider()
                    st.markdown("### Draft Reply")
                    st.markdown(f'<div class="result-card">{draft.replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)
                    st.download_button(
                        "⬇️ Download Reply",
                        data=draft,
                        file_name="email_reply.txt",
                        mime="text/plain"
                    )
                elif not data.get("reply_needed", True):
                    st.info("No reply needed for this email.")

            except json.JSONDecodeError:
                st.error("Couldn't parse the response. Try again.")
            except anthropic.AuthenticationError:
                st.error("Invalid API key. Check your key in settings.")
            except Exception as e:
                st.error(f"Something went wrong: {e}")

elif email_input.strip() and not api_key:
    st.warning("Add your Anthropic API key in the sidebar to continue.")
else:
    st.markdown("""
    <div style='text-align:center; padding: 2.5rem 1rem; color: #9CA3AF;'>
        <div style='font-size: 2.5rem;'>📨</div>
        <div style='font-size: 1rem; margin-top: 0.4rem;'>Paste an email above to get started</div>
    </div>
    """, unsafe_allow_html=True)

# ── Footer ────────────────────────────────────────────────────
st.divider()
st.caption("Built with Claude AI · Day 3 of 15-Day AI Automation Sprint")
