# Value Investing AI Agent

Multi-provider Streamlit + LangChain agent for researching equities with classic value-investing principles using `yfinance` fundamentals and DuckDuckGo web search.

## Features
- Supports **Google Gemini**, **Groq**, and **DeepSeek** via environment variables or sidebar password input.
- Quick fundamental metrics lookup for any ticker.
- Screener, analyst consensus sub-agent, and autonomous analysis workflow.

## Setup
```bash
pip install -r requirements.txt
export GEMINI_API_KEY="..."   # or GROQ_API_KEY / DEEPSEEK_API_KEY
streamlit run app.py
```

## Disclaimer
For educational and research purposes only. Not financial advice.

## License
MIT License — see [LICENSE](LICENSE).
