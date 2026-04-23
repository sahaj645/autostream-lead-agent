# AutoStream AI Agent

A production-grade conversational AI agent for lead capture with intent detection, RAG-powered knowledge retrieval, and stateful multi-turn memory. Built with Python 3.11, LangGraph, and Google Gemini 1.5 Flash.

AutoStream is an automated video editing platform that enables content creators to export professional-quality videos at scale with AI-powered captions, smart editing, and 4K resolution support.

## Quick Start

```bash
# Clone the repository
git clone https://github.com/sahaj645/autostream-lead-agent.git
cd autostream-lead-agent

# Create and activate virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env and add your GOOGLE_API_KEY

# Run the agent
python main.py
```

## Architecture

### Design Philosophy: Why LangGraph?

The AutoStream agent leverages **LangGraph over plain LangChain or AutoGen** for several architectural reasons:

1. **Explicit State Machine**: LangGraph provides a declarative StateGraph that explicitly models the agent as a deterministic state machine. This ensures predictable flow and easier debugging compared to AutoGen's implicit agent loops or LangChain's ad-hoc orchestration.

2. **Conditional Edge Routing**: The agent classifies user intent (greeting → greeting response, inquiry → RAG-powered answer, high_intent → lead collection) using conditional edges. This is more transparent and testable than AutoGen's tool-use delegation.

3. **Native State Persistence**: LangGraph's built-in MemorySaver checkpoint system persists AgentState across turns using thread_id. Without this, maintaining lead_data, awaiting_field, and message history across 5–6 conversational turns would require custom session management.

4. **Reduced Hallucination**: By routing inquiry intents through RAG before LLM response generation, and injecting verified knowledge base context into the system prompt, we prevent the LLM from fabricating pricing, features, or policies.

### AgentState & State Flow

The **AgentState TypedDict** is the central hub:

```python
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]  # LangGraph reducer
    intent: str                                           # greeting | inquiry | high_intent
    lead_data: dict                                       # {name, email, platform}
    lead_captured: bool                                   # True after mock_lead_capture()
    awaiting_field: str | None                            # Current field being requested
    rag_context: str                                      # Retrieved KB for this turn
```

**Flow**:
1. User input appends HumanMessage to messages
2. `classify_intent` node infers intent using LLM
3. `route_intent` conditional edge dispatches to greeting/inquiry/lead flow
4. Each handler generates AIMessage, updates state (e.g., awaiting_field, lead_data)
5. LangGraph merges new messages via the add_messages reducer
6. MemorySaver persists state to disk keyed by thread_id

### MemorySaver & Cross-Turn Memory

Each chat session receives a unique thread_id. LangGraph's MemorySaver stores checkpoints after each invoke:

```python
config = {"configurable": {"thread_id": thread_id}}
result = app.invoke(state, config=config)
```

Between turns, state is reconstructed from the checkpoint, preserving:
- Full conversation history (messages)
- Partial lead_data (name, email already collected)
- Current awaiting_field (e.g., "email" if name was provided)

This enables the natural 3-step flow: ask for name → store → ask for email → store → ask for platform → capture.

### RAG Pipeline: No Hallucination

The **keyword-based RAG** in `agent/rag.py` eliminates fabrication:

1. `load_knowledge_base()` reads data/knowledge_base.json once and caches it
2. `retrieve(query, kb)` matches query keywords (price, plan, refund, etc.) against KB sections
3. Retrieved context is injected into the system prompt: *"Answer ONLY from the knowledge base. Do not hallucinate."*
4. Without keyword match, fallback returns brief product overview (not speculation)

Example: Query "How much is Pro?" → retrieves pricing section → LLM answers $79/month (verified, not guessed).

### Lead Capture Guard

The `handle_lead` node implements a 3-field collection flow with guards:

```python
# Step A: Determine missing fields (name → email → platform order)
# Step B: Parse user input, validate email with regex
# Step C: All fields present? Call mock_lead_capture with assertion:
assert all([name, email, platform])  # Prevents premature capture
```

The assertion prevents scenarios where incomplete data is saved, ensuring data quality.

---

