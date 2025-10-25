import streamlit as st
import pandas as pd
import os
from fpdf import FPDF
import io
import matplotlib.pyplot as plt
from datetime import datetime

# --- Constants ---
CAT1_MAX = 50  # raw marks
CAT1_CONVERT = 12
CAT2_MAX = 25
CAT2_CONVERT = 6
CAT3_MAX = 50
CAT3_CONVERT = 12
ASSIGNMENT_MAX = 10
TOTAL_INTERNAL = CAT1_CONVERT + CAT2_CONVERT + CAT3_CONVERT + ASSIGNMENT_MAX  # 40
PASS_MARK = 24

DATA_FILE = "internal_marks_records.csv"

# --- Helper functions ---

def convert_mark(raw, raw_max, convert_max):
    try:
        raw = float(raw)
    except Exception:
        return 0.0
    if raw < 0:
        raw = 0.0
    if raw > raw_max:
        # do not silently clip — show to user later, but clip for calculations
        raw = raw_max
    return (raw / raw_max) * convert_max


def required_cat3_raw(current_conv_sum):
    need = PASS_MARK - current_conv_sum
    if need <= 0:
        return 0.0, 0.0
    # how many raw marks in CAT3 (out of CAT3_MAX) are needed to get `need` converted marks
    raw_needed = (need / CAT3_CONVERT) * CAT3_MAX
    raw_needed = max(0.0, min(raw_needed, CAT3_MAX))
    return need, raw_needed


def save_record(subject, cat1_raw, cat2_raw, cat3_raw, assignment_raw, timestamp=None):
    if timestamp is None:
        timestamp = datetime.now().isoformat()
    rec = {
        "timestamp": timestamp,
        "subject": subject,
        "cat1_raw": cat1_raw,
        "cat2_raw": cat2_raw,
        "cat3_raw": cat3_raw,
        "assignment_raw": assignment_raw,
    }
    df = pd.DataFrame([rec])
    if os.path.exists(DATA_FILE):
        df.to_csv(DATA_FILE, mode="a", header=False, index=False)
    else:
        df.to_csv(DATA_FILE, index=False)


def load_records():
    if os.path.exists(DATA_FILE):
        return pd.read_csv(DATA_FILE)
    return pd.DataFrame(columns=["timestamp", "subject", "cat1_raw", "cat2_raw", "cat3_raw", "assignment_raw"])


def make_pdf(subject, cat1_raw, cat2_raw, cat3_raw, assignment_raw, conv1, conv2, conv3, conv_assign, need_conv, raw_needed):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Internal Marks Summary", ln=True, align="C")
    pdf.ln(4)

    pdf.set_font("Arial", size=12)
    pdf.cell(0, 8, f"Subject: {subject}", ln=True)
    pdf.cell(0, 8, f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=True)
    pdf.ln(4)

    pdf.set_font("Arial", "B", 12)
    pdf.cell(60, 8, "Component", border=1)
    pdf.cell(40, 8, "Raw Score", border=1)
    pdf.cell(40, 8, "Converted", border=1, ln=True)

    pdf.set_font("Arial", size=12)
    pdf.cell(60, 8, "CAT 1 (out of 50)", border=1)
    pdf.cell(40, 8, f"{cat1_raw}", border=1)
    pdf.cell(40, 8, f"{conv1:.2f}/{CAT1_CONVERT}", border=1, ln=True)

    pdf.cell(60, 8, "CAT 2 (out of 25)", border=1)
    pdf.cell(40, 8, f"{cat2_raw}", border=1)
    pdf.cell(40, 8, f"{conv2:.2f}/{CAT2_CONVERT}", border=1, ln=True)

    pdf.cell(60, 8, "CAT 3 (out of 50)", border=1)
    pdf.cell(40, 8, f"{cat3_raw}", border=1)
    pdf.cell(40, 8, f"{conv3:.2f}/{CAT3_CONVERT}", border=1, ln=True)

    pdf.cell(60, 8, "Assignment (out of 10)", border=1)
    pdf.cell(40, 8, f"{assignment_raw}", border=1)
    pdf.cell(40, 8, f"{conv_assign:.2f}/{ASSIGNMENT_MAX}", border=1, ln=True)

    pdf.ln(6)
    total_conv = conv1 + conv2 + conv3 + conv_assign
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 8, f"Total internal (converted): {total_conv:.2f}/{TOTAL_INTERNAL}", ln=True)
    pdf.cell(0, 8, f"Pass mark required (internal): {PASS_MARK}/{TOTAL_INTERNAL}", ln=True)

    pdf.ln(4)
    if need_conv <= 0:
        pdf.set_font("Arial", size=12)
        pdf.cell(0, 8, "Status: You have already reached the pass mark for internals.", ln=True)
    else:
        pdf.set_font("Arial", size=12)
        pdf.cell(0, 8, f"Additional converted marks needed: {need_conv:.2f}", ln=True)
        pdf.cell(0, 8, f"Raw marks needed in CAT 3 (out of {CAT3_MAX}): {raw_needed:.2f}", ln=True)

    # return PDF as bytes
    return pdf.output(dest='S').encode('latin-1')


# --- Streamlit UI ---

st.set_page_config(page_title="Internal Marks Calculator", layout="centered")
st.title("📚 Internal Marks Calculator — Quick pass check")
st.markdown("""
This app helps students check how many marks they still need in **CAT 3** to reach the internal pass mark (24/40).
Fill in your raw scores and hit **Calculate**. The app records entries, shows history, a small chart and allows downloading a PDF summary.
""")

