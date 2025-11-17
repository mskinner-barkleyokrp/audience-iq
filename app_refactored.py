"""
AudienceIQ - AI-Powered Audience Intelligence Platform
BarkleyOKRP

Refactored Streamlit UI - 11/16/2025

This app uses modern Streamlit chat features (`st.chat_message`, `st.chat_input`,
and session state) for a robust and clean layout.
"""

import streamlit as st
import os
import app_logic as logic # Import all backend functions

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="AudienceIQ - BarkleyOKRP",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ==========================================
# CUSTOM CSS (SIMPLIFIED)
# ==========================================

st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700&display=swap');

    * { font-family: 'Figtree', -apple-system, BlinkMacSystemFont, sans-serif; }

    .stApp { background-color: #FFFFFF; }
    
    /* Remove default Streamlit padding at top */
    .block-container { padding-top: 1rem !important; }

    /* --- CSS for the logo container --- */
    section.main > div > div > div > div:first-child {
        background-color: #FFF8EE !important; /* Tan background */
        padding: 1rem;
        border-radius: 8px;
        margin-bottom: 1rem;
    }

    /* Center the AudienceIQ logo (in the 2nd column) */
    section.main > div > div > div > div:first-child > [data-testid="stHorizontalBlock"] > div:nth-child(2) > div {
        display: flex;
        justify-content: center; /* Horizontally center */
        align-items: center; /* Vertically center */
        width: 100%;
    }
    
    /* Left-justify the monogram logo (in the 1st column) */
    section.main > div > div > div > div:first-child > [data-testid="stHorizontalBlock"] > div:nth-child(1) > div {
        display: flex;
        justify-content: flex-start; /* Horizontally left-justify */
        align-items: center; /* Vertically center */
        width: 100%;
    }
    
    /* --- REMOVED ALL LOGO RESIZING CSS --- */
    
    /* --- REMOVED ALL BUTTON CSS --- */
    
    /* --- MODIFIED: Add 50px padding above chat area --- */
    section.main > div > div > div > div:nth-child(3) {
        margin-top: 50px !important; 
    }
    
    /* --- RE-ADDED: Vertical line divider (10px, tan) --- */
    section.main > div > div > div > div:nth-child(3) > [data-testid="stHorizontalBlock"] {
        align-items: stretch; 
    }
    /* --- MODIFIED: Increased padding --- */
    section.main > div > div > div > div:nth-child(3) > [data-testid="stHorizontalBlock"] > div:nth-child(1) {
        border-right: 10px solid #FFF8EE;
        padding-right: 4rem; 
    }
    /* --- MODIFIED: Increased padding --- */
    section.main > div > div > div > div:nth-child(3) > [data-testid="stHorizontalBlock"] > div:nth-child(2) {
        padding-left: 4rem; 
    }

    /* Ensure plot images fill their column */
    [data-testid="stImage"] img {
        border-radius: 8px;
    }
</style>
""",
    unsafe_allow_html=True,
)

# ==========================================
# FUNCTIONS
# ==========================================

def clear_chat():
    """Clears the session state for a new chat."""
    st.session_state.messages = []
    # --- COMMENTED OUT: No button to trigger this ---
    # st.session_state["show_history_panel"] = False

# ==========================================
# MAIN APP
# ==========================================

# 1. Initialize environment, data, and agent
env_ok = logic.load_environment()
df = logic.load_data()
data_dict = logic.load_dictionary()
agent = logic.create_agent(df, data_dict)

if not env_ok or df is None or data_dict is None or agent is None:
    st.error("Application cannot start. Please check data, dictionary, or .env files.")
    st.stop()

# --- MODIFIED: Top logo container (not sticky) ---
with st.container():
    # --- MODIFIED: Set columns to [1, 1, 1] ---
    col_left, col_center, col_right = st.columns([1, 1, 1])
    
    with col_left:
        if os.path.exists(logic.BARKLEY_LOGO_MONOGRAM):
            # --- MODIFIED: Set explicit width to 1028 ---
            st.image(logic.BARKLEY_LOGO_MONOGRAM, width=1028)
    
    with col_center:
        if os.path.exists(logic.AUDIENCEIQ_LOGO):
            # --- MODIFIED: Set explicit width to 1028 ---
            st.image(logic.AUDIENCEIQ_LOGO, width=1028)
    
    with col_right:
        st.empty() # Right column is empty

# 3. Initialize session state for chat messages
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- COMMENTED OUT: No buttons to trigger this ---
# 4. Handle optional panels (History)
# ... (all history logic remains commented out) ...

# --- NEW SECTION 5: SINGLE LOOP FOR HISTORY RENDERING ---
chat_col, plot_col = st.columns([1, 1])
messages = st.session_state.messages # Get messages once

for i, message in enumerate(messages):
    if message["role"] == "user":
        with chat_col:
            with st.chat_message("user"):
                st.markdown(message["content"])
        with plot_col:
            st.empty() # Add empty space to keep alignment
            
    elif message["role"] == "assistant":
        with chat_col:
            with st.chat_message("assistant"):
                st.markdown(message["content"])
        with plot_col:
            if message.get("plot"):
                try:
                    message["plot"].seek(0)
                    st.image(
                        message["plot"],
                        caption=f"Plot for: \"{messages[i-1]['content'][:40]}...\"",
                        use_container_width=True
                    )
                except Exception as e:
                    st.error(f"Error rendering plot: {e}")
            else:
                st.empty() # Add empty space if no plot

# --- MODIFIED: Spinner Logic ---
# After the loop, check if the LAST message was from the user.
# If so, the assistant is "thinking", so show the spinner.
if messages and messages[-1]["role"] == "user":
    with chat_col:
        with st.chat_message("assistant"):
            # Run the spinner *while* the agent is thinking
            with st.spinner("Analyzing data…"):
                try:
                    # Create context from last 3 messages
                    context = ""
                    if len(st.session_state.messages) > 1:
                        last_msgs = st.session_state.messages[-4:-1] # Get up to 3 previous Q&A
                        ctx_list = [f"Q: {m['content']}" if m['role'] == 'user' else f"A: {m['content'][:200]}..." for m in last_msgs]
                        context = "CONVERSATION HISTORY:\n" + "\n".join(ctx_list) + "\n"
                    
                    full_question = f"{context}Current question: {st.session_state.messages[-1]['content']}"
                    
                    result = agent.invoke({"input": full_question})
                    answer = result.get("output", result) if isinstance(result, dict) else str(result)
                    
                    # Generate plot if needed
                    plot_buf = None
                    if logic.should_plot(full_question, answer):
                        plot_code = logic.generate_plot_code(full_question, answer, df)
                        ok, plot_or_err = logic.execute_plot(plot_code, df)
                        if ok:
                            plot_buf = plot_or_err
                        else:
                            st.warning(f"Could not generate visualization: {plot_or_err}")
                    
                    # Add the *full* assistant response (text + plot) to state
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "plot": plot_buf
                    })

                except Exception as e:
                    # Handle agent errors
                    error_str = f"❌ Error: {e}"
                    # Add error message to state
                    st.session_state.messages.append({"role": "assistant", "content": error_str, "plot": None})
                
                # Rerun *after* the assistant's message is added to state
                st.rerun()
    with plot_col:
        st.empty() # Keep alignment


# --- COMMENTED OUT: Button container is hidden ---
# with st.container():
# ... (all button logic remains commented out) ...


# --- MODIFIED: Section 7 now ONLY adds user prompt and reruns ---
if prompt := st.chat_input("Ask about your audience…"):
    
    # 7a. Add user message to state
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # 7b. Rerun. This will trigger the "Spinner & Agent Logic" block above.
    st.rerun()