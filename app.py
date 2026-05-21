import base64
import io
import json
import os
from datetime import date

import matplotlib.pyplot as plt
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Sales Dashboard", layout="wide")
st.title("🎈 Sales Dashboard & Data Cleaner")
st.write("Upload a CSV file with an `Order Date` column to explore sales, clean data, and generate insights.")
st.markdown("---")


def find_column(columns, candidates):
    lower = {c.lower(): c for c in columns}
    for candidate in candidates:
        if candidate.lower() in lower:
            return lower[candidate.lower()]
    return None


def make_line_chart_image(data, value_col):
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(data["Month"].astype(str), data[value_col], marker="o", linewidth=2)
    ax.set_title(f"{value_col} Over Time")
    ax.set_xlabel("Month")
    ax.set_ylabel(value_col)
    ax.grid(alpha=0.3)
    plt.xticks(rotation=45, ha="right")
    fig.tight_layout()
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=150)
    plt.close(fig)
    buffer.seek(0)
    return buffer.getvalue()


def get_ai_response_text(response_json):
    if isinstance(response_json, dict):
        if "output_text" in response_json:
            return response_json["output_text"]
        if "output" in response_json and isinstance(response_json["output"], list):
            texts = []
            for item in response_json["output"]:
                if isinstance(item, dict) and "content" in item:
                    for content in item["content"]:
                        if isinstance(content, dict) and content.get("type") in {"output_text", "text"}:
                            texts.append(content.get("text", ""))
            return "\n".join(texts).strip()
    return ""


