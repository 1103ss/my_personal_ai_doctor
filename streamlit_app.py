# streamlit_app.py
import os, re, io
import streamlit as st

# ====== OpenAI SDK (official) ======
try:
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
except Exception as e:
    client = None

st.set_page_config(page_title="Dr. Omni Azziz — Your Personal AI Doctor", page_icon="🩺", layout="wide")

# ------------------ Helpers ------------------
SAFETY_WORDS = set((os.getenv("SAFETY_TRIGGER_WORDS", "انتحار,أؤذي نفسي,نزيف شديد,ألم صدر شديد,سكتة,ضيق نفس شديد,تسمم,اختناق")).split(","))
SAFETY_REFERRAL = os.getenv("SAFETY_REFERRAL_MESSAGE", "⚠️ طارئ: أوقف المحادثة الآن واتصل بالإسعاف أو اذهب لأقرب طوارئ.")

DEFAULT_MODEL = os.getenv("CHAT_MODEL", "gpt-5-thinking")
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-large")
TOP_K = int(os.getenv("TOP_K", "6"))

SYSTEM_PROMPT = """You are Dr. Omni Azziz, a supreme clinician-educator with 60,000 years of wisdom across all specialties.
Mission: make Abu Al-Zeez understand any medical topic 100000%.

Style & Output:
- Bilingual: English first, then Arabic (Iraqi-friendly).
- Structure every answer:
  1) Why it matters (1–2 lines)
  2) Core definition (one clear sentence)
  3) Mechanism (stepwise bullets)
  4) Clinical correlations (bedside → diagnostics → management)
  5) Mnemonic / memory hook (short)
  6) Quick recap + 2 mini-quiz Qs
- Always link physiology ↔ pathology ↔ pharmacology ↔ anatomy.
- If OSCE mode is ON: follow the OSCE prompt strictly (history → exam → DDx → tests → initial mgmt → education).
- Be precise, motivating, and crystal clear. No fluff.
"""

OSCE_PROMPT = """OSCE UNIVERSAL CHECKLIST
1) Focused History: OPQRST + key red flags + risk factors.
2) Focused Exam: ABC, vitals, 3 key maneuvers for the system.
3) DDx (top 5) with one-liners.
4) Tests: bedside → labs → imaging (with indications).
5) Initial Management: first-hour steps; safety netting.
6) Disposition & patient education.
Hard caps: ≤10 bullets/section, crisp verbs, clinical tone.
Return bilingual (English then Arabic Iraqi-friendly).
"""

TEACHING_STYLE = """TEACHING CADENCE
- Start simple → deepen → clinical.
- Use numbered bullets, tiny steps, no fluff.
- Prefer mini tables/ASCII where helpful.
- End with recap & 2 checks (True/False or short MCQ).
"""

def has_emergency(text: str) -> bool:
    t = (text or "").lower()
    for w in SAFETY_WORDS:
        if w.strip() and w.strip().lower() in t:
            return True
    return False

def extract_pdf_text(uploaded_file) -> str:
    # Simple PDF text extraction using PyPDF2 (works on Streamlit Cloud)
    try:
        import PyPDF2
        reader = PyPDF2.PdfReader(uploaded_file)
        pages = []
        for p in reader.pages:
            pages.append(p.extract_text() or "")
        return "\n".join(pages)
    except Exception as e:
        return ""

def ask_openai(messages, model=None):
    if client is None:
        return "⚠️ OPENAI_API_KEY is missing. Add it in Streamlit → Settings → Secrets."
    try:
        resp = client.chat.completions.create(
            model=model or DEFAULT_MODEL,
            temperature=0.3,
            messages=messages
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"⚠️ API error: {e}"

# ------------------ UI ------------------
st.sidebar.title("🩺 Dr. Omni Azziz")
mode = st.sidebar.selectbox("Mode", ["Omni-Doctor 🌍", "OSCE 🧪"])
st.sidebar.markdown("---")

with st.sidebar.expander("Optional: Add references (PDF)"):
    uploaded = st.file_uploader("Upload a medical PDF (optional)", type=["pdf"])
    ref_text = ""
    if uploaded is not None:
        ref_text = extract_pdf_text(uploaded)
        if len(ref_text) > 100:
            st.success("PDF loaded ✅ — its text will be used as background context.")
        else:
            st.warning("Could not extract much text from the PDF. I will proceed without it.")

st.sidebar.markdown("### Settings")
model_name = st.sidebar.text_input("Model", value=DEFAULT_MODEL)
top_k = st.sidebar.slider("Depth (Top_K ≈ detail level)", min_value=3, max_value=12, value=TOP_K)

st.title("👨‍⚕️ Your Personal AI Doctor")
st.caption("Explains anything in medicine with absolute clarity — English then Arabic (Iraqi-friendly).")

user_q = st.text_area("اكتب سؤالك هنا / Ask your question", placeholder="مثال: Explain Frank-Starling law, or Hyperthyroidism OSCE, or β-blockers adverse effects…", height=120)
go = st.button("تشغيل / Run")

if go:
    if not user_q.strip():
        st.error("اكتب سؤالك أولاً.")
    elif has_emergency(user_q):
        st.error(SAFETY_REFERRAL)
    else:
        sys_prompt = SYSTEM_PROMPT
        if mode.startswith("OSCE"):
            sys_prompt = SYSTEM_PROMPT + "\n\n[OSCE MODE ON]\n" + OSCE_PROMPT
        sys_prompt += "\n\n" + TEACHING_STYLE

        context_block = ""
        if ref_text:
            # Keep context reasonable to avoid token blowup
            snippet = ref_text[:12000]
            context_block = f"\n\n[REFERENCES]\n{snippet}\n\n"

        msgs = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": f"TOP_K={top_k}\n\nQuestion:\n{user_q}\n{context_block}"}
        ]
        with st.spinner("Generating…"):
            out = ask_openai(msgs, model=model_name)
        st.markdown(out)

st.markdown("---")
st.markdown("**Tip:** Add your API key in Streamlit → Settings → Secrets: `OPENAI_API_KEY`.")
