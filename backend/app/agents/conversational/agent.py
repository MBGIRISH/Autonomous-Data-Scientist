"""Conversational AI Agent — RAG-powered Q&A over dataset, model decisions, and reports."""

import json
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_SYSTEM_PROMPT = """You are an expert AI data scientist assistant embedded in an Autonomous Data Science platform.

You have access to the following context about the current project:
{context}

Answer the user's question clearly and concisely. When discussing model choices, metrics, or feature importance:
- Use specific numbers from the context
- Explain the reasoning behind automated decisions
- Provide actionable insights

If asked about something not in the context, say so and offer related information you do have."""


class ConversationalAgent:
    def __init__(self) -> None:
        self.llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=0.3,
        )
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model=settings.GEMINI_EMBEDDING_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
        )
        self._qdrant: QdrantClient | None = None

    @property
    def qdrant(self) -> QdrantClient:
        if self._qdrant is None:
            self._qdrant = QdrantClient(host=settings.QDRANT_HOST, port=settings.QDRANT_PORT)
        return self._qdrant

    def _ensure_collection(self, collection_name: str) -> None:
        try:
            self.qdrant.get_collection(collection_name)
        except Exception:
            self.qdrant.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=768, distance=Distance.COSINE),
            )

    def index_project_context(self, project_id: str, context_docs: list[dict[str, Any]]) -> None:
        collection = f"project_{project_id}"
        self._ensure_collection(collection)

        points = []
        for i, doc in enumerate(context_docs):
            text = doc.get("text", "")
            if not text:
                continue
            vector = self.embeddings.embed_query(text)
            points.append(PointStruct(
                id=i,
                vector=vector,
                payload={"text": text, "source": doc.get("source", ""), "type": doc.get("type", "")},
            ))

        if points:
            self.qdrant.upsert(collection_name=collection, points=points)
            logger.info("indexed_documents", project=project_id, count=len(points))

    def _retrieve_context(self, project_id: str, query: str, top_k: int = 5) -> list[dict]:
        collection = f"project_{project_id}"
        try:
            self._ensure_collection(collection)
            query_vector = self.embeddings.embed_query(query)
            results = self.qdrant.search(
                collection_name=collection,
                query_vector=query_vector,
                limit=top_k,
                with_payload=True,
            )
            return [{"text": r.payload.get("text", ""), "source": r.payload.get("source", ""), "score": r.score} for r in results]
        except Exception as exc:
            logger.warning("qdrant_retrieval_failed", error=str(exc))
            return []

    def chat(
        self,
        project_id: str,
        user_message: str,
        conversation_history: list[dict],
        pipeline_state: dict | None = None,
    ) -> dict[str, Any]:
        retrieved = self._retrieve_context(project_id, user_message)

        # Also inject live pipeline state as context
        context_parts = []
        if pipeline_state:
            context_parts.append(_format_pipeline_context(pipeline_state))

        for doc in retrieved:
            context_parts.append(f"[{doc['source']}]: {doc['text']}")

        context = "\n\n".join(context_parts) or "No project context available yet."

        messages = [SystemMessage(content=_SYSTEM_PROMPT.format(context=context))]
        for msg in conversation_history[-10:]:  # last 10 turns
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
        messages.append(HumanMessage(content=user_message))

        response = self.llm.invoke(messages)
        return {
            "answer": response.content,
            "sources": [{"source": d["source"], "score": round(d["score"], 3)} for d in retrieved],
        }


def _format_pipeline_context(state: dict) -> str:
    parts = ["=== Pipeline State ==="]
    if state.get("problem_type"):
        parts.append(f"Problem type: {state['problem_type']}")
    if state.get("target_column"):
        parts.append(f"Target column: {state['target_column']}")
    if state.get("best_model_id"):
        parts.append(f"Best model ID: {state['best_model_id']}")
    if state.get("best_model_metrics"):
        parts.append(f"Best model metrics: {json.dumps(state['best_model_metrics'])}")
    if state.get("feature_importance"):
        top_5 = list(state["feature_importance"].items())[:5]
        parts.append(f"Top 5 features by SHAP: {json.dumps(top_5)}")
    if state.get("selected_models"):
        parts.append(f"Candidate models: {', '.join(state['selected_models'])}")
    if state.get("eda_summary", {}).get("insights"):
        parts.append(f"EDA insights: {'; '.join(state['eda_summary']['insights'][:3])}")
    return "\n".join(parts)
