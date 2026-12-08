import io
import os
from pathlib import Path
import re
import zipfile

import pandas as pd
import streamlit as st
from groq import Groq


APP_DIR = Path(__file__).resolve().parent
SAMPLE_DATA_PATH = APP_DIR / "data" / "donations.csv"

REQUIRED_COLUMNS = [
    "donation_id",
    "donor_ref",
    "campaign",
    "amount",
    "donated_on",
    "donor_type",
    "first_time",
]
MODEL = "openai/gpt-oss-20b"


st.set_page_config(page_title="NGO Donation Insight", page_icon="*", layout="wide")


def get_api_key():
    try:
        return st.secrets.get("GROQ_API_KEY") or os.getenv("GROQ_API_KEY")
    except Exception:
        return os.getenv("GROQ_API_KEY")


def clean_campaign(value):
    if pd.isna(value) or str(value).strip() == "":
        return "Unspecified"
    return str(value).strip()


def format_amount(value):
    amount = float(value)
    if amount.is_integer():
        return str(int(amount))
    return f"{amount:.2f}".rstrip("0").rstrip(".")


def groq_text(prompt, system_prompt, api_key, temperature=0.2):
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ],
        temperature=temperature,
        max_completion_tokens=800,
    )
    if not response.choices:
        raise ValueError("The Groq API returned no choices.")
    text = response.choices[0].message.content
    if not text or not text.strip():
        raise ValueError("The Groq API returned an empty result.")
    return text.strip()


def validate_ai_letter(text, campaign, amount):
    if re.search(r"\d", text):
        return None, "The AI draft contains a number. It was rejected."
    if campaign.lower() in text.lower():
        return None, "The AI draft contains the campaign name. It was rejected."
    if amount in text:
        return None, "The AI draft contains the donation amount. It was rejected."
    return text, None


def build_letter(row, api_key):
    campaign = clean_campaign(row["campaign"])
    amount = format_amount(row["amount"])
    relationship = "first-time" if str(row["first_time"]).strip().lower() == "yes" else "returning"
    prompt = (
        f"Write a warm thank-you paragraph for a {relationship} donor to the "
        f"{campaign} campaign. Do not include any campaign name, amount, date, "
        "or any digit. Do not promise impact figures."
    )
    system = (
        "Write safe donor communications. Never invent impact figures or outcomes. "
        "Never include numbers, campaign names, or donation amounts."
    )
    draft = groq_text(prompt, system, api_key)
    draft, error = validate_ai_letter(draft, campaign, amount)
    if error:
        return None, error

    letter = (
        "Dear Donor,\n\n"
        f"Thank you for your generous donation of INR {amount} to the {campaign} campaign.\n"
        f"{draft}\n\n"
        "With gratitude,\n"
        "The NGO Team"
    )
    if re.search(r"\d", letter.replace(amount, "").replace(campaign, "")):
        return None, "The final letter contains unexpected digits."
    return letter, None


def load_csv(source):
    try:
        df = pd.read_csv(source)
    except Exception as exc:
        st.error(f"Could not read the CSV file: {exc}")
        return None

    if df.empty:
        st.error("The CSV is empty.")
        return None

    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        st.error("The CSV is missing required columns: " + ", ".join(missing))
        return None

    df = df.copy()
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df["donated_on"] = pd.to_datetime(df["donated_on"], errors="coerce")
    df["campaign"] = df["campaign"].apply(clean_campaign)
    df["first_time"] = df["first_time"].fillna("").astype(str).str.strip().str.title()
    df["donor_type"] = df["donor_type"].fillna("Unknown").astype(str).str.strip()

    if df["amount"].isna().all():
        st.error("The amount column has no valid numeric values.")
        return None

    invalid_dates = int(df["donated_on"].isna().sum())
    if invalid_dates:
        st.warning(f"{invalid_dates} row(s) have an invalid or missing donated_on date.")
    return df


st.title("NGO Donation Insight & Thank-You Writer")
st.caption("Pandas-powered analytics with responsible, masked-donor Groq letters")

use_sample = st.checkbox("Use sample data", value=True)
uploaded_file = None
if not use_sample:
    uploaded_file = st.file_uploader("Upload donations CSV", type=["csv"])

df = None
if use_sample:
    if not SAMPLE_DATA_PATH.exists():
        st.error(f"Sample CSV not found at: {SAMPLE_DATA_PATH}")
        st.stop()
    df = load_csv(SAMPLE_DATA_PATH)
elif uploaded_file is not None:
    df = load_csv(uploaded_file)

if df is None:
    st.stop()

if len(df) < 100:
    st.info(f"The uploaded dataset has {len(df)} rows; the assignment recommends at least 100.")

st.subheader("Donation data")
st.dataframe(df, use_container_width=True)

tab1, tab2, tab3 = st.tabs(["Insights", "Thank-you writer", "Monthly board summary"])