# Input form
with st.form("marks_form"):
    col1, col2 = st.columns([2, 1])
    with col1:
        subject = st.text_input("Subject", value="Signal Systems")
    with col2:
        timestamp = st.text_input("Record label / timestamp (optional)", value=datetime.now().strftime('%Y-%m-%d %H:%M'))

    st.markdown("---")
    c1, c2, c3 = st.columns(3)
    with c1:
        cat1_raw = st.number_input(f"CAT 1 (0 - {CAT1_MAX})", min_value=0.0, max_value=float(CAT1_MAX), value=0.0, step=1.0)
    with c2:
        cat2_raw = st.number_input(f"CAT 2 (0 - {CAT2_MAX})", min_value=0.0, max_value=float(CAT2_MAX), value=0.0, step=1.0)
    with c3:
        cat3_raw = st.number_input(f"CAT 3 (0 - {CAT3_MAX}) — enter if already taken, else 0", min_value=0.0, max_value=float(CAT3_MAX), value=0.0, step=1.0)

    assignment_raw = st.number_input(f"Assignment (0 - {ASSIGNMENT_MAX})", min_value=0.0, max_value=float(ASSIGNMENT_MAX), value=0.0, step=1.0)

    submitted = st.form_submit_button("Calculate & Save")

if submitted:
    # conversions
    conv1 = convert_mark(cat1_raw, CAT1_MAX, CAT1_CONVERT)
    conv2 = convert_mark(cat2_raw, CAT2_MAX, CAT2_CONVERT)
    conv3 = convert_mark(cat3_raw, CAT3_MAX, CAT3_CONVERT)
    conv_assign = float(assignment_raw)  # assignment already out of 10

    current_sum = conv1 + conv2 + conv_assign + conv3
    # If user didn't take CAT3 yet, we want to compute how much is needed ignoring conv3
    current_sum_without_cat3 = conv1 + conv2 + conv_assign
    need_conv, raw_needed = required_cat3_raw(current_sum_without_cat3)

    st.subheader("Result")
    st.write(f"Subject: **{subject}**")
    st.metric("Current internal (with provided CAT3)", f"{current_sum:.2f}/{TOTAL_INTERNAL}")
    st.write(f"Converted marks — CAT1: {conv1:.2f}/{CAT1_CONVERT}, CAT2: {conv2:.2f}/{CAT2_CONVERT}, Assignment: {conv_assign:.2f}/{ASSIGNMENT_MAX}")

    if cat3_raw > 0:
        st.write(f"CAT3 provided (converted): {conv3:.2f}/{CAT3_CONVERT}")

    if need_conv <= 0:
        st.success("Great — you already reached the internal pass mark (24/40).")
        raw_needed_display = 0.0
    else:
        st.warning(f"You need **{need_conv:.2f}** more converted marks to reach {PASS_MARK}.")
        st.info(f"That corresponds to about **{raw_needed:.2f} raw marks** out of {CAT3_MAX} in CAT 3.")
        raw_needed_display = raw_needed

    # Save the record (we save raw inputs only)
    save_record(subject, cat1_raw, cat2_raw, cat3_raw, assignment_raw, timestamp=None)

    # Offer PDF download
    pdf_bytes = make_pdf(subject, cat1_raw, cat2_raw, cat3_raw, assignment_raw, conv1, conv2, conv3, conv_assign, need_conv, raw_needed_display)
    st.download_button(label="Download summary as PDF", data=pdf_bytes, file_name=f"{subject.replace(' ', '_')}_internal_summary.pdf", mime='application/pdf')

# History and visualization
st.markdown("---")
st.header("📁 Saved records")
records = load_records()
if records.empty:
    st.info("No records saved yet. After you click Calculate & Save, entries will appear here.")
else:
    st.dataframe(records.sort_values(by='timestamp', ascending=False))

    # quick chart for last 10 entries of selected subject
    subjects = records['subject'].unique().tolist()
    sel_subj = st.selectbox("Select subject to view recent trend", options=subjects)
    if sel_subj:
        dfsub = records[records['subject'] == sel_subj].copy()
        if not dfsub.empty:
            # compute converted values
            dfsub['conv1'] = dfsub['cat1_raw'].astype(float) / CAT1_MAX * CAT1_CONVERT
            dfsub['conv2'] = dfsub['cat2_raw'].astype(float) / CAT2_MAX * CAT2_CONVERT
            dfsub['conv3'] = dfsub['cat3_raw'].astype(float) / CAT3_MAX * CAT3_CONVERT
            dfsub['conv_assign'] = dfsub['assignment_raw'].astype(float)
            dfsub['total_conv'] = dfsub[['conv1','conv2','conv3','conv_assign']].sum(axis=1)

            dfplot = dfsub.sort_values('timestamp')
            last = dfplot.tail(10)

            fig, ax = plt.subplots()
            ax.plot(last['timestamp'], last['total_conv'], marker='o')
            ax.set_xlabel('Timestamp')
            ax.set_ylabel('Total converted internal')
            ax.set_title(f'Recent internal totals for {sel_subj}')
            plt.xticks(rotation=45, ha='right')
            st.pyplot(fig)

st.markdown("---")
st.caption("Built for quick checks. Make sure to run this app in a trusted environment — the app saves a CSV file locally to persist your records.")

# Footer
st.write("\n")
st.write("If you want extra features (login, per-student profiles, export to Excel, or nicer PDF layout), tell me and I will add them.")
