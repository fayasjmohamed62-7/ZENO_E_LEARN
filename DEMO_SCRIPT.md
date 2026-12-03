# 3-Minute Hackathon Demo Script

## Timing Outline

### 0:00 - 0:30: Problem & Product Intro
- **Spoken**: "Most local LLM demos are basic chat interfaces that struggle with exact math, document retrieval, and persistent workflows. ZENO AI is an offline-first local agent studio that runs entirely on a single consumer laptop with 16 GB of RAM, powered by Ollama and Qwen2.5:7B."
- **Action**: Display ZENO AI in browser at `http://127.0.0.1:8000`. Point out the `qwen2.5:7b READY` status badge and the Light/Dark theme toggle.

### 0:30 - 1:00: Adaptive Specialist Routing
- **Spoken**: "Instead of running six separate heavyweight models, ZENO uses Adaptive Specialist Routing to direct queries to specialized prompt profiles."
- **Action**: Click the prompt chip `Explain recursion in C`.
- **Result**: Show the `Code Specialist` badge, formatted syntax-highlighted code block, and copy button.

### 1:00 - 1:35: Safe Tool Execution & Audit Trace
- **Spoken**: "Local 7B models frequently make arithmetic errors. ZENO routes calculations to a safe AST-parsed math tool rather than guessing."
- **Action**: Click `Calculate (17 * 23) + sqrt(81)`.
- **Result**: Show the instant answer `400`. Expand the `What ZENO did` audit panel to reveal the calculator call, input expression, output `400.0`, and execution time in milliseconds.

### 1:35 - 2:15: Local Document RAG
- **Spoken**: "ZENO includes private, local document search using SQLite full-text search without external vector databases."
- **Action**: Upload a sample file (e.g., `sample_notes.txt`). Ask: `According to my uploaded file, what are the key points?`
- **Result**: Show the `Document Specialist` badge, cited document name, relevant chunk excerpt, and grounded summary.

### 2:15 - 2:40: Multi-Step Planning & Effort Levels
- **Spoken**: "With the Effort selector (Fast, Balanced, Deep), ZENO can plan multi-step workflows."
- **Action**: Set Effort to `Balanced` and click `Plan a 3-day Python study routine`.
- **Result**: Show the structured step-by-step roadmap from the `Planning Specialist`.

### 2:40 - 3:00: Persistence & Resilient Offline Behavior
- **Spoken**: "All sessions persist in SQLite. If Ollama is offline, the interface degrades gracefully with clear recovery instructions rather than crashing."
- **Action**: Refresh the page to show conversation history intact.
