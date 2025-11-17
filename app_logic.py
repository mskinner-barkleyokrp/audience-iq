"""
AudienceIQ Backend Logic
This file contains all data loading, agent creation,
and plotting logic, separated from the Streamlit UI.
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os
import json
from langchain_openai import ChatOpenAI
import io
import warnings

try:
    from langchain_experimental.agents import create_pandas_dataframe_agent
except ImportError:
    from langchain.agents import create_pandas_dataframe_agent

# Suppress warnings for clean output
warnings.filterwarnings("ignore")

# ==========================================
# CONFIGURATION
# ==========================================

APP_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(APP_DIR)

DATA_PATH = os.path.join(BASE_DIR, "unified_JFM_data 11.12 1.csv")
DICT_PATH = os.path.join(BASE_DIR, "ultra_condensed_dict.json")
ENV_PATH = os.path.join(BASE_DIR, ".env")

LOGO_DIR = os.path.join(APP_DIR, "logos")
AUDIENCEIQ_LOGO = os.path.join(LOGO_DIR, "audienceIQ_logo.png")
BARKLEY_LOGO_MONOGRAM = os.path.join(LOGO_DIR, "BarkleyOKRP_Logo_Monogram_RGB_Black.png")


#model="anthropic/claude-3.5-sonnet"
#model="anthropic/claude-sonnet-4"
#model="anthropic/claude-sonnet-4.5"
model="anthropic/claude-haiku-4.5"



# ==========================================
# LOAD ENVIRONMENT AND DATA
# ==========================================

@st.cache_resource
def load_environment() -> bool:
    from dotenv import load_dotenv
    if not os.path.exists(ENV_PATH):
        st.error(f"Error: .env file not found at {ENV_PATH}")
        return False
    load_dotenv(ENV_PATH)
    api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        st.error(f"Error: API key not found in {ENV_PATH}")
        return False
    os.environ["OPENAI_API_KEY"] = api_key
    os.environ["OPENAI_BASE_URL"] = os.getenv("OPENAI_BASE_URL", "https://openrouter.ai/api/v1")
    return True

@st.cache_data
def load_data() -> pd.DataFrame | None:
    if not os.path.exists(DATA_PATH):
        st.error(f"Error: Data file not found at {DATA_PATH}")
        return None
    return pd.read_csv(DATA_PATH)

@st.cache_data
def load_dictionary() -> dict | None:
    if not os.path.exists(DICT_PATH):
        st.error(f"Error: Dictionary file not found at {DICT_PATH}")
        return None
    with open(DICT_PATH, "r") as f:
        return json.load(f)

# ==========================================
# AGENT SETUP
# ==========================================

@st.cache_resource
def create_agent(_df: pd.DataFrame, data_dict: dict):
    if _df is None or data_dict is None:
        return None

    cols_list = "\n".join([f"  • {col}" for col in data_dict["cols"]])
    rules_list = "\n".join([f"  {i + 1}. {rule}" for i, rule in enumerate(data_dict["rules"])])

    prefix = f"""You are an expert data analyst working with a pandas DataFrame named 'df'.
CRITICAL RULES:
{rules_list}
AVAILABLE COLUMNS:
{cols_list}
IMPORTANT OUTPUT FORMAT:
- You must ALWAYS use the proper agent format with Action/Action Input
- After getting results, you MUST use "Final Answer:" followed by your response
- Keep your final answer concise and professional
- Focus on key insights from the data
Example format:
Action: python_repl_ast
Action Input: df['column'].value_counts()
Observation: [results here]
Thought: I now have the information needed
Final Answer: [Your professional insight here]
When answering, you MUST strictly follow all rules. Use only the columns listed. Always respond with professional insights."""

    llm = ChatOpenAI(
        model=model,
        temperature=0,
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ["OPENAI_BASE_URL"],
        timeout=60,
        max_tokens=2048, # Added to fix 402 credits error
        default_headers={"HTTP-Referer": "http://localhost", "X-Title": "AudienceIQ Chatbot"},
    )

    return create_pandas_dataframe_agent(
        llm=llm,
        df=_df,
        verbose=False,
        prefix=prefix,
        allow_dangerous_code=True,
        handle_parsing_errors=True,
        max_iterations=10,
    )

# ==========================================
# PLOTTING LOGIC
# ==========================================

def should_plot(question: str, answer: str) -> bool:
    plot_keywords = ["distribution", "compare", "comparison", "breakdown", "usage by", "show", "across", "chart", "plot"]
    q_lower = question.lower()
    return any(kw in q_lower for kw in plot_keywords)

def generate_plot_code(question: str, answer: str, df: pd.DataFrame) -> str:
    # --- IMPROVED PLOT PROMPT ---
    # This prompt is more general and less biased towards bar charts,
    # which should improve results for other chart types like pie charts.
    plot_prompt = (
        f"Question: {question}\n"
        f"Answer: {answer}\n\n"
        "Based on the question and answer, create a simple, clear matplotlib visualization.\n"
        "CRITICAL RULES:\n"
        "1. ALWAYS use figsize=(12, 8) and dpi=100 for a large, readable visualization.\n"
        "   Example: `plt.figure(figsize=(12, 8), dpi=100)`\n"
        "2. If you make a bar chart, use color='#FF501C'.\n"
        "3. If you make a pie chart, use a standard colormap (e.g., 'viridis') and ensure labels are readable.\n"
        "4. Use `plt.tight_layout()` to prevent labels from overlapping.\n"
        "5. Make all labels, titles, and ticks larger for readability (e.g., fontsize=14).\n\n"
        "Generate ONLY the Python code for the plot, enclosed in ```python ... ```"
    )

    plot_llm = ChatOpenAI(
        model = model,
        temperature=0,
        api_key=os.environ["OPENAI_API_KEY"],
        base_url=os.environ["OPENAI_BASE_URL"],
        timeout=30,
        max_tokens=2048, # Added to fix 402 credits error
        default_headers={"HTTP-Referer": "http://localhost", "X-Title": "AudienceIQ Chatbot"},
    )

    response = plot_llm.invoke(plot_prompt)
    plot_code = response.content
    if "```python" in plot_code:
        plot_code = plot_code.split("```python")[1].split("```")[0].strip()
    elif "```" in plot_code:
        plot_code = plot_code.split("```")[1].split("```")[0].strip()
    return plot_code.strip("`").strip()

def execute_plot(code: str, df: pd.DataFrame) -> tuple[bool, io.BytesIO | str]:
    try:
        # Set base rcParams for consistency
        plt.rcParams['figure.dpi'] = 100
        plt.rcParams['savefig.dpi'] = 100
        plt.rcParams['figure.figsize'] = (12, 8)

        namespace = {"df": df, "plt": plt, "pd": pd, "np": np}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            plt.close('all')
            exec(code, namespace)

        fig = plt.gcf()
        # Force set the figure size again, just in case the exec'd code was faulty
        fig.set_size_inches(12, 8)

        buf = io.BytesIO()
        # Removed bbox_inches='tight' which was the cause of the "tiny plot" issue
        fig.savefig(buf, format='png')
        buf.seek(0)
        plt.close(fig)
        return True, buf
    except Exception as e:
        return False, str(e)