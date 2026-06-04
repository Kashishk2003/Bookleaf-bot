# BookLeaf Author Support Bot

An AI-powered multi-channel author support system built for BookLeaf Publishing. Authors can ask questions about their book status, royalties, ISBN, add-on services, and publishing policies via WhatsApp, Email, or a Web Chat UI.

## 🚀 Live Demo
- WhatsApp: +14155238886 (Twilio Sandbox)
- Web UI: Open `index.html` after starting the server

## 🛠️ Tech Stack

| Layer | Tool | Why |
|-------|------|-----|
| LLM | Groq (LLaMA 3.1 8B) | Faster and free vs OpenAI |
| RAG | LangChain + HuggingFace | Local embeddings, no API cost |
| Vector DB | Supabase pgvector | One DB for both author data and vectors |
| Backend | FastAPI | Async, fast, auto-documented |
| Automation | n8n | Self-hostable, visual workflow builder |
| WhatsApp | Twilio Sandbox | Easy WhatsApp integration for testing |
| Database | Supabase (PostgreSQL) | Free, scalable, real-time |

## 📁 Project Structure

```
bookleaf-bot/
├── app.py              # FastAPI backend with RAG pipeline
├── ingest.py           # Knowledge base ingestion script
├── index.html          # Web chat UI
├── knowledge_base.md   # BookLeaf FAQs (add your own)
├── requirements.txt    # Python dependencies
└── README.md
```

## ⚙️ Architecture

```
WhatsApp (Twilio) ──────────────────────────────► FastAPI /whatsapp
                                                        │
Gmail (n8n) ──► Normalize ──► FastAPI /chat ──► RAG Search
                                                        │
Instagram (n8n webhook) ────────────────────►  Supabase Lookup
                                                        │
                                                  Groq LLaMA 3.1
                                                        │
                                              ◄── Response + Logging
```

## 🔄 RAG Pipeline

1. Knowledge base (FAQs PDF) is chunked into 500-char chunks using LangChain
2. Each chunk is embedded using `all-MiniLM-L6-v2` (HuggingFace)
3. Embeddings stored in Supabase pgvector (384 dimensions)
4. On query: embed the query → cosine similarity search → top 3 chunks
5. Inject chunks + author data into Groq prompt → structured JSON response

## 📊 Features

- ✅ Natural language query understanding
- ✅ Author lookup by email from Supabase
- ✅ RAG-powered knowledge base (100 chunks)
- ✅ Confidence scoring (0-100)
- ✅ Auto-escalation to human if confidence < 80%
- ✅ Query logging with intent classification
- ✅ WhatsApp session management (asks for email first)
- ✅ Multi-channel ready (WhatsApp, Email, Instagram)
- ✅ Error handling (DB down, author not found, AI unavailable)

## 🗄️ Database Schema

### authors table
```sql
id, email, name, book_title, final_submission_date, 
book_live_date, royalty_status, isbn, add_on_services
```

### knowledge_chunks table
```sql
id, content, embedding vector(384)
```

### query_logs table
```sql
id, email, query, response, intent, confidence, created_at
```

## 🚀 Setup

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/bookleaf-bot
cd bookleaf-bot
```

### 2. Install dependencies
```bash
pip install fastapi uvicorn supabase groq sentence-transformers langchain-text-splitters pdfplumber flask-cors
```

### 3. Set up Supabase
Run these SQL commands in your Supabase SQL editor:

```sql
-- Enable pgvector
create extension if not exists vector;

-- Knowledge chunks table
create table knowledge_chunks (
  id bigint generated always as identity primary key,
  content text,
  embedding vector(384)
);

-- Match function for RAG
create or replace function match_chunks(query_embedding vector(384), match_count int)
returns table(content text, similarity float)
language sql stable
as $$
  select content, 1 - (embedding <=> query_embedding) as similarity
  from knowledge_chunks
  order by embedding <=> query_embedding
  limit match_count;
$$;

-- Query logs table
create table query_logs (
  id bigint generated always as identity primary key,
  email text,
  query text,
  response text,
  intent text,
  confidence int,
  created_at timestamptz default now()
);
```

### 4. Configure environment variables
Replace these in `app.py` and `ingest.py`:
```python
SUPABASE_URL = "your-supabase-url"
SUPABASE_KEY = "your-supabase-anon-key"
GROQ_KEY = "your-groq-api-key"
```

### 5. Ingest knowledge base
Add your `knowledge_base.md` file to the project root, then:
```bash
python ingest.py
```

### 6. Start the server
```bash
python app.py
```
Server runs at `http://localhost:8000`

### 7. Set up WhatsApp (Twilio)
- Sign up at twilio.com
- Get WhatsApp sandbox number
- Install ngrok: `ngrok http 8000`
- Set Twilio webhook URL to: `https://YOUR_NGROK_URL/whatsapp`

### 8. Set up n8n (Multi-channel)
```bash
npm install -g n8n
n8n start
```
- Import `bookleaf_workflow.json` in n8n
- Add Gmail and Twilio credentials
- Publish the workflow

## 📱 WhatsApp Flow
1. Author messages the bot
2. Bot asks for registered email
3. Author provides email
4. Bot looks up author in Supabase
5. Bot answers using RAG + author data
6. Low confidence → escalates to human

## 🔧 API Endpoints

### POST /chat
```json
{
  "query": "Is my book live yet?",
  "email": "author@example.com"
}
```

Response:
```json
{
  "intent": "book_status",
  "confidence": 95,
  "response": "Your book is live!",
  "escalate": false
}
```

### POST /whatsapp
Twilio webhook endpoint — handles WhatsApp messages with session management.

## 🔮 What I'd Improve
- Deploy to cloud (Railway/Render) for 24/7 availability
- Complete Instagram Messenger API / Gmail Trigger integration
- Build Identity Unification API with fuzzy matching
- Add conversation memory for multi-turn chats
- Add author onboarding flow via WhatsApp

## 📊 Self-Rating
- Zapier/Make/n8n comfort: 6/10
- LangChain/OpenAI integrations: 7/10
- System design & troubleshooting: 8/10

## 🎥 Demo Video
Part 1 - https://www.loom.com/share/a04c12c44f7c4c449b6774a02e5f70ec
Part 2 - https://www.loom.com/share/fd96a24fb35b4b6e8135848a87d1d7f8

## 👤 Author
Kashish Khangarot