def ask_gpt_insights(image_bytes, prompt_text):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return "OpenAI API key is not configured. Set OPENAI_API_KEY to enable AI insights."

    image_base64 = base64.b64encode(image_bytes).decode("utf-8")
    data_url = f"data:image/png;base64,{image_base64}"
    payload = {
        "model": "gpt-5.4",
        "input": [
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": prompt_text},
                    {"type": "input_image", "image_url": data_url},
                ],
            }
        ],
        "temperature": 0.4,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    try:
        response = requests.post(
            "https://api.openai.com/v1/responses",
            headers=headers,
            json=payload,
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        text = get_ai_response_text(data)
        return text or "GPT returned no text response."
    except Exception as exc:
        return f"AI request failed: {exc}"

def ask_gpt_text(prompt_text):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return "OpenAI API key is not configured. Set OPENAI_API_KEY to enable AI insights."

    payload = {
        "model": "gpt-5.4",
        "input": [
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": prompt_text},
                ],
            }
        ],
        "temperature": 0.4,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    try:
        response = requests.post(
            "https://api.openai.com/v1/responses",
            headers=headers,
            json=payload,
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        text = get_ai_response_text(data)
        return text or "GPT returned no text response."
    except Exception as exc:
        return f"AI request failed: {exc}"


uploaded_file = st.file_uploader("Upload CSV", type=["csv"]) 
if uploaded_file is None:
    st.info("Upload a CSV to see the dashboard, filters, KPIs, charts, and AI insights.")
    st.stop()

# Try reading the uploaded CSV with helpful fallbacks and error reporting
def load_uploaded_csv(file) -> pd.DataFrame:
    file.seek(0)
    try:
        return pd.read_csv(file)
    except Exception as e1:
        # try common fallbacks
        file.seek(0)
        try:
            return pd.read_csv(file, encoding="latin1")
        except Exception:
            file.seek(0)
            try:
                return pd.read_csv(file, sep=";")
            except Exception:
                # raise the original error to show to the user
                raise e1

try:
    raw_df = load_uploaded_csv(uploaded_file)
except Exception as exc:
    st.error("Failed to read uploaded CSV file.")
    st.exception(exc)
    st.stop()
st.subheader("Raw data")
st.dataframe(raw_df.head(20))
st.write(f"**Rows:** {raw_df.shape[0]:,}  •  **Columns:** {raw_df.shape[1]:,}")

order_date_col = find_column(raw_df.columns, ["Order Date", "OrderDate", "Date", "Purchase Date"])
sales_col = find_column(raw_df.columns, ["Sales", "Revenue", "Amount", "Sales Amount", "Sales USD"])
profit_col = find_column(raw_df.columns, ["Profit", "Profit USD", "Margin", "Net Profit"])
region_col = find_column(raw_df.columns, ["Region", "State", "Territory", "Area"])
category_col = find_column(raw_df.columns, ["Category", "Product Category", "Segment", "Sub-Category", "Department"])

if order_date_col:
    raw_df[order_date_col] = pd.to_datetime(raw_df[order_date_col], errors="coerce")
    raw_df = raw_df.dropna(how="all")
    raw_df["Month"] = raw_df[order_date_col].dt.to_period("M")
else:
    st.warning("No `Order Date` column found. Date-range filtering and monthly charts will be disabled.")

numeric_candidates = [
    col for col in raw_df.columns
    if col not in {order_date_col, region_col, category_col, "Month"}
    and (pd.api.types.is_numeric_dtype(raw_df[col]) or col in {sales_col, profit_col})
]
for col in numeric_candidates:
    raw_df[col] = pd.to_numeric(raw_df[col], errors="coerce")

fill_values = {col: 0 for col in raw_df.select_dtypes(include=["number"]).columns}
fill_values.update({col: "Unknown" for col in raw_df.select_dtypes(include=["object", "string"]).columns})
clean_df = raw_df.fillna(fill_values)

st.subheader("Cleaned data sample")
st.dataframe(clean_df.head(20))
st.write(f"**Cleaned rows:** {clean_df.shape[0]:,}  •  **Cleaned columns:** {clean_df.shape[1]:,}")

st.sidebar.header("Filters")
selected_regions = []
selected_categories = []
start_date = None
end_date = None

if order_date_col and pd.api.types.is_datetime64_any_dtype(clean_df[order_date_col]):
    min_date = clean_df[order_date_col].min().date()
    max_date = clean_df[order_date_col].max().date()
    date_range = st.sidebar.date_input(
        "Order date range",
        value=[min_date, max_date],
        min_value=min_date,
        max_value=max_date,
    )
    if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
        start_date, end_date = date_range
    elif isinstance(date_range, date):
        start_date = end_date = date_range
    else:
        start_date, end_date = min_date, max_date
else:
    st.sidebar.markdown("*No order date column available.*")

if region_col:
    regions = sorted(clean_df[region_col].astype(str).dropna().unique())
    selected_regions = st.sidebar.multiselect("Region", regions, default=regions)
else:
    st.sidebar.markdown("*No Region column detected.*")

if category_col:
    categories = sorted(clean_df[category_col].astype(str).dropna().unique())
    selected_categories = st.sidebar.multiselect("Category", categories, default=categories)
else:
    st.sidebar.markdown("*No Category column detected.*")

profit_positive = st.sidebar.checkbox("Profit > 0", value=False)

filtered_df = clean_df.copy()
if order_date_col and start_date and end_date:
    filtered_df = filtered_df.loc[
        filtered_df[order_date_col].dt.date.between(start_date, end_date)
    ]
if region_col and selected_regions:
    filtered_df = filtered_df.loc[filtered_df[region_col].isin(selected_regions)]
if category_col and selected_categories:
    filtered_df = filtered_df.loc[filtered_df[category_col].isin(selected_categories)]
if profit_positive and profit_col:
    filtered_df = filtered_df.loc[filtered_df[profit_col] > 0]

filtered_df = filtered_df.copy()
if order_date_col and "Month" not in filtered_df.columns:
    filtered_df["Month"] = filtered_df[order_date_col].dt.to_period("M")

st.sidebar.markdown("---")
st.sidebar.write(f"**Filtered rows:** {len(filtered_df):,}")

sales_value = filtered_df[sales_col].sum() if sales_col in filtered_df.columns else None
profit_value = filtered_df[profit_col].sum() if profit_col in filtered_df.columns else None
profit_margin_pct = (
    profit_value / sales_value * 100 if sales_value and profit_value is not None else None
)

metric_cols = st.columns(4)
metric_cols[0].metric(
    "Total Sales",
    f"${sales_value:,.0f}" if sales_value is not None else "N/A",
)
metric_cols[1].metric(
    "Total Profit",
    f"${profit_value:,.0f}" if profit_value is not None else "N/A",
)
metric_cols[2].metric(
    "Profit Margin",
    f"{profit_margin_pct:.1f}%" if profit_margin_pct is not None else "N/A",
)
metric_cols[3].metric("Number of Orders", f"{len(filtered_df):,}")

friendly_metric_map = {}
if sales_col:
    friendly_metric_map["Sales"] = sales_col
if profit_col:
    friendly_metric_map["Profit"] = profit_col

if friendly_metric_map:
    metric_choice = st.selectbox("Chart metric", options=list(friendly_metric_map.keys()))
    chart_option = friendly_metric_map.get(metric_choice)
else:
    chart_option = None

show_scatter = st.checkbox("Show scatter plot (Sales vs Profit)", value=False)

if chart_option not in {None, "None"} and "Month" in filtered_df.columns and not filtered_df.empty:
    time_data = (
        filtered_df.groupby("Month")[chart_option]
        .sum(min_count=1)
        .reset_index()
        .sort_values("Month")
    )
    st.subheader(f"{chart_option} Over Time")
    st.line_chart(time_data.set_index("Month"))

    if sales_col and profit_col and sales_col in filtered_df.columns and profit_col in filtered_df.columns:
        monthly_margin = (
            filtered_df.groupby("Month")[[sales_col, profit_col]]
            .sum(min_count=1)
        )
        monthly_margin = monthly_margin.assign(
            profit_margin=monthly_margin[profit_col] / monthly_margin[sales_col]
        )
        bad_months = monthly_margin[monthly_margin["profit_margin"] < 0]
        if not bad_months.empty:
            st.warning(
                "Anomaly alert: the following months have negative profit margin: "
                + ", ".join(str(m) for m in bad_months.index.astype(str))
            )

    analyze_button = st.button("Analyze chart with AI")
    if analyze_button:
        with st.spinner("Sending chart to GPT 5.4 for analysis..."):
            chart_image = make_line_chart_image(time_data, chart_option)
            prompt_text = (
                f"Analyze this line chart showing {chart_option} over time for the selected filtered data. "
                f"The selected date range is {start_date} to {end_date}. "
                f"There are {len(filtered_df):,} rows, total sales {sales_value if sales_value is not None else 'N/A'}, "
                f"total profit {profit_value if profit_value is not None else 'N/A'}. "
                "Provide a concise explanation, key insights, and the first recommended action in markdown."
            )
            ai_text = ask_gpt_insights(chart_image, prompt_text)
            st.session_state.ai_insights = ai_text
            # show modal dialog with AI response
            if hasattr(st, "modal"):
                with st.modal("AI Chart Insights"):
                    st.markdown("### GPT 5.4 Analysis")
                    st.markdown(ai_text)
                    st.download_button(
                        "Download AI response as markdown",
                        data=ai_text,
                        file_name="ai_chart_insights.md",
                        mime="text/markdown",
                    )
                    copy_html = (
                        f"<button onclick=\"navigator.clipboard.writeText({json.dumps(ai_text)})\">"
                        "Copy response to clipboard</button>"
                    )
                    st.markdown(copy_html, unsafe_allow_html=True)
            else:
                st.markdown("### GPT 5.4 Analysis")
                st.markdown(ai_text)
                st.download_button(
                    "Download AI response as markdown",
                    data=ai_text,
                    file_name="ai_chart_insights.md",
                    mime="text/markdown",
                )
                copy_html = (
                    f"<button onclick=\"navigator.clipboard.writeText({json.dumps(ai_text)})\">"
                    "Copy response to clipboard</button>"
                )
                st.markdown(copy_html, unsafe_allow_html=True)
else:
    st.info("Upload a CSV with an Order Date column to enable the time series chart and AI analysis.")

bar_group_options = [col for col in [region_col, category_col] if col]
if bar_group_options and chart_option not in {None, "None"} and not filtered_df.empty:
    bar_group = st.selectbox("Bar chart by", bar_group_options, index=0)
    bar_data = (
        filtered_df.groupby(bar_group)[chart_option]
        .sum(min_count=1)
        .sort_values(ascending=False)
    )
    st.subheader(f"{chart_option} by {bar_group}")
    st.bar_chart(bar_data)

# Optional scatter plot
if show_scatter and sales_col and profit_col and sales_col in filtered_df.columns and profit_col in filtered_df.columns and not filtered_df.empty:
    st.subheader("Sales vs Profit")
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(filtered_df[sales_col], filtered_df[profit_col], alpha=0.6)
    ax.set_xlabel(sales_col)
    ax.set_ylabel(profit_col)
    ax.grid(alpha=0.3)
    st.pyplot(fig)

if filtered_df.empty:
    st.warning("No rows match the selected filters. Adjust the filters to see charts and metrics.")

filtered_csv = filtered_df.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download filtered CSV",
    data=filtered_csv,
    file_name="filtered_data.csv",
    mime="text/csv",
)

