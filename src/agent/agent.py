from ollama import chat
import json
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from tools import AVAILABLE_TOOLS
from .vars import SYSTEM, TEMPERATURE, MAX_STEPS, MODEL

console = Console()

def run_agent():

    console.print(
        Panel.fit(
            f"[bold green]● Agent ready[/bold green]  [dim]model:[/dim] [bold cyan]{MODEL}[/bold cyan]\n"
            f"[dim]Type[/dim] [bold yellow]/clear[/bold yellow] [dim]to reset history, or[/dim] "
            f"[bold yellow]/exit[/bold yellow] [dim]/[/dim] [bold yellow]/quit[/bold yellow] [dim]to stop[/dim]",
            border_style="cyan",
        ))
    
    messages = [{'role': 'system', 'content': SYSTEM}]

    while True:
        user_input = console.input("\n[bold cyan]➜ [/bold cyan]")
        if not user_input: continue
        if user_input.lower() in ["/quit", "/exit"]: break
        if user_input.lower() == "/clear":
            messages = [{'role': 'system', 'content': SYSTEM}]
            console.print("[dim]History cleared.[/dim]")
            continue

        messages.append({'role': 'user', 'content': user_input})

        for _ in range(MAX_STEPS):
            with console.status("[bold magenta]Thinking...[/bold magenta]", spinner="arc"):
                response = chat(model=MODEL, messages=messages, tools=list(AVAILABLE_TOOLS.values()), options={'temperature': TEMPERATURE}, think=False)


            messages.append(response.message)
            calls = response.message.tool_calls or []

            if not calls:
                content = (response.message.content or "").strip()
                if not content: 
                    messages.append({
                        'role': 'user',
                        'content': 'Continue and call the required tool or provide the final answer.'
                    })
                    continue

                console.print(Panel(Markdown(content), title="[bold green]Agent[/bold green]", border_style="green"))
                break

            for call in calls:
                name = call.function.name
                args = call.function.arguments

                if name not in AVAILABLE_TOOLS: result = json.dumps({'error':'Tool not allowed'})

                else:
                    try:
                        result = AVAILABLE_TOOLS[name](**args)
                    except (TypeError,ValueError,KeyError) as e:
                        result = json.dumps({'error':str(e)})

                console.print(f"\n[yellow]⚙ {name}[/yellow][dim]({args})[/dim]")
                console.print(f"[dim]↳ {result}[/dim]\n")

                messages.append({'role':'tool', 'tool_name':name, 'content':result})
        else:
            console.print("[bold red]Responses limit exceeded[/bold red]")


if __name__ == "__main__":
    run_agent()