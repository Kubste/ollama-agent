import json
from ollama import chat
from tools import AVAILABLE_TOOLS
from .vars import MODEL, MAX_STEPS, TEMPERATURE

def run_agent(messages: list[dict]) -> tuple[str, list[dict]]:
    tool_logs = []

    for _ in range(MAX_STEPS):
        response = chat(model=MODEL, messages=messages, tools=list(AVAILABLE_TOOLS.values()), options={"temperature": TEMPERATURE}, think=False)
        messages.append(response.message)
        calls = response.message.tool_calls or []

        if not calls:
            content = (response.message.content or "").strip()
            if not content:
                messages.append({
                    "role": "user",
                    "content": "Continue and call the required tool or provide the final answer.",
                })
                continue
            return content, tool_logs

        for call in calls:
            name = call.function.name
            args = call.function.arguments

            if name not in AVAILABLE_TOOLS: result = json.dumps({"error": "Tool not allowed"})
            else:
                try:
                    result = AVAILABLE_TOOLS[name](**args)
                except (TypeError, ValueError, KeyError) as e:
                    result = json.dumps({"error": str(e)})

            tool_logs.append({"name": name, "args": args, "result": result})
            messages.append({"role": "tool", "tool_name": name, "content": result})

    return "Responses limit exceeded", tool_logs