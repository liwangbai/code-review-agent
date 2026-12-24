"""
Phase 2 热身 Demo —— 感受 RAG 的完整流程。

跑完后可以删掉: rm scripts/rag_demo.py
"""

# 1. 嵌入：把文本变成向量
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

# 模拟代码库里的几个函数
code_snippets = [
    "def validate_email(email: str) -> bool: check email format with regex",
    "def create_user(username: str, email: str) -> User: insert into database",
    "def login(username: str, password: str) -> str: verify credentials return JWT",
    "def send_welcome_email(user: User) -> None: send email via SMTP",
    "def calculate_tax(amount: float) -> float: apply 8.5% tax rate",
]

print("→ 嵌入中...")
embeddings = model.encode(code_snippets)
print(f"   5 段代码 → {embeddings.shape} (5个片段, 每个384维)")

# 2. 入库：存到 ChromaDB
import chromadb

client = chromadb.Client()  # 内存模式，不落盘
collection = client.create_collection("demo_repo")

for i, (code, emb) in enumerate(zip(code_snippets, embeddings)):
    collection.add(
        ids=[f"func_{i}"],
        embeddings=[emb.tolist()],
        documents=[code],
    )

# 3. 检索：模拟审查时搜相似代码
queries = [
    "check if email is valid",      # 应该命中 validate_email
    "user authentication login",    # 应该命中 login
    "calculate money amount tax",   # 应该命中 calculate_tax
]

print("\n→ 检索结果:")
for q in queries:
    q_emb = model.encode([q])
    results = collection.query(query_embeddings=q_emb.tolist(), n_results=2)
    print(f"\n  查询: 「{q}」")
    for doc, dist in zip(results["documents"][0], results["distances"][0]):
        print(f"    [{dist:.3f}] {doc[:60]}...")
