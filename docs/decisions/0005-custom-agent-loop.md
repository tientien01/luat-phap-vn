# 0005 Own Agent Loop Instead of an Agent Framework

Date: 2026-12-17

## Status

Accepted

## Context

M9a adds a tool-calling agent (SPEC §17). It needs budgets (steps, tokens,
time), a guard that rejects amounts not backed by a tool result, mandatory
citation verification, a fallback to the fast path, per-step tracing and
fault-injection tests. The loop must run on any OpenAI-compatible server,
because the Serving Lab later drives it with a self-hosted model on vLLM.
Target job descriptions name agentic workflows and tool use; one names
LangGraph. A direct competitor (Agentic-RAG-Traffic-Law) uses LangGraph with
parallel agents.

## Decision

Write the loop in-house as an explicit state machine:
plan → call tool → observe → … → `finish` → verify → respond, or fallback.
Tool arguments are Pydantic models; the LLM interface is `ChatModel` with tool
calling in the OpenAI schema. No agent framework dependency.

## Alternatives Considered

1. LangGraph: graph of nodes with checkpointer and human-in-the-loop support.
   Strong fit for M9b (conversation state, clarifying questions); heavier
   dependency; budgets, guards and fault injection go through its callback and
   state APIs.
2. OpenAI Agents SDK or Pydantic AI: least code; hides the parts this project
   wants to measure and explain (retry, budget, guard); provider support
   varies.
3. Own loop (chosen): about 400–600 lines; every step is visible, testable and
   traced; only the OpenAI tool schema is assumed.

## Consequences

Positive:

- Budgets, the number guard, verification and fallback are plain code with
  direct unit and fault-injection tests.
- Any OpenAI-compatible endpoint (Azure, vLLM) drives the same loop.
- The design can be explained step by step in interviews.

Tradeoffs:

- Conversation state and human-in-the-loop for M9b must be built, not reused.
- No ecosystem integrations (LangSmith, prebuilt nodes).

## Follow-Up

- Keep the states explicit so that a LangGraph port is a one-to-one mapping
  of states to nodes.
- Revisit at M9b planning: if conversation state and `ask_user` cost more
  than a port, port the loop to LangGraph and record a superseding decision.
