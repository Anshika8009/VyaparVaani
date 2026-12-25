import streamlit as st
from gtts import gTTS
from fpdf import FPDF
import io
import re
from rules import check_safety_and_refusal, evaluate_fssai_eligibility, get_document_checklist
from streamlit_mic_recorder import speech_to_text
from rag import search_fssai_docs

st.set_page_config(page_title="VyaparVaani", page_icon="🎙️", layout="wide")

st.title("🎙️ VyaparVaani — Voice-First FSSAI Navigator")
st.caption("AI for Every Business | Source-Grounded • Deterministic Rules • Privacy First")

st.info("ℹ️ **Disclaimer:** Yeh sirf ek mock draft aur guidance tool hai, actual government license nahi hai.")

def speak_hindi(text: str):
    try:
        tts = gTTS(text=text, lang="hi")
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        st.audio(fp, format="audio/mp3")
    except Exception:
        st.caption("(Audio playback unavailable offline)")

def safe_text(text: str):
    return (
        str(text)
        .replace("₹", "Rs. ")
        .replace("—", "-")
        .replace("–", "-")
        .encode("latin-1", "replace")
        .decode("latin-1")
    )

def generate_mock_pdf(biz_name, turnover, result, docs):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, safe_text("VyaparVaani - MOCK FSSAI APPLICATION DRAFT"), ln=True, align="C")
    pdf.set_font("Arial", "I", 10)
    pdf.cell(0, 8, safe_text("DISCLAIMER: Draft only. Not a real license."), ln=True, align="C")
    pdf.ln(5)
    pdf.set_font("Arial", "", 12)
    pdf.cell(0, 8, safe_text(f"Business Name: {biz_name}"), ln=True)
    pdf.cell(0, 8, safe_text(f"Annual Turnover: Rs. {turnover} Lakh"), ln=True)
    pdf.cell(0, 8, safe_text(f"Recommended Path: {result['category']}"), ln=True)
    pdf.cell(0, 8, safe_text(f"Official Govt Fee: {result['fee']}"), ln=True)
    pdf.cell(0, 8, safe_text(f"Rule Reference: {result['clause_ref']}"), ln=True)
    pdf.ln(5)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, safe_text("Document Checklist:"), ln=True)
    pdf.set_font("Arial", "", 11)
    for d in docs:
        pdf.multi_cell(0, 7, safe_text(d))
    return pdf.output(dest="S").encode("latin-1")
col1, col2 = st.columns([1.2, 1])
with col1:
    st.subheader("1. Apne Business ke Baare Mein Batayein")
    biz_name = st.text_input("Business Name", value="Meena's Homemade Tiffin Service")
    st.write("**🎙️ Bol kar batayein (Hindi / English):**")
    voice_text = speech_to_text(
        language="hi-IN",
        start_prompt="🎤 Bolna Shuru Karein",
        stop_prompt="⏹️ Rok Dein",
        just_once=True,
        key="STT"
    )
    if voice_text:
        st.success(f"Aapne kaha: {voice_text}")
        st.session_state["voice_input"] = voice_text
        # Auto-extract monthly/yearly income from Hindi/Hinglish text
        nums = re.findall(r"\d+", voice_text.replace(",", ""))
        if nums:
            val = int(nums[0])
            if any(k in voice_text.lower() for k in ["hazar", "हजार", "हज़ार"]):
                val *= 1000
            if any(k in voice_text.lower() for k in ["mahine", "mahina", "महीने", "महीना"]):
                annual_lakh = (val * 12) / 100000
            else:
                annual_lakh = val / 100000
            annual_lakh = max(1.0, min(30.0, round(annual_lakh, 1)))
            st.session_state["auto_turnover"] = annual_lakh

    user_query = st.text_area(
        "Voice / Text Input (Hindi ya Hinglish mein likhein ya bole)",
        value=st.session_state.get("voice_input", ""),
        placeholder="Example: Mera tiffin service hai, mahine ki kamai 60 hazar hai, online order lena hai."
    )
    default_turnover = st.session_state.get("auto_turnover", 8.0)
    annual_turnover = st.slider("Estimated Annual Turnover (₹ Lakh mein)", 1.0, 30.0, float(default_turnover), 0.5)
    multi_state = st.checkbox("Kya aap ek se zyada states mein deliver karte hain?")
    kitchen_type = st.radio("Kitchen kahan hai?", ["Own Residence", "Rented Space"], horizontal=True)

    check_btn = st.button("Check Eligibility & Generate Draft", type="primary")

with col2:
    st.subheader("2. Guidance, Checklist & Mock Draft")
    if check_btn:
        refused, msg = check_safety_and_refusal(user_query)
        if refused:
            st.error(msg)
            speak_hindi(msg)
        else:
            result = evaluate_fssai_eligibility(annual_turnover, multi_state)
            if result["escalate"]:
                st.warning(f"⚠️ **{result['category']}**")
            else:
                st.success(f"✅ **{result['category']}**")

            st.write(f"**Reason:** {result['reason']}")
            st.write(f"**Estimated Official Fee:** {result['fee']}")
            st.caption(f"📚 Source Grounding: {result['clause_ref']}")

            speak_hindi(f"{result['category']}. {result['reason']}")

            docs = get_document_checklist(result["category"])
            st.write("**Required Documents:**")
            for d in docs:
                st.write(f"- {d}")

            if not result["escalate"]:
                pdf_bytes = generate_mock_pdf(biz_name, annual_turnover, result, docs)
                st.download_button(
                    label="📄 Download Mock Draft PDF",
                    data=pdf_bytes,
                    file_name="VyaparVaani_Mock_Draft.pdf",
                    mime="application/pdf"
                )
                if user_query.strip():
                        matched_clauses = search_fssai_docs(user_query)
                        if matched_clauses:
                            st.subheader("📚 Matched Official Clauses (RAG)")
                            for clause in matched_clauses:
                                st.info(clause)