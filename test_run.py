import os
import agent as my_agent

api_key = os.environ.get("GEMINI_API_KEY", "")
if not api_key:
    raise SystemExit("Set GEMINI_API_KEY before running test_run.py")
executor, system_prompt = my_agent.build_agent(api_key)

prompt = "Analyze Apple (AAPL) for long term value investing. Consider its current P/E, P/B, and recent news. State the final recommendation clearly."

try:
    response = executor.invoke({"messages": [
        ("system", system_prompt),
        ("user", prompt)
    ]})
    content = response["messages"][-1].content
    if isinstance(content, list):
        # Gemini sometimes returns a list of text/tool blocks
        content = "\n".join([str(c) for c in content])
    with open("recommendation.txt", "w", encoding="utf-8") as f:
        f.write(str(content))
except Exception as e:
    with open("error.txt", "w", encoding="utf-8") as f:
        import traceback
        f.write(traceback.format_exc())
