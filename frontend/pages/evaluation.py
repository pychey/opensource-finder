
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from style import apply_styles

st.set_page_config(
    page_title="Evaluation | OpenSource Finder",
    layout="wide"
)

apply_styles()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESULT_FILE = (
    PROJECT_ROOT
    / "backend"
    / "evaluation"
    / "evaluation_results.json"
)

st.title("Retrieval Evaluation")
st.caption(
    "Compare the performance of different information retrieval methods."
)

st.divider()

# Load actual evaluation results
if not RESULT_FILE.exists():
    st.warning(
        "Evaluation results not found. "
        "Run the evaluation script first."
    )
    st.stop()

with open(RESULT_FILE, "r", encoding="utf-8") as file:
    evaluation_data = json.load(file)

results = evaluation_data["results"]
total_queries = evaluation_data["total_queries"]
top_k = evaluation_data["top_k"]

# Evaluation information
st.subheader("Evaluation Overview")

col1, col2, col3 = st.columns(3)

col1.metric("Test Queries", total_queries)
col2.metric("Evaluation Cutoff", f"Top {top_k}")
col3.metric("Retrieval Methods", len(results))

st.caption(
    "Metrics are averaged across all test queries. "
    "Boolean Retrieval is excluded because it does not produce ranked scores."
)

st.divider()

# Metric comparison table
st.subheader("Performance Comparison")

metric_names = {
    "precision": "Precision@10",
    "recall": "Recall@10",
    "f1": "F1-score",
    "map": "MAP",
    "ndcg": "NDCG@10"
}

table_data = []

for method, scores in results.items():

    row = {"Retrieval Method": method}

    for metric, display_name in metric_names.items():
        row[display_name] = scores[metric]

    table_data.append(row)

df = pd.DataFrame(table_data)

st.dataframe(
    df.set_index("Retrieval Method").style.format("{:.4f}"),
    use_container_width=True
)

st.divider()

# Individual metric comparison charts
st.subheader("Metric Analysis")

selected_metric = st.selectbox(
    "Select evaluation metric",
    list(metric_names.keys()),
    format_func=lambda value: metric_names[value]
)

chart_data = pd.DataFrame({
    "Retrieval Method": list(results.keys()),
    metric_names[selected_metric]: [
        results[method][selected_metric]
        for method in results
    ]
})

st.bar_chart(
    chart_data,
    x="Retrieval Method",
    y=metric_names[selected_metric]
)

st.divider()

# Best performing method
st.subheader("Best Performing Method")

best_method = max(
    results,
    key=lambda method: results[method][selected_metric]
)

best_score = results[best_method][selected_metric]

st.metric(
    f"Highest {metric_names[selected_metric]}",
    f"{best_score:.4f}",
    delta=best_method
)

st.write(
    f"**{best_method}** achieved the highest "
    f"{metric_names[selected_metric]} among the evaluated methods."
)

st.divider()

# Evaluation scope
st.subheader("Evaluation Scope")

st.write(
    f"""
    - Number of test queries: **{total_queries}**
    - Ranking cutoff: **Top {top_k}**
    - Evaluation methods: **{len(results)}**
    - Metrics: Precision, Recall, F1-score, MAP, and NDCG.
    """
)

st.caption(
    "Evaluation results depend on the current repository dataset "
    "and manually assigned relevance judgments."
)