with tab1:
    campaign_totals = df.groupby("campaign", dropna=False)["amount"].sum().sort_values(ascending=False)
    monthly_totals = (
        df.dropna(subset=["donated_on"])
        .assign(month=lambda frame: frame["donated_on"].dt.to_period("M").astype(str))
        .groupby("month", dropna=False)["amount"]
        .sum()
        .sort_index()
    )
    distinct_donors = df["donor_ref"].nunique(dropna=True)
    repeated_donors = df.groupby("donor_ref")["donation_id"].count()
    repeat_donor_rate = (
        float((repeated_donors > 1).sum() / distinct_donors * 100)
        if distinct_donors
        else 0.0
    )
    average_gift = float(df["amount"].mean())

    metric_columns = st.columns(4)
    metric_columns[0].metric("Total donations", f"INR {campaign_totals.sum():,.2f}")
    metric_columns[1].metric("Repeat-donor rate", f"{repeat_donor_rate:.2f}%")
    metric_columns[2].metric("Average gift", f"INR {average_gift:,.2f}")
    metric_columns[3].metric("Donation records", f"{len(df):,}")

    chart_columns = st.columns(2)
    chart_columns[0].subheader("By campaign")
    chart_columns[0].bar_chart(campaign_totals)
    chart_columns[1].subheader("By month")
    chart_columns[1].bar_chart(monthly_totals)

with tab2:
    valid_df = df.dropna(subset=["amount"]).copy()
    selected_campaign = st.selectbox(
        "Filter campaign",
        ["All"] + sorted(valid_df["campaign"].dropna().unique().tolist()),
    )
    filtered = valid_df if selected_campaign == "All" else valid_df[
        valid_df["campaign"] == selected_campaign
    ]
    donor_refs = sorted(filtered["donor_ref"].dropna().astype(str).unique())
    if not donor_refs:
        st.warning("No masked donor IDs are available for this campaign.")
    else:
        selected_ref = st.selectbox("Masked donor", donor_refs)
        donor_rows = filtered[filtered["donor_ref"].astype(str) == selected_ref]
        selected_row = st.selectbox(
            "Donation",
            donor_rows.index.tolist(),
            format_func=lambda index: (
                f"{clean_campaign(donor_rows.loc[index, 'campaign'])} | "
                f"INR {format_amount(donor_rows.loc[index, 'amount'])}"
            ),
        )

        api_key = get_api_key()
        if not api_key:
            st.warning("GROQ_API_KEY is not configured. Add it to Streamlit Secrets or local environment.")

        if st.button("Generate thank-you letter", type="primary", disabled=not bool(api_key)):
            try:
                letter, error = build_letter(donor_rows.loc[selected_row], api_key)
                if error:
                    st.error(error)
                else:
                    st.session_state["thank_you_letter"] = letter
            except Exception as exc:
                st.error(f"Could not generate the letter: {exc}")

        if "thank_you_letter" in st.session_state:
            st.text_area("Letter preview", st.session_state["thank_you_letter"], height=260)
            st.download_button(
                "Download letter",
                st.session_state["thank_you_letter"].encode("utf-8"),
                file_name="thank_you_letter.txt",
                mime="text/plain",
            )

        st.divider()
        st.subheader("Bulk letter download")
        bulk_campaign = st.selectbox(
            "Bulk campaign",
            ["All"] + sorted(valid_df["campaign"].dropna().unique().tolist()),
            key="bulk_campaign",
        )
        bulk_df = valid_df if bulk_campaign == "All" else valid_df[
            valid_df["campaign"] == bulk_campaign
        ]
        st.caption(f"{len(bulk_df)} donations available; downloads are limited to 25 API letters per run.")
        if st.button("Generate bulk ZIP", disabled=not bool(api_key) or bulk_df.empty):
            letters = []
            failures = []
            for index, row in bulk_df.head(25).iterrows():
                try:
                    letter, error = build_letter(row, api_key)
                    if error:
                        failures.append(f"{row['donation_id']}: {error}")
                    else:
                        letters.append((f"{row['donation_id']}.txt", letter))
                except Exception as exc:
                    failures.append(f"{row['donation_id']}: {exc}")

            if failures:
                st.warning("Some letters could not be generated:\n" + "\n".join(failures[:10]))
            if letters:
                archive = io.BytesIO()
                with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
                    for filename, letter in letters:
                        zf.writestr(filename, letter)
                st.download_button(
                    "Download bulk letters ZIP",
                    archive.getvalue(),
                    file_name="ngo_thank_you_letters.zip",
                    mime="application/zip",
                )

with tab3:
    api_key = get_api_key()
    monthly_rows = (
        df.dropna(subset=["donated_on"])
        .assign(month=lambda frame: frame["donated_on"].dt.to_period("M").astype(str))
        .groupby("month")["amount"]
        .agg(["sum", "count", "mean"])
        .reset_index()
    )
    monthly_payload = monthly_rows.to_dict(orient="records")

    st.subheader("Pandas-computed monthly totals")
    st.dataframe(monthly_rows, use_container_width=True)

    if st.button("Generate board summary", disabled=not bool(api_key)):
        prompt = (
            "Create a concise monthly fundraising summary for an NGO board. "
            "Use only this pandas-computed data and do not invent or calculate values:\n"
            f"{monthly_payload}"
        )
        try:
            summary = groq_text(
                prompt,
                "Write a professional board summary. Use no unsupported claims.",
                api_key,
            )
            st.success("Monthly fundraising summary")
            st.write(summary)
        except Exception as exc:
            st.error(f"Could not generate the board summary: {exc}")

st.divider()
st.caption(
    "Responsible AI: letters use masked donor IDs, exact amount/campaign values are inserted "
    "by Python, and AI content is checked before display."
)
