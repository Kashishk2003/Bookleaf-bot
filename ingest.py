from supabase import create_client
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter

SUPABASE_URL = "https://oftodilejxkxjzwgdyfn.supabase.co"
SUPABASE_KEY = "superbase-key"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
model = SentenceTransformer("all-MiniLM-L6-v2")

print("Reading knowledge_base.md...")
with open("knowledge_base.md", "r", encoding="utf-8") as f:
    text = f.read()

print(f"Extracted {len(text)} characters")

splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
chunks = splitter.split_text(text)
print(f"Total chunks: {len(chunks)}")

for i, chunk in enumerate(chunks):
    embedding = model.encode(chunk).tolist()
    supabase.table("knowledge_chunks").insert({
        "content": chunk,
        "embedding": embedding
    }).execute()
    print(f"Inserted chunk {i+1}/{len(chunks)}")

print("Done! Knowledge base ingested into Supabase.")