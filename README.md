# Sales Dashboard & Data Cleaner

This repository contains a Streamlit sales dashboard that:
- loads and previews uploaded CSV data
- performs lightweight cleaning and date parsing
- provides sidebar filters for date, region, category, and profit > 0
- shows KPI metrics, line and bar charts, optional scatter plots
- generates data insights and AI-powered text analysis
- allows download of filtered CSV and AI responses

## Files
- `app.py` — main Streamlit app entrypoint
- `requirements.txt` — required Python packages
- `README.md` — this learning journal

## Requirements
The app depends on:
- `streamlit`
- `pandas`
- `matplotlib`
- `requests`

Install them with:

```bash
pip install -r requirements.txt
```

## Run the app

```bash
streamlit run app.py
```

## Learning Journal

### How I used GAI tools
I used the code assistant to gradually build and debug the dashboard. The main steps were:
1. Review the current `streamlit_app.py` implementation.
2. Add CSV upload handling, fallback parsing, and user feedback for parse failures.
3. Implement data cleaning steps, including parsing `Order Date`, numeric coercion, and missing-value handling.
4. Add UI sections: filters, KPI metrics, charts, insights, and AI interaction.
5. Fix chart issues and clean duplicate helper functions.
6. Copy the final working app into `app.py` and update documentation.

### Prompts used
- "Add CSV upload, preview, and basic row/column info in the app."
- "Add sidebar filters for date range, region, category, and profit > 0."
- "Add KPI metrics using `st.metric` with total sales, total profit, profit margin, and number of orders."
- "Add line and bar charts, plus an optional scatter plot and filtered CSV download."
- "Create an AI analysis button that sends the chart image to GPT 5.4 and shows the response in a modal dialog."
- "Add a data analysis section and an AI question section for text queries about the filtered dataset."

### Lessons learned
- Streamlit apps should be resilient to file format differences, so adding fallback CSV parsing is important.
- `pandas.Series.sort_values()` takes only one positional argument, so sorting grouped results must use keyword arguments.
- Small UI sections like 'Data analysis' and custom AI questions improve the dashboard's usability.
- It is useful to keep the main app file in a simple `app.py` entrypoint, while `requirements.txt` documents only the packages actually used.
- When working with code generation, verify syntax and clean duplicate helper functions to avoid hidden issues.

## Notes for AI features
To enable AI question and chart analysis, set your OpenAI API key before running the app:

```bash
export OPENAI_API_KEY="your_api_key_here"
```

If the key is not set, the app will still run, but AI analysis features will show a helpful warning.
