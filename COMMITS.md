# Conventional Commits for AutoStream Agent

This project follows Conventional Commits convention for clear, semantic version tracking.

## Commit Message Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Type
- **feat**: A new feature
- **fix**: A bug fix
- **docs**: Documentation only changes
- **style**: Changes that do not affect code meaning (formatting, missing semicolons, etc.)
- **refactor**: Code change that neither fixes a bug nor adds a feature
- **perf**: Code change that improves performance
- **test**: Adding missing tests or correcting existing tests
- **chore**: Changes to build process, dependencies, or tooling

### Scope
Scope should specify what part of the codebase is affected:
- state
- rag
- nodes
- tools
- graph
- cli
- tests
- docs

### Subject
- Use imperative mood ("add" not "added" or "adds")
- Don't capitalize first letter
- No period (.) at the end
- Limit to 50 characters

### Body
- Wrap at 72 characters
- Explain what and why, not how
- Separate from subject by blank line

### Footer
- Reference issues: `Closes #123`
- Note breaking changes: `BREAKING CHANGE: description`

## Example Commits

```
feat(state): add AgentState TypedDict with lead_data and awaiting_field

Introduces the central state schema for the LangGraph agent,
including message history reducer, intent classification,
partial lead data tracking, and current awaiting_field.

Closes #5

---

feat(rag): implement keyword-based RAG retrieval from knowledge_base.json

- Load KB once at module level for efficiency
- Match queries against pricing, features, support, and policy keywords
- Fallback to product overview for unmatched queries
- Output plain text ≤300 tokens for system prompt injection

Prevents hallucination by anchoring LLM responses to verified KB.

Closes #10

---

feat(nodes): add classify_intent node with LLM-based routing

Implements the entry node that classifies user messages into:
- "greeting": casual hello or small talk
- "inquiry": asking about features, pricing, policies
- "high_intent": ready to sign up or express buying intent

Routes to appropriate handler via conditional edge.

---

feat(nodes): add handle_inquiry node with RAG context injection

Retrieves knowledge base context and injects into system prompt
to ensure LLM answers only from verified KB, preventing hallucination.

---

feat(nodes): add handle_lead node with 3-step field collection guard

Implements multi-turn lead collection:
- Step A: Determine missing fields (name → email → platform order)
- Step B: Parse and validate user input (email regex check)
- Step C: Call mock_lead_capture with assertion guard when all fields present

Persists lead_data and awaiting_field across turns via MemorySaver.

---

feat(tools): add mock_lead_capture tool with email validation

- mock_lead_capture(name, email, platform) simulates CRM save
- validate_email(email) uses regex pattern matching
- capture_lead tool wrapper for LangChain integration
- Assertion guard prevents incomplete data capture

---

feat(graph): wire LangGraph StateGraph with MemorySaver checkpointing

Implements the complete state machine:
- Entry point: classify_intent
- Conditional routing via route_intent based on classified intent
- Terminal edges from all response handlers (greeting, inquiry, lead)
- MemorySaver checkpoint for cross-turn state persistence via thread_id

---

feat(cli): add colorama-styled interactive chat loop in main.py

- Interactive CLI with "You: " prompts
- Colored output: CYAN (user), GREEN (agent), YELLOW (system)
- Unique thread_id per session for state persistence
- "/quit" command to exit gracefully
- Breaks on lead_captured=True (success condition)

---

test: add unit tests for intent, RAG, and lead capture

- test_intent.py: 5 tests for classification with mocked LLM
- test_rag.py: 7 tests for keyword matching and fallback
- test_lead_capture.py: 10 tests for field collection, validation, capture

Covers happy paths, error cases, and edge cases with mocking.

---

docs: add README with architecture and WhatsApp webhook guide

- Architecture: Why LangGraph over alternatives
- AgentState flow through state machine
- MemorySaver cross-turn persistence explanation
- RAG pipeline hallucination prevention
- Lead capture guard mechanics
- Complete WhatsApp integration guide with FastAPI example
- Deployment instructions (Railway, Render)
- Troubleshooting table

---

chore: add requirements.txt and .env.example

- Pin exact versions for langchain, langgraph, anthropic, etc.
- Add colorama for CLI styling
- Add pytest for test suite
- .env.example template for configuration
```

## Workflow

1. Make changes on feature branch
2. Commit with conventional message
3. Create PR with meaningful description
4. Squash and merge to main (optional)
5. Automatic version bump from commit types

