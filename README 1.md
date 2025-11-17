AudienceIQ

AI-Powered Audience Intelligence Platform

Overview

AudienceIQ is a conversational AI interface built with Streamlit. It allows users to query a large audience dataset (the "unified_JFM_data") using natural language. The application leverages a LangChain agent (create_pandas_dataframe_agent) to interpret these questions, execute pandas code, and generate both textual answers and (where appropriate) visualizations with Matplotlib.

The interface is designed for simplicity, featuring a clean layout with a chat history on the left and corresponding plots on the right, ensuring that visualizations are vertically aligned with the questions that generated them.

Features

Conversational Interface: Ask questions in plain English.

Pandas Agent: Uses an LLM to dynamically generate and execute pandas code to query the data.

Automated Plotting: Automatically generates plots (bar charts, pie charts, etc.) when the user asks for a comparison, breakdown, or distribution.

Clean, Aligned UI: A two-column layout that keeps chat messages and their corresponding plots perfectly synchronized vertically.

Modular Code: The UI (app_refactored.py) is decoupled from the backend agent and plotting logic (app_logic.py).

Code Overview

The project's logic is split into two main files for clarity and maintainability: app_refactored.py (Frontend) and app_logic.py (Backend).

app_refactored.py (Frontend)

This file is responsible for all UI rendering and state management using Streamlit.

UI Layout: It draws the top logo container, the two-column chat/plot layout (with a tan vertical divider), and the sticky chat input at the bottom.

State Management: It uses st.session_state.messages as the "source of truth" for the conversation history. Each message is a dictionary {"role": "user/assistant", "content": "...", "plot": ...}.

Rendering Loop: This is the key to the UI's alignment. It uses one single for loop to iterate through st.session_state.messages. For each message, it renders the text in the left column (chat_col) and the plot (or an st.empty() placeholder) in the right column (plot_col). This "row-by-row" rendering ensures the plot stays vertically aligned with its corresponding text.

Spinner Logic: The app follows a two-step st.rerun() process.

When a user submits a prompt, the app adds the {"role": "user", ...} message to the state and calls st.rerun().

The page reloads. The rendering loop sees the last message is from a "user", so it displays a st.spinner("Analyzing data…") in the chat column.

Inside this spinner block, the app calls the app_logic.py functions to get an answer, adds that new {"role": "assistant", ...} message to the state, and calls st.rerun() a second time to display the final answer.

Plot Rendering: Plots are rendered using st.image(..., use_container_width=True). This is the correct, modern parameter to make the plot image fill the width of the plot_col.

app_logic.py (Backend)

This file contains all the non-UI business logic, making it portable and easy to maintain. All I/O and model functions are cached using Streamlit's @st.cache_resource or @st.cache_data decorators to optimize performance and prevent re-loading data on every chat message.

Key Packages:

langchain_experimental: Used for create_pandas_dataframe_agent.

langchain_openai: Provides the ChatOpenAI model interface.

pandas: The core dependency for the agent to query the dataframe.

matplotlib: Used to generate plots, which are saved to an io.BytesIO buffer.

python-dotenv: Used by load_environment() to load API keys.

Core Functions:

load_environment(): Loads API keys from the .env file (e.g., OPENROUTER_API_KEY) and sets them as environment variables for os.environ.

load_data() & load_dictionary(): Cached functions that load the main .csv and the .json data dictionary into memory.

create_agent(...): This is the heart of the backend.

It initializes a ChatOpenAI LLM. This client is configured to use OpenRouter as a proxy/gateway (base_url="https://openrouter.ai/api/v1"). This allows the app to access various models (like anthropic/claude-3.5-sonnet or moonshotai/kimi-k2-thinking) using a single API key.

It constructs a detailed system prompt (prefix) that tells the agent its persona, the critical rules to follow, and the list of available columns from the data dictionary.

It calls create_pandas_dataframe_agent, passing it the LLM and the df. This agent is a specialized LangChain tool designed to interpret natural language, write Python (pandas) code, execute it, observe the result, and repeat until it has a final answer.

max_iterations=10 is a crucial safety guard to prevent the agent from running in an infinite loop (or one that is too long), which would trigger a timeout.

should_plot(...): A simple heuristic that checks the user's prompt for keywords (e.g., "plot", "distribution", "compare") to decide if a visualization is necessary.

generate_plot_code(...): If should_plot is true, this function makes a second, separate LLM call. It sends the user's question and the agent's text answer to the LLM with a prompt asking it to write matplotlib code to visualize the data.

execute_plot(...): Safely executes the LLM-generated Python code using exec(). It saves the resulting matplotlib figure to an in-memory io.BytesIO buffer (using fig.savefig(buf, format='png')), which is then passed back to the frontend to be rendered as an image.

Project Structure

The project is organized into a clean, reproducible structure.

/streamlit_app/
│
├── app_logic.py              # Backend: All data loading, agent setup, and plotting logic.
├── app_refactored.py         # Frontend: The main Streamlit app file to be run.
├── environment.yml           # Setup: The complete Conda environment blueprint.
│
├── logos/                    # Assets: UI images for the header.
│   ├── audienceIQ_logo.png
│   └── BarkleyOKRP_Logo_Monogram_RGB_Black.png
│
└── __pycache__/              # (Ignored) Python cache files.


Note: The old app.py, requirements.txt, and setup.sh files are obsolete and have been removed.

Setup & Installation

Follow these steps to set up and run the application on a new machine.

1. Pre-requisites: Data and API Key

This application expects a specific directory structure one level above the streamlit_app directory.

Before you begin, ensure your Combe/ project folder is set up as follows:

/Users/jedmunds/Projects/Combe/
│
├── .env                          # <-- REQUIRED: Your API key
├── ultra_condensed_dict.json     # <-- REQUIRED: The data dictionary
├── unified_JFM_data 11.12 1.csv  # <-- REQUIRED: The main data file
│
└── streamlit_app/                # <-- Your project directory
    ├── app_refactored.py
    ├── app_logic.py
    ├── environment.yml
    └── ...


Your .env file must contain your API key:

OPENROUTER_API_KEY="your_key_here"


2. Create the Conda Environment

The environment.yml file contains the complete blueprint for the project's environment.

Open your terminal and navigate to the streamlit_app directory:

cd /Users/jedmunds/Projects/Combe/streamlit_app


Create the Conda environment from the file:

conda env create -f environment.yml


This will create a new environment named audience-chat and install all necessary packages, including Python, Streamlit, LangChain, and all dependencies.

3. Activate the Environment

You must activate the environment each time you want to run the app.

conda activate audience-chat


Running the Application

With the audience-chat environment active, run the main app file:

streamlit run app_refactored.py


Streamlit will start the server and open the application in your default web browser (typically at http://localhost:8501).