"""RAG 服务 - FastAPI 入口"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel, Field
from services.rag_service.retriever.rag_service import rag_service
from shared.utils.logger import logger


class SearchRequest(BaseModel):
    query: str
    n_results: int = Field(default=3, ge=1, le=10)


class AskRequest(BaseModel):
    question: str
    use_rag: bool = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("RAG 服务启动，初始化知识库...")
    await rag_service.initialize()
    yield


app = FastAPI(title="VDTS 医疗 RAG 服务", version="0.1.0", lifespan=lifespan)


@app.post("/rag/search")
async def search(req: SearchRequest):
    docs = await rag_service.search(req.query, req.n_results)
    return {"query": req.query, "results": docs, "count": len(docs)}


@app.post("/rag/ask")
async def ask(req: AskRequest):
    if req.use_rag:
        result = await rag_service.ask(req.question)
    else:
        from shared.llm.client import chat_completion
        answer = await chat_completion("你是医疗健康助手。", req.question)
        result = {"question": req.question, "answer": answer, "sources": []}
    return result


@app.get("/rag/health")
async def health():
    return {"status": "healthy", "documents_count": rag_service.collection.count()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8006)
