# -----------------------------
# CLI entry
# -----------------------------
from capstone.app.graph import AssistantState, compile_app

if __name__ == "__main__":
    app = compile_app()
    config = {"configurable": {"thread_id": "1"}}
    while True:
        query = input("User> ").strip()
        if not query or query.lower() in {"exit", "quit"}:
            break
        state = AssistantState(query=query)
        result = app.invoke(state, config=config)
        print(result["answer"])
        print(f"Intent={result['intent']}  |  Errors={result['errors']}\n---")