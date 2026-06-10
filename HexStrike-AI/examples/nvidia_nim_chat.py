"""End-to-end example: build a router from configs/app.yaml, send a chat
request to NVIDIA NIM, and print the response.

Requires the ``NVIDIA_API_KEY`` environment variable to be set to a real
NVIDIA NIM key. Without a key the providers will refuse to make the call
(and the example will print a clear error).
"""

from __future__ import annotations

import asyncio
import os

from hexstrike.providers import (
    ChatRequest,
    Message,
    ModelRouter,
    ProviderAuthError,
    load_config,
)


async def main() -> None:
    if not os.environ.get("NVIDIA_API_KEY"):
        print("⚠  NVIDIA_API_KEY is not set — the call below will fail with ProviderAuthError.")

    router: ModelRouter = load_config("configs/app.yaml")
    print(f"Default provider: {router.default_provider}")
    print(f"Models known to router: {sorted(router.all_routes().keys())}")

    request = ChatRequest(
        model="code-agent",  # routed via configs/app.yaml -> nvidia + Qwen3 Coder
        messages=[
            Message(
                role="system",
                content="You are a concise senior software engineer.",
            ),
            Message(
                role="user",
                content="Write a Python function that returns the n-th Fibonacci number using memoization.",
            ),
        ],
        temperature=0.2,
        max_tokens=512,
    )

    try:
        response = await router.chat(request)
    except ProviderAuthError as exc:
        print(f"Auth error: {exc}")
        return

    print(f"\nModel: {response.model}")
    print(f"Usage: {response.usage}")
    print(f"\n--- Response ---\n{response.content}")


if __name__ == "__main__":
    asyncio.run(main())
