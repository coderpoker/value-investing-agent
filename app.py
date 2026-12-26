import streamlit as st
import importlib
import agent as my_agent
import tools as my_tools
import autonomous
import analyst_subagent
import screener
import pandas as pd
import sqlite3

# Force reload modules to prevent Streamlit caching stale versions
importlib.reload(my_agent)
importlib.reload(my_tools)
importlib.reload(autonomous)
importlib.reload(analyst_subagent)
importlib.reload(screener)

st.set_page_config(page_title="Value Investing AI Agent", page_icon="📈", layout="wide")

st.title("📈 Value Investing AI Agent")
st.markdown("""
This agent uses **Google Gemini** to reason about stocks using classic value investing principles.
It has tools to fetch fundamental financial data (via yfinance) and search the web for recent context (via DuckDuckGo).
""")

# Sidebar for API Key and Settings
st.sidebar.header("Configuration")

provider = st.sidebar.selectbox("Select AI Provider", ["Google Gemini", "Groq", "DeepSeek"])

import os

if provider == "Google Gemini":
    default_key = os.environ.get("GEMINI_API_KEY", "")
    api_key = st.sidebar.text_input("Gemini API Key", value=default_key, type="password")
elif provider == "Groq":
    default_key = os.environ.get("GROQ_API_KEY", "")
    api_key = st.sidebar.text_input("Groq API Key", value=default_key, type="password")
elif provider == "DeepSeek":
    default_key = os.environ.get("DEEPSEEK_API_KEY", "")
    api_key = st.sidebar.text_input("DeepSeek API Key", value=default_key, type="password")

st.sidebar.markdown("---")
st.sidebar.subheader("Quick Look: Fundamentals")
preview_ticker = st.sidebar.text_input("Enter Ticker for Quick Metrics (e.g., AAPL)", "AAPL")

if st.sidebar.button("Get Metrics"):
    with st.spinner("Fetching metrics..."):
        metrics = my_tools.get_financial_metrics(preview_ticker)
        if "error" in metrics:
            st.sidebar.error(metrics["error"])
        else:
            # Format metrics nicely
            df = pd.DataFrame(list(metrics.items()), columns=['Metric', 'Value'])
            st.sidebar.dataframe(df, hide_index=True)

# Main Area for Agent Interaction
tab1, tab2, tab3 = st.tabs(["💬 Chat Agent", "🤖 Autonomous Trading Simulator", "📊 Trade History"])

with tab1:
    st.subheader("Chat with the Investing Agent")

# Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Display chat messages from history on app rerun
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # React to user input
    if prompt := st.chat_input("Ask the agent to analyze a stock (e.g., 'Analyze MSFT for long term value investing')"):
        # Display user message in chat message container
        st.chat_message("user").markdown(prompt)
        # Add user message to chat history
        st.session_state.messages.append({"role": "user", "content": prompt})

        if not api_key:
            st.error("Please enter your Google Gemini API Key in the sidebar to use the agent.")
        else:
            with st.chat_message("assistant"):
                with st.spinner("Analyzing... (this may take a minute)"):
                    try:
                        # Build agent
                        executor, system_prompt = my_agent.build_agent(api_key, provider)
                        
                        # Run agent
                        response = executor.invoke({"messages": [
                            ("system", system_prompt),
                            ("user", prompt)
                        ]})
                        content = response["messages"][-1].content
                        
                        # Clean up output formatting
                        if isinstance(content, list):
                            text_parts = []
                            for c in content:
                                if isinstance(c, dict) and 'text' in c:
                                    text_parts.append(c['text'])
                                elif isinstance(c, str):
                                    text_parts.append(c)
                            answer = "\n".join(text_parts)
                        else:
                            answer = str(content)
                        
                        st.markdown(answer)
                        # Add assistant response to chat history
                        st.session_state.messages.append({"role": "assistant", "content": answer})
                    except Exception as e:
                        st.error(f"An error occurred: {str(e)}")

