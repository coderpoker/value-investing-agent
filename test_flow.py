import os
import screener
import analyst_subagent
import autonomous
groq_key = os.environ.get("GROQ_API_KEY", "")
if not groq_key:
    raise SystemExit("Set GROQ_API_KEY before running test_flow.py")

print("--- Testing Screener (Provider: Groq) ---")
sector_prompt = "Defense"
filter_prompt = "DebtToEquity < 0.2 and PE_Ratio < 50"
screened_companies = screener.run_screener(groq_key, "Groq", sector_prompt, filter_prompt)

print("\n--- Testing Analyst Sub-Agent (Provider: Groq) ---")
candidate_stocks_str = analyst_subagent.get_analyst_calls(groq_key, "Groq", screened_companies)
print(f"Candidate Stocks Extracted: {candidate_stocks_str}")

print("\n--- Testing Autonomous Loop (Provider: Groq) ---")
companies = [c.strip() for c in candidate_stocks_str.split(",") if c.strip()]
hypothesis = "Buy fundamentally strong companies with low debt and high P/E indicating high growth expectations."
results = autonomous.run_trading_cycle(groq_key, "Groq", companies, hypothesis)

for res in results:
    print(f"\n[Result for {res['company']}]")
    print(f"Action: {res['action']}")
    print(f"Reasoning excerpt: {res['reasoning'][:200]}...")
