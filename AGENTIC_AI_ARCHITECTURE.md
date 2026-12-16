# KALAI Agentic AI Architecture & Integration Report

## 1. Overview
The KALAI platform (`e:\KALAI-CONNECT`) has been additively upgraded on branch `feat-agentic-ai` with **One Central AI Orchestrator** (`CentralOrchestrator`) and **Nine Specialised AI Agents**, strictly preserving all existing frontend pages, colour palette, authentication, database tables, deterministic engines, and API endpoints.

## 2. Central Orchestrator & Guardrails
- **Orchestrator**: `backend/app/agents/orchestrator.py` (`CentralOrchestrator`, singleton `orchestrator`)
- **Contracts**: `backend/app/agents/contracts.py` (`AgentRequest`, `AgentResponse`, `AgentExecutionStep`, `OrchestratorRequest`, `OrchestratorResponse`)
- **Base Class & RBAC**: `backend/app/agents/base.py` (`BaseAgent` validates `allowed_roles`, records `latency_ms`, and captures exceptions)
- **Central Gemini Adapter**: `backend/app/services/gemini_service.py` (`GeminiClientAdapter`, model `gemini-3.5-flash-lite`, configurable token/retry/timeout bounds via `.env`, multimodal image/audio support, and deterministic fallback telemetry)
- **Safety & Execution Controls**:
  - `AGENT_MAX_STEPS` (`8` default) & `AGENT_WORKFLOW_TIMEOUT_SECONDS` (`45` default)
  - Loop prevention via `visited_agents` tracking per workflow
  - `idempotency_key` deduplication cache per `(user_id, key)`
  - Mandatory **Human Approval Gate** (`human_approval_required=True` for product publishing, capacity splits, counter-offers, and MOQ demand conversions)
  - Additive execution audit table `agent_execution_logs` (`alembic/versions/5910fe5512c7_add_agent_execution_logs.py`) + `AuditLog` entries

## 3. Nine Specialised Agents (`backend/app/agents/specialised/`)
1. **VoiceAgent** (`voice_agent.py`): Multilingual speech/text extraction (`speech_service.py` + Gemini) and calendar capacity utterance parsing.
2. **ProductAgent** (`product_agent.py`): Multilingual listing drafts, strict `declared_vs_observed` claim separation, and moodboard brief translation.
3. **PassportAgent** (`passport_agent.py`): Digital Craft Passport IDs, tamper hashes, QR SVG minting (`qr_service.py`), and owner-scoped RBAC checks.
4. **PricingAgent** (`pricing_agent.py`): Deterministic cost, break-even, minimum wage, and profit math via `profit_engine.py`, with localized explanations.
5. **MatchingAgent** (`matching_agent.py`): Real artisan/product ranking using `allocation_engine.get_artisan_open_capacity` and `confidence_engine.compute_promise_confidence`.
6. **CollaborationAgent** (`collaboration_agent.py`): Multi-artisan bulk production splits, capacity shortfall/deadline risk detection, never auto-confirming allocations.
7. **NegotiationAgent** (`negotiation_agent.py`): Bilingual bulk requirement translation, below-cost enquiry inspection, and counter-offer message drafting (`final_deal_locked=False`).
8. **DemandAgent** (`demand_agent.py`): Aggregates compatible buyer enquiries into `potential_demand` (`is_confirmed_order=False`) strictly separated from `confirmed_orders`.
9. **GrowthCoachAgent** (`growth_coach_agent.py`): Role-restricted (`artisan`, `cooperative`, `admin`) business coaching strictly grounded in the artisan's verified DB records.

## 4. API Endpoints Added / Connected
- `GET /api/agents/registry` — Lists all 9 agents, allowed roles, and Gemini status
- `POST /api/agents/orchestrate` — Executes multi-agent workflows (`PRODUCT_CREATION`, `BULK_COLLABORATION`, `BUYER_DISCOVERY`, `NEGOTIATION_ASSIST`, `DEMAND_AGGREGATION`, `PRICING_ANALYSIS`, `PASSPORT_GENERATION`, `GROWTH_COACHING`, `VOICE_CAPACITY`, `DESIGN_BRIEF`)
- `POST /api/agents/{agent_name}/run` — Direct single-agent execution with RBAC + logging
- `POST /api/agents/voice/transcribe` — Multipart audio + transcript extraction via `VoiceAgent`
- `GET /api/agents/logs` — Role-scoped execution logs from `agent_execution_logs`
- `GET /api/enquiries/{enquiry_id}/negotiation-assist` — Powered by `NegotiationAgent` + `profit_engine`
- `GET /api/demand-groups/agent-summary` — Powered by `DemandAgent`
- `POST /api/bulk-requirements/{bulk_id}/collaboration-plan` — Multi-agent bulk plan via `CentralOrchestrator`
- Existing endpoints (`POST /api/ai/voice-to-product`, `POST /api/capacity/voice-parse`, `POST /api/bulk-requirements`, `POST /api/design-studio/translate-brief`, `POST /api/growth-coach/ask`, `GET /api/matching/recommendations`) remain 100% backwards-compatible and delegate through the upgraded orchestrator/agents.

## 5. Verification Results
- `backend/tests/test_agentic_ai.py`: **6 / 6 tests passed** (9-agent registry, clarification & audio upload, passport RBAC + pricing + matching, 380-unit pooled demand separation & negotiation counter-offer, growth coach isolation, multi-agent E2E workflows, idempotency, DB logging, and Gemini outage fallback).
- `backend/tests/test_kalai_connect.py`: **6 / 6 existing regression tests passed**.