with tab2:
    st.subheader("Autonomous Paper Trading Engine")
    st.markdown("Set up a hypothesis and a list of Indian companies. The agent will run autonomously and log simulated trades.")
    
    hypothesis = st.text_area("Investment Hypothesis", "E.g., Buy companies with P/E < 20, strong free cash flow, and zero debt.")
    
    sector_prompt = st.text_input("Sector or Theme (e.g., 'Defense', 'Green Energy')", "Defense")
    filter_prompt = st.text_input("Fundamental Filters (e.g., 'No debt, low PE ratio')", "DebtToEquity < 0.2 and PE ratio < 30")
    
    col1, col2 = st.columns([3, 1])
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        scrape_btn = st.button("🔍 Run Screener & Deep Analysis")
        
    if "candidate_stocks" not in st.session_state:
        st.session_state.candidate_stocks = "HAL, BEL, BDL"
        
    if scrape_btn:
        if not api_key:
            st.error("API Key required.")
        else:
            with st.spinner(f"Step 1: Discovering and filtering {sector_prompt} stocks based on your criteria..."):
                screened_companies = screener.run_screener(api_key, provider, sector_prompt, filter_prompt)
                
            if not screened_companies:
                st.error("No companies passed the screener filter. Try relaxing your constraints.")
            else:
                with st.spinner(f"Step 2: Sub-Agent is deep-reading recent analyst calls for the Top {len(screened_companies)} stocks..."):
                    scraped_list = analyst_subagent.get_analyst_calls(api_key, provider, screened_companies)
                    st.session_state.candidate_stocks = scraped_list
                    st.success("Screener & Scraping Complete!")
                
    companies_input = col1.text_input("Top Screened Companies (Comma-separated)", st.session_state.candidate_stocks)
    
    if st.button("▶️ Start Autonomous Cycle"):
        if not api_key:
            st.error("API Key required in sidebar.")
        else:
            companies = [c.strip() for c in companies_input.split(",") if c.strip()]
            with st.spinner(f"Running autonomous cycle for {len(companies)} companies using {provider}..."):
                results = autonomous.run_trading_cycle(api_key, provider, companies, hypothesis)
                st.success("Cycle Complete!")
                
                for res in results:
                    color = "green" if "BUY" in res["action"] else "red" if "SELL" in res["action"] else "orange"
                    st.markdown(f"### {res['company']}: <span style='color:{color}'>{res['action']}</span>", unsafe_allow_html=True)
                    st.markdown(f"**Buy Target:** {res.get('buy_target', 'N/A')} | **Sell Target:** {res.get('sell_target', 'N/A')}")
                    st.markdown(f"**Strategy:** {res.get('strategy', 'N/A')}")
                    with st.expander("View Full Agent Reasoning"):
                        st.markdown(res["reasoning"])

with tab3:
    st.subheader("Database History")
    if st.button("Refresh Databases"):
        pass # Streamlit reruns anyway
        
    try:
        conn = sqlite3.connect('trading.db')
        
        st.markdown("### 📊 Simulated Trades")
        try:
            df_trades = pd.read_sql_query("SELECT * FROM trades ORDER BY timestamp DESC", conn)
            if not df_trades.empty:
                st.dataframe(df_trades, use_container_width=True)
            else:
                st.info("No trades logged yet.")
        except Exception:
            st.info("Trades table not initialized yet.")
            
        st.markdown("### 📰 Analyst Logs")
        try:
            df_logs = pd.read_sql_query("SELECT * FROM analyst_logs ORDER BY timestamp DESC", conn)
            if not df_logs.empty:
                st.dataframe(df_logs, use_container_width=True)
            else:
                st.info("No analyst logs found. Run the Analyst Sub-Agent to populate this.")
        except Exception:
            st.info("Analyst logs table not initialized yet.")
            
        conn.close()
        
    except Exception as e:
        st.warning("Database not found.")
