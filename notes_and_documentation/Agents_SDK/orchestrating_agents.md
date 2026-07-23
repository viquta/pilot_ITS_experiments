site https://openai.github.io/openai-agents-python/multi_agent/


# Orchestrating Agents

## Overview

The OpenAI Agents SDK supports two primary ways to orchestrate multi-agent workflows:

1. Orchestrating via LLM
2. Orchestrating via code

The key idea is that agent orchestration is not only about one model running one task. It is about deciding which agent should run, when it should run, and how outputs should be passed between agents.

## Core orchestration patterns

### 1. Orchestrating via LLM

This pattern lets the LLM decide how to solve the task by using its reasoning and available tools. The SDK supports this via:

- agents with tools
- handoffs to specialist agents
- agent delegation for bounded subproblems

The docs highlight two main SDK patterns:

- Agents as tools: a manager agent stays in control of the conversation and calls specialist agents through `Agent.as_tool()`.
- Handoffs: a triage agent routes the conversation to a specialist, and that specialist becomes the active agent for the rest of the turn.

Use agents as tools when you want one top-level agent to keep ownership of the final answer while using specialists for narrow subtasks. Use handoffs when the routing itself is part of the workflow and the specialist should take over the next part of the interaction.

A useful design principle from the docs is to keep agents specialized. Instead of one general-purpose agent being expected to do everything, the system is more effective when you create agents that excel at one kind of task.

### 2. Orchestrating via code

This pattern is more deterministic and predictable. Instead of relying on the model to decide the workflow, you explicitly design the control flow in Python.

Common examples from the docs:

- structured outputs that classify work and choose the next agent
- chained multi-step workflows, such as research -> outline -> draft -> critique -> improve
- evaluator loops, where one agent tries a task and another agent checks the result until it passes
- parallel execution using Python primitives like `asyncio.gather`

This approach is often better when you care about speed, cost, reliability, and repeatability.

The **visualization page** is useful when you want to inspect how an agent run actually unfolded. It helps you understand the structure of the workflow, see where handoffs or tool calls occurred, and debug why a multi-agent run took a particular path. In practice, this is a good companion to tracing and runtime debugging when you are tuning orchestration behavior.

## Practical guidance

The docs recommend:

- writing strong prompts so agents understand available tools and constraints
- monitoring production behavior and iterating on prompts
- letting agents introspect and improve through loops or error feedback
- using evals to improve agent performance over time

## Suggested design for a multi-agent + MCP setup

A simple ad-hoc architecture could be:

- a manager or triage agent that interprets the user request
- specialist agents for focused domains such as planning, coding, review, or document generation
- MCP servers exposed as tools for external capabilities such as retrieval, file access, or structured workflows

In this setup:

- the manager decides which specialist should handle the subtask
- the specialist uses MCP-backed tools when needed
- the manager or orchestrator combines the results into the final response

## Source reference

This write-up is based on the official OpenAI Agents SDK multi-agent orchestration documentation:

- Agent orchestration page: https://openai.github.io/openai-agents-python/multi_agent/
- Related guides:
  - Tools: https://openai.github.io/openai-agents-python/tools/
  - Handoffs: https://openai.github.io/openai-agents-python/handoffs/
  - Running agents: https://openai.github.io/openai-agents-python/running_agents/
  - Quickstart: https://openai.github.io/openai-agents-python/quickstart/
  - Visualization: https://openai.github.io/openai-agents-python/visualization/
