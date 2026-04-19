# AI-Talent Product Requirements Document (PRD)

## 1. Product Vision & Problem Statement
**Vision**: AI-Talent aims to transform multi-turn profile interviews into highly structured, actionable talent workflows and visually compelling, viral talent reports (Snapshot Posters). 
**Problem**: Traditional talent assessments and career coaching are manual, unstructured, and hard to share. Users lack a quick, visually appealing, and fact-based way to showcase their core strengths and narrative to mentors, peers, or on social media.

## 2. Target User, Narrowest Wedge & Distribution
**Target User**: Career builders, creators, and professionals seeking self-discovery, mentor matching, and personal branding. 
**Narrowest Wedge**: A guided, interactive AI interview that immediately outputs a highly visual, 3:4 aspect ratio "Snapshot Poster" suitable for sharing on Xiaohongshu (RED), backed by a structured evaluation and mentor matching.
**Distribution & Acquisition Strategy**:
- **Entry Hook**: Users discover the product via shared Snapshot Posters on Xiaohongshu. A specific call-to-action (CTA) directs them to a WeChat mini-program or web link.
- **Viral Loop**: The generated poster includes a unique ID and QR code, incentivizing the user to share their "Talent Color" to find similar peers or mentors.

## 3. Core Workflows & Logic
The product operates in two main phases orchestrated via LangGraph:

### Phase 1: Profile Interview (`profile_interview` graph)
- **Goal**: Collect the user's career story and extract highlights.
- **Flow**: `entry -> prepare -> await_user(interrupt) -> extract -> merge -> loop/exit`
- **Quality Gate**:
  - **Highlight Guard**: If the `extract` node fails to identify at least 3 distinct `highlight_moments`, the graph MUST NOT exit. It triggers a `Command(goto="prepare")` with a specific prompt: "You've shared some interesting points, but I'd love to hear a specific story about [X] to really capture your talent."
- **Edge Cases & Resilience**: 
  - **Sparse Inputs**: Proactive industry-specific follow-up for < 10 word answers.
  - **PII Sanitization**: Automatic anonymization of sensitive contact/company data in the `merge` phase.

### Phase 2: Talent Workflow (`talent_workflow` graph)
- **Goal**: Process the `ProfilePacket` into actionable packets and a final report.
- **Flow**: `entry -> intake -> parallel(narrative, workplace, creator, mentor_matching) -> merge`
- **System Resilience**:
  - **Isolated Parallelism**: Each workflow node (`narrative`, `mentor_matching`, etc.) runs in a protected sub-graph. Failures in one do not block the others.
  - **Schema Healing**: LLM parsing errors trigger one "Self-Correction" cycle. If parsing still fails after retry, the system uses a "Static Fallback Packet" populated with generic but safe interpretations based on the `intake_packet`.

## 4. UI/UX & Information Architecture (The Snapshot Poster)
Based on the `v1.0` Design System:
- **Format**: A single-screen "Snapshot Poster" (3:4 ratio for Xiaohongshu virality).
- **Aesthetic Texture**: The poster must apply a "Premium Analog" finish (subtle grain/noise, paper-like texture) to avoid a "flat digital" look.
- **Color Ontology & Mapping**:
  - Executing (森林绿 `#2D5A27`), Influencing (日落橙 `#E67E22`), Relationship (柔雾紫 `#9B59B6`), Strategic (深邃蓝 `#2980B9`).
  - **Fallback**: Default to "Strategic" with an "Exploration Phase" (探索期) theme.
- **Information Hierarchy**:
  1. **Exclusive Nickname**: 48px Serif font.
  2. **Talent Color Blocks**: Gradient backgrounds for primary tags.
  3. **Mentor Vision**: Mentor Name (Bold) + Gold Quote (Italic) + Avatar placeholder.
  4. **Shadow Analysis Summary**: "你曾提到：[具体证据片段]... 这证明了你的 [标签]."
- **Interaction States**:
  - **Build Anticipation**: Display ontology-matched loading messages: "正在解构你的战略思维...", "正在匹配灵魂导师...".
- **Virality Hooks**: Screenshot-friendly gold quotes and tiny Evidence Indexes.

## 5. Technical Architecture & Constraints
- **Framework**: LangGraph-first (one graph per file). 
- **Monitoring & Debugging**:
  - **Trace Recording**: Every interview session and workflow run must be recorded via `trace_recorder.py` for "Vibe Debugging" (qualitative review of LLM narrative quality).
  - **Trace Persistence**: Stored in `trace_store.py` with unique session UUIDs.
- **Separation of Concerns**:
  - `schemas/`: `profile.py`, `workflow.py`, `report.py`, `eval.py`.
  - `services/`: `llm.py`, `mentors.py`.
  - `reporting/`: Server-side PDF rendering via Headless Chrome/ReportLab for 100% layout fidelity.
- **Evaluation-Led Deployment**:
  - All LLM prompt changes MUST be validated against the `T1-T9` eval suites in `eval_cases/` before being promoted from `rule` mode (baseline) to production `deepseek` mode.

## 6. Success Criteria
- **Engagement**: >80% interview completion rate.
- **Virality**: >30% Xiaohongshu share rate.
- **Robustness**: 100% successful schema validation (via healing) and zero graph crashes.

## 7. Deferred to Future Scope (TODOS)
- **Continuous Mentor Network Integration**: Dynamic mentor fetching.
- **Multi-language Support**: Initially Mandarin Chinese only.
- **Client-side PDF Generation**: Currently deferred to server-side for quality.