## WhatsApp Integration via Webhooks

### Full Integration Plan

The AutoStream agent can be deployed as a WhatsApp chatbot using Meta's Cloud API. Here's the complete flow:

#### Step 1: Set Up Meta WhatsApp Business API

1. Go to [Facebook Business Manager](https://business.facebook.com/)
2. Create/link a WhatsApp Business Account
3. Generate an API token (keep it secret; add to .env)
4. Note your Business Account ID and Phone Number ID

#### Step 2: Create a FastAPI Webhook Endpoint

Deploy a FastAPI server with these endpoints:

```python
# webhook.py (FastAPI server)
from fastapi import FastAPI, Request
from agent.graph import app, create_initial_state

app_fastapi = FastAPI()

@app_fastapi.get("/webhook")
async def verify_webhook(request: Request):
    """Meta webhook verification handshake."""
    hub_challenge = request.query_params.get("hub.challenge")
    if hub_challenge:
        return {"status": "ok", "challenge": hub_challenge}
    return {"status": "error"}

@app_fastapi.post("/webhook")
async def handle_message(request: Request):
    """Handle incoming WhatsApp messages."""
    data = await request.json()
    
    # Extract incoming message metadata
    try:
        message = data["entry"][0]["changes"][0]["value"]["messages"][0]
        phone_number = message["from"]  # Use as thread_id
        user_text = message["text"]["body"]
        
        # Invoke agent with phone_number as thread_id for state persistence
        config = {"configurable": {"thread_id": phone_number}}
        result = app.invoke(
            {"messages": [HumanMessage(content=user_text)], ...},
            config=config
        )
        
        # Extract last AIMessage
        agent_response = result["messages"][-1].content
        
        # Send response back via WhatsApp API
        response_payload = {
            "messaging_product": "whatsapp",
            "to": phone_number,
            "type": "text",
            "text": {"body": agent_response}
        }
        
        async with httpx.AsyncClient() as client:
            await client.post(
                f"https://graph.instagram.com/v20.0/{PHONE_NUMBER_ID}/messages",
                headers={"Authorization": f"Bearer {API_TOKEN}"},
                json=response_payload
            )
        
        return {"status": "ok"}
    except Exception as e:
        return {"status": "error", "error": str(e)}
```

#### Step 3: Deploy with HTTPS (Required by Meta)

Meta's webhook verification requires HTTPS. Deploy on:
- **Railway.app** (free tier available): `railway up`
- **Render.com** (auto-HTTPS): Connect GitHub repo
- **Heroku** (with custom domain + SSL)

#### Step 4: Register Webhook with Meta

In Facebook App Dashboard:
1. Go to WhatsApp > Configuration
2. Set Webhook URL: `https://yourdomain.com/webhook`
3. Verify Token: `random_string` (store in .env)
4. Subscribe to: `message`

#### Step 5: Per-User State Persistence

The key insight: use **phone_number as thread_id**. This ensures:
- Each user's conversation is independent
- Lead data persists across messages (e.g., user says "John", then later "john@ex.com")
- MemorySaver prevents name re-asking on second conversation

---

## Project Structure

```
autostream-agent/
├── agent/
│   ├── __init__.py           # Module initialization
│   ├── graph.py              # LangGraph StateGraph definition + MemorySaver
│   ├── nodes.py              # Five node functions (intent, RAG, greeting, inquiry, lead)
│   ├── state.py              # AgentState TypedDict definition
│   ├── rag.py                # Keyword-based RAG retrieval from KB
│   └── tools.py              # mock_lead_capture tool + email validation
├── data/
│   └── knowledge_base.json   # AutoStream pricing, features, policies
├── tests/
│   ├── __init__.py
│   ├── test_intent.py        # Intent classification tests
│   ├── test_rag.py           # RAG retrieval tests
│   └── test_lead_capture.py  # Lead capture flow tests
├── main.py                   # CLI runner: interactive chat loop
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── .gitignore               # Git ignore rules
└── README.md                # This file
```

## Running Tests

```bash
# Run all tests with verbose output
pytest tests/ -v

# Run specific test file
pytest tests/test_intent.py -v

# Run with coverage
pytest tests/ --cov=agent --cov-report=html
```

### Test Structure

- **test_intent.py**: Mocks LLM to verify classification (greeting, inquiry, high_intent, fallback)
- **test_rag.py**: Tests retrieval accuracy for pricing, refund, feature queries
- **test_lead_capture.py**: Tests 3-field collection, email validation, lead capture trigger

---

## Features

### Intent Classification
Classifies user messages into:
- **greeting** → warm welcome response
- **inquiry** → RAG-powered knowledge base answer
- **high_intent** → initiate lead collection flow

### RAG-Powered Knowledge Base
- Keyword-based retrieval (no vector DB needed)
- Prevents hallucination by anchoring LLM to verified product info
- Covers pricing, features, support policies, refund policy, trial info

### Stateful Lead Collection
- **3-step flow**: name → email → platform
- **Email validation** using regex
- **Partial state recovery**: if user returns tomorrow, remembers they said "John"
- **Guard clause**: prevents premature capture without all fields

### Multi-Turn Memory
- LangGraph MemorySaver persists state across turns
- Thread-based isolation (thread_id per session)
- Conversation history always available for context

### Colored CLI
Uses colorama for readable terminal output:
- User input in CYAN
- Agent responses in GREEN
- System messages in YELLOW

---

## Configuration

### Environment Variables

Create a `.env` file:

```
ANTHROPIC_API_KEY=sk-ant-...
```

Never commit `.env` to git; use `.env.example` as template.

---

## Example Conversation

```
╔════════════════════════════════════════════════════╗
║           Welcome to AutoStream AI!        ║
║     Automated video editing for creators           ║
║         Type "/quit" to exit anytime               ║
╚════════════════════════════════════════════════════╝

You: Hi there!
AutoStream: Hey! Welcome to AutoStream, your go-to platform for automated video editing. How can I help you today?

You: How much does the Pro plan cost?
AutoStream: The Pro plan is $79/month and includes unlimited video exports in 4K, AI-powered captions, priority rendering, and 24/7 live support.

You: That sounds great! I want to start my free trial.
AutoStream: Awesome! I'd love to help you get started. To complete your trial setup, what's your full name?

You: Sarah Chen
AutoStream: Great to meet you, Sarah! What's your email address?

You: sarah.chen@techco.com
AutoStream: Perfect! One last question: which platform are you using to reach us (e.g., WhatsApp, web)?

You: Web
AutoStream: ✅ Lead captured: Sarah Chen | sarah.chen@techco.com | Web
Perfect! I've captured your information. Your lead ID is LEAD-74392. Our team will follow up with you shortly. Thanks for choosing AutoStream!
```

---

## Deployment

### Local Development
```bash
python main.py
```

### Docker
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "main.py"]
```

### WhatsApp Webhook (Railway/Render)
See "WhatsApp Integration via Webhooks" section above.

---

## Performance & Cost

- **LLM**: Google Gemini 1.5 Flash ($0.075 per 1M input tokens, $0.30 per 1M output tokens)
- **Typical conversation**: 3–6 turns = ~500–1000 tokens per user (≈$0.00025–$0.0005)
- **RAG latency**: Keyword matching is instant; no embedding costs

---

## Security Guardrails

✅ No hardcoded API keys (use os.getenv)
✅ Email validation prevents invalid entries
✅ Lead capture assertion guards against incomplete data
✅ LLM instantiated once at module level (no re-init per turn)
✅ Knowledge base cached after first load
✅ Type hints on all node functions (AgentState → dict)
✅ Specific exception handling (no bare except)

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `GOOGLE_API_KEY not set` | Create `.env` with your key |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| `LLM timeouts` | Check API key; ensure internet connection |
| `MemorySaver not persisting` | Thread IDs must match across invokes |
| `Email validation too strict` | Adjust regex in `tools.py` `validate_email()` |

---

## License

MIT

---

## Support

For issues or questions:
1. Check troubleshooting section above
2. Review test files for usage examples
3. File an issue on GitHub

---

**Built with ❤️ for content creators** | AutoStream AI Agent v1.0.0
