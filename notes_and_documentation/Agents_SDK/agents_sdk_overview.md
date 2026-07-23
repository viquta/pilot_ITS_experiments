# OpenAI Agents SDK Overview

The OpenAI Agents SDK is a lightweight Python framework for building agentic applications with a small number of core abstractions. It is designed to let you create LLM-powered workflows quickly without introducing a lot of framework complexity.

## What it provides

At a high level, the SDK gives you:

- Agents: LLMs configured with instructions, tools, and behavior
- Tool calling: Python functions can be exposed to the model as tools
- Handoffs / agent delegation: one agent can delegate work to another specialist agent
- Guardrails: safety and validation checks that can run alongside the agent loop
- Sessions and memory: ways to keep state across turns or runs
- MCP tools: integration with the Model Context Protocol so agents can use external tools and context sources through a standard transport
- Built-in tracing: visibility into multi-step agent execution for debugging and monitoring

## Core idea

The SDK manages the agent loop for you: the model can call tools, receive results, and continue reasoning until the task is complete. This makes it easier to build workflows such as research assistants, coding agents, structured task execution, or multi-agent orchestration.

## Simple example

```python
from agents import Agent, Runner

agent = Agent(name="Assistant", instructions="You are a helpful assistant")

result = Runner.run_sync(agent, "Write a haiku about recursion in programming.")
print(result.final_output)
```

## When to use it

Use the Agents SDK when you want:

- a managed agent runtime instead of manually handling turn-by-turn orchestration
- tool use, guardrails, or multi-agent delegation
- tracing and observability for debugging agent behavior
- a Python-first approach to coding agent workflows

## In one sentence

The OpenAI Agents SDK is a Python framework for building controllable, tool-using, multi-step AI agents with a simple set of primitives and built-in runtime support.

MCP support is especially useful when you want an agent to work with external tools or data sources in a standardized way. The SDK can connect to hosted MCP servers, Streamable HTTP servers, SSE-based servers, and stdio-based servers, which makes it practical for integrating local filesystems, remote services, and reusable tool ecosystems without rewriting the agent runtime.

## Source reference

This overview is based on the official OpenAI Agents SDK documentation:

- Main site: https://openai.github.io/openai-agents-python/
- Why use the SDK: https://openai.github.io/openai-agents-python/#why-use-the-agents-sdk
- Agents SDK vs Responses API: https://openai.github.io/openai-agents-python/#agents-sdk-or-responses-api
- Quickstart: https://openai.github.io/openai-agents-python/quickstart/
- Agent orchestration / handoffs: https://openai.github.io/openai-agents-python/multi_agent/
- Tracing: https://openai.github.io/openai-agents-python/tracing/
- MCP tools: https://openai.github.io/openai-agents-python/mcp/