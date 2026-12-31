# My first LangChain agent, it has no tools yet
# How to run (from the agent_app folder): poetry run python agent.py

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

SYSTEM_PROMPT = """You are an assistant for an e-commerce data team.
Answer in the same language as the user, short and clear.
You cannot access the store database yet.
If the user asks about store data, say you cannot check it yet. Never make up numbers."""


def load_settings():
    # read the .env file that is next to this file
    load_dotenv(Path(__file__).resolve().parent / ".env")

    settings = {}
    for name in ["LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"]:
        value = os.getenv(name)
        if not value:
            raise SystemExit(f"{name} is empty. Fill it in agent_app/.env first.")
        settings[name] = value
    return settings


def build_agent(settings):
    llm = ChatOpenAI(
        base_url=settings["LLM_BASE_URL"],
        api_key=settings["LLM_API_KEY"],
        model=settings["LLM_MODEL"],
        temperature=0,
        timeout=60,
    )
    # no tools yet, later they will come from the MCP server
    return create_agent(model=llm, tools=[], system_prompt=SYSTEM_PROMPT)


def ask(agent, question):
    result = agent.invoke({"messages": [{"role": "user", "content": question}]})
    # the last message in the list is the answer from the model
    last_message = result["messages"][-1]
    return last_message.text


def main():
    settings = load_settings()
    agent = build_agent(settings)
    print(f"Agent is ready (model: {settings['LLM_MODEL']}). Type 'exit' to quit.")

    while True:
        question = input("\nYou: ").strip()
        if question.lower() == "exit":
            break
        if not question:
            continue

        try:
            print("Agent:", ask(agent, question))
        except Exception as error:
            print("Error:", error)


if __name__ == "__main__":
    main()
