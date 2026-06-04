from fastapi import FastAPI, HTTPException, Form
from fastapi.responses import FileResponse, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from supabase import create_client
from sentence_transformers import SentenceTransformer
from groq import Groq
from typing import Optional
import json
import re

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SUPABASE_URL = "https://oftodilejxkxjzwgdyfn.supabase.co"
SUPABASE_KEY = "your-supabase-key"
GROQ_KEY = "your-groq-key" 

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
embedder = SentenceTransformer("all-MiniLM-L6-v2")
groq_client = Groq(api_key=GROQ_KEY)

# In-memory session store: phone -> email
sessions = {}


class ChatRequest(BaseModel):
    query: str
    email: str


def get_author(email: str):
    try:
        res = supabase.table("authors").select("*").eq("email", email).execute()
        return res.data[0] if res.data else None
    except Exception as e:
        print(f"DB error: {e}")
        return None


def rag_search(query: str, top_k: int = 3):
    try:
        query_embedding = embedder.encode(query).tolist()
        res = supabase.rpc("match_chunks", {
            "query_embedding": query_embedding,
            "match_count": top_k
        }).execute()
        chunks = [r["content"] for r in res.data if r["similarity"] > 0.3]
        return "\n\n".join(chunks)
    except Exception as e:
        print(f"RAG error: {e}")
        return ""


def log_query(email: str, query: str, response: str, intent: str, confidence: int):
    try:
        supabase.table("query_logs").insert({
            "email": email,
            "query": query,
            "response": response,
            "intent": intent,
            "confidence": confidence
        }).execute()
    except Exception as e:
        print(f"Log error: {e}")


async def process_query(query: str, email: str):
    if not query or not email:
        raise HTTPException(status_code=400, detail="Query and email are required")

    author = get_author(email)
    if not author:
        return {
            "response": "I couldn't find an account with that email. Please check your email or contact support@bookleafpub.in.",
            "intent": "not_found",
            "confidence": 0,
            "escalate": False
        }

    kb_context = rag_search(query)

    system_prompt = f"""You are BookLeaf's author support AI. Answer the author's query using their personal data and the relevant knowledge base context retrieved via RAG.

Author's personal data:
{json.dumps(author, indent=2)}

Relevant Knowledge Base Context (retrieved via RAG):
{kb_context if kb_context else "No relevant KB context found."}

Rules:
1. Use author data for personal queries (book status, royalty, ISBN, add-ons).
2. Use the knowledge base context for general policy/process questions.
3. Return ONLY a valid JSON object with:
   - "intent": one of [book_status, royalty, isbn, add_ons, author_copy, publishing_timeline, refund, distribution, general, escalate]
   - "confidence": number 0-100
   - "response": your friendly, helpful response to the author
   - "escalate": true if confidence < 80, query is unclear, or it's an uncommon request
4. Keep responses concise and warm.
5. Return ONLY valid JSON, no markdown, no extra text."""

    try:
        completion = groq_client.chat.completions.create(
            model="llama-3.1-8b-instant",
            max_tokens=500,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query}
            ]
        )
        raw = completion.choices[0].message.content.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        result = json.loads(raw)
    except json.JSONDecodeError:
        result = {
            "intent": "general",
            "confidence": 50,
            "response": "I had trouble processing that. Please try again or contact support@bookleafpub.in.",
            "escalate": True
        }
    except Exception as e:
        print(f"Groq error: {e}")
        raise HTTPException(status_code=500, detail="AI service temporarily unavailable")

    log_query(email, query, result.get("response", ""), result.get("intent", ""), result.get("confidence", 0))
    return result


def twiml_response(message: str):
    return Response(
        content=f"""<?xml version="1.0" encoding="UTF-8"?><Response><Message>{message}</Message></Response>""",
        media_type="application/xml"
    )


@app.get("/")
def index():
    return FileResponse("index.html")


@app.post("/chat")
async def chat(req: ChatRequest):
    return await process_query(req.query.strip(), req.email.strip())


@app.post("/whatsapp")
async def whatsapp_webhook(
    Body: Optional[str] = Form(None),
    From: Optional[str] = Form(None),
    To: Optional[str] = Form(None)
):
    message = (Body or "").strip()
    phone = From or ""

    print(f"WhatsApp from {phone}: {message}")

    # Check if we already have their email in session
    if phone in sessions:
        email = sessions[phone]
        result = await process_query(message, email)
        reply = result.get("response", "Sorry, something went wrong.")
        if result.get("escalate"):
            reply += "\n\n⚠️ This has been flagged for human review. Our team will follow up shortly."
        return twiml_response(reply)

    # Check if this message contains an email
    match = re.search(r'[\w.-]+@[\w.-]+\.\w+', message)
    if match:
        email = match.group(0)
        author = get_author(email)
        if author:
            sessions[phone] = email
            return twiml_response(f"Hi {author['name']}! I found your account. How can I help you today? You can ask about your book status, royalties, ISBN, or add-on services.")
        else:
            return twiml_response("I couldn't find an account with that email. Please check your email or contact support@bookleafpub.in.")

    # No email yet - ask for it
    return twiml_response("Welcome to BookLeaf Author Support! 📚 Please reply with your registered email address to get started.")


if __name__ == "__main__":
    import uvicorn
    print("BookLeaf Bot running at http://localhost:8000")
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)