st.subheader("Data analysis")
if filtered_df.empty:
    st.write("No filtered data available for analysis.")
else:
    avg_sales = filtered_df[sales_col].mean() if sales_col in filtered_df.columns else None
    avg_profit = filtered_df[profit_col].mean() if profit_col in filtered_df.columns else None
    unique_regions = filtered_df[region_col].nunique() if region_col in filtered_df.columns else 0
    unique_categories = filtered_df[category_col].nunique() if category_col in filtered_df.columns else 0
    missing_values = int(filtered_df.isna().sum().sum())
    st.markdown(
        f"- Average sales per order: **${avg_sales:,.2f}**" if avg_sales is not None else "- Average sales per order: N/A"
    )
    st.markdown(
        f"- Average profit per order: **${avg_profit:,.2f}**" if avg_profit is not None else "- Average profit per order: N/A"
    )
    st.markdown(f"- Unique regions in filtered data: **{unique_regions}**")
    st.markdown(f"- Unique categories in filtered data: **{unique_categories}**")
    st.markdown(f"- Total missing values after cleaning: **{missing_values}**")

st.subheader("AI analysis questions")
ai_question = st.text_area(
    "Ask a question about this filtered dataset",
    value="What should I focus on next based on sales and profit trends?",
    help="Use this field to ask a question about the current filtered data and metrics.",
)
ask_ai = st.button("Submit AI question")

