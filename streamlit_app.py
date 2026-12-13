import os
import sqlite3

import pandas as pd
import streamlit as st

from ml.predict import predict_review

DB_PATH = os.environ.get("DATABASE_URL", "reviews.db")


def init_database():
    if DB_PATH.startswith("sqlite:///"):
        db_path = DB_PATH.replace("sqlite:///", "", 1)
    else:
        db_path = DB_PATH

    connection = sqlite3.connect(db_path, check_same_thread=False)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS review_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            review_text TEXT,
            prediction TEXT,
            fake_probability REAL,
            category TEXT
        )
        """
    )
    connection.commit()
    return connection


def save_review(connection, review, result, category):
    connection.execute(
        "INSERT INTO review_logs (review_text, prediction, fake_probability, category) VALUES (?, ?, ?, ?)",
        (review, result["prediction"], result["fake_probability"], category),
    )
    connection.commit()


def generate_explanations(review, result):
    explanations = []
    lowered = review.lower()

    if len(review.split()) < 6:
        explanations.append("Review is very short and lacks detailed feedback")

    promotional_words = ["amazing", "perfect", "best", "must buy", "incredible", "awesome"]
    if any(word in lowered for word in promotional_words):
        explanations.append("Contains overly promotional language")

    if result["fake_probability"] > 0.7:
        explanations.append("Language pattern similar to known fake reviews")

    if result["genuine_probability"] > 0.7:
        explanations.append("Balanced and natural wording detected")

    if not explanations:
        explanations.append("Prediction generated using the deployed detection model")

    return explanations


st.set_page_config(
    page_title="ReviewGuard AI",
    page_icon="🛡️",
    layout="wide",
)

st.markdown("# 🛡️ ReviewGuard AI")
st.caption("AI-based fake product review detection")

connection = init_database()

single_tab, bulk_tab, history_tab = st.tabs(["Single Review", "CSV Analysis", "History"])

with single_tab:
    col1, col2 = st.columns([2, 1])

    with col1:
        review = st.text_area("Product review", height=180, placeholder="Paste a product review here...")
        category = st.selectbox("Category", ["General", "Electronics", "Fashion", "Beauty", "Home", "Books", "Other"])

        if st.button("Analyze Review", type="primary", use_container_width=True):
            if not review.strip():
                st.warning("Enter a review before analyzing.")
            else:
                result = predict_review(review.strip())
                result["explanations"] = generate_explanations(review.strip(), result)
                save_review(connection, review.strip(), result, category)

                st.session_state["latest_result"] = result

    with col2:
        result = st.session_state.get("latest_result")
        if result:
            is_fake = result["prediction"] == "Fake Review"
            st.metric("Prediction", result["prediction"])

            chart_data = pd.DataFrame(
                {
                    "Type": ["Fake", "Genuine"],
                    "Probability": [result["fake_probability"], result["genuine_probability"]],
                }
            )
            st.bar_chart(chart_data.set_index("Type"), color="#ef4444" if is_fake else "#22c55e")

            st.write("**Reasons**")
            for explanation in result["explanations"]:
                st.write(f"- {explanation}")

with bulk_tab:
    uploaded_file = st.file_uploader("Upload CSV", type=["csv"])

    if uploaded_file:
        try:
            df = pd.read_csv(uploaded_file)
        except Exception as error:
            st.error(f"Could not read CSV: {error}")
        else:
            text_column = "text" if "text" in df.columns else df.columns[0]
            st.caption(f"Using column: `{text_column}`")

            if st.button("Analyze CSV", type="primary"):
                records = []
                fake_count = 0

                progress = st.progress(0)
                reviews = df[text_column].fillna("").astype(str).tolist()

                for index, review_text in enumerate(reviews):
                    if not review_text.strip():
                        continue

                    result = predict_review(review_text)
                    result["explanations"] = generate_explanations(review_text, result)
                    save_review(connection, review_text, result, "General")

                    if result["prediction"] == "Fake Review":
                        fake_count += 1

                    records.append(result)
                    progress.progress((index + 1) / len(reviews))

                results_df = pd.DataFrame(records)

                if not results_df.empty:
                    genuine_count = len(results_df) - fake_count
                    metric1, metric2, metric3 = st.columns(3)
                    metric1.metric("Total Reviews", len(results_df))
                    metric2.metric("Fake Reviews", fake_count)
                    metric3.metric("Genuine Reviews", genuine_count)

                    st.dataframe(results_df, use_container_width=True)

                    csv_output = results_df.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        "Download Results",
                        csv_output,
                        file_name="review_analysis_results.csv",
                        mime="text/csv",
                    )

with history_tab:
    history = pd.read_sql_query(
        "SELECT id, review_text, prediction, fake_probability, category FROM review_logs ORDER BY id DESC LIMIT 100",
        connection,
    )

    if history.empty:
        st.info("No analyzed reviews yet.")
    else:
        st.dataframe(history, use_container_width=True)