if ask_ai:
    if not ai_question.strip():
        st.warning("Please enter a question before submitting.")
    else:
        with st.spinner("Sending your question to the AI engine..."):
            profit_margin_text = f"{profit_margin_pct:.1f}%" if profit_margin_pct is not None else "N/A"
            prompt_text = (
                f"You are analyzing a sales dataset. "
                f"Filtered rows: {len(filtered_df):,}. "
                f"Total sales: {sales_value if sales_value is not None else 'N/A'}. "
                f"Total profit: {profit_value if profit_value is not None else 'N/A'}. "
                f"Profit margin: {profit_margin_text}. "
                f"The user question is: {ai_question} "
                "Please answer concisely with insights and a recommended next step."
            )
            st.session_state.ai_question_response = ask_gpt_text(prompt_text)

if st.session_state.get("ai_question_response"):
    if hasattr(st, "modal"):
        with st.modal("AI Question Response"):
            st.markdown("### AI Question Response")
            st.markdown(st.session_state.ai_question_response)
            st.download_button(
                "Download AI answer as markdown",
                data=st.session_state.ai_question_response,
                file_name="ai_question_response.md",
                mime="text/markdown",
            )
    else:
        st.markdown("### AI Question Response")
        st.markdown(st.session_state.ai_question_response)
        st.download_button(
            "Download AI answer as markdown",
            data=st.session_state.ai_question_response,
            file_name="ai_question_response.md",
            mime="text/markdown",
        )

insights = []
if region_col and sales_col and region_col in filtered_df.columns:
    top_region = (
        filtered_df.groupby(region_col)[sales_col].sum().idxmax()
        if not filtered_df.empty else None
    )
    if top_region is not None:
        insights.append(f"Top region by sales: **{top_region}**")

if category_col and profit_col and category_col in filtered_df.columns:
    top_category = (
        filtered_df.groupby(category_col)[profit_col].sum().idxmax()
        if not filtered_df.empty else None
    )
    if top_category is not None:
        insights.append(f"Highest-profit category: **{top_category}**")

if profit_margin_pct is not None:
    insights.append(f"Profit margin this period: **{profit_margin_pct:.1f}%**")

if order_date_col and chart_option and not filtered_df.empty:
    best_month = (
        filtered_df.groupby("Month")[chart_option].sum().idxmax()
        if chart_option in filtered_df.columns else None
    )
    if best_month is not None:
        insights.append(f"Best month for {chart_option.lower()}: **{best_month}**")

if insights:
    st.subheader("Insights")
    for insight in insights:
        st.markdown(f"- {insight}")
else:
    st.subheader("Insights")
    st.write("No specific insights could be generated for the current dataset and filters.")
