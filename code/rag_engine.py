"""Adapter mỏng giữa LightRAG và phần đánh giá E4.

Import LightRAG diễn ra bên trong `_make_backend`, nhờ vậy test và chế độ
`--dry-run` chạy được trước khi cài LightRAG.
"""
import asyncio
import threading
from functools import partial

DEFAULT_MODEL = "llama3.1:8b-instruct-q4_K_M"
DEFAULT_EMBED = "bge-m3"
DEFAULT_HOST = "http://localhost:11434"


def _query_param(**kwargs):
    from lightrag import QueryParam
    return QueryParam(**kwargs)


class RagEngine:
    def __init__(self, working_dir, model=DEFAULT_MODEL, embed_model=DEFAULT_EMBED,
                 host=DEFAULT_HOST, backend=None, chunk_token_size=256,
                 chunk_overlap_token_size=32, chunk_top_k=2,
                 max_total_tokens=2500, embedding_dim=1024, num_ctx=8192):
        self.working_dir = working_dir
        self.model = model
        self.embed_model = embed_model
        self.host = host
        self.chunk_token_size = chunk_token_size
        self.chunk_overlap_token_size = chunk_overlap_token_size
        self.chunk_top_k = chunk_top_k
        self.max_total_tokens = max_total_tokens
        self.embedding_dim = embedding_dim
        self.num_ctx = num_ctx
        self.backend = backend if backend is not None else self._make_backend()

    def _make_backend(self):
        from lightrag import LightRAG
        from lightrag.llm.ollama import ollama_embed, ollama_model_complete
        from lightrag.utils import EmbeddingFunc

        if self.embed_model in ("bge-m3", "bge-m3:latest"):
            embedding_func = ollama_embed  # đã là EmbeddingFunc 1024 chiều
        else:
            embedding_func = EmbeddingFunc(
                embedding_dim=self.embedding_dim,
                max_token_size=8192,
                func=partial(ollama_embed.func, embed_model=self.embed_model,
                             host=self.host),
            )
        return LightRAG(
            working_dir=self.working_dir,
            llm_model_func=ollama_model_complete,
            llm_model_name=self.model,
            llm_model_kwargs={
                "host": self.host,
                "timeout": 1800,
                "options": {
                    "temperature": 0,
                    "seed": 42,
                    "num_predict": 256,
                    "num_ctx": self.num_ctx,
                },
            },
            embedding_func=embedding_func,
            chunk_token_size=self.chunk_token_size,
            chunk_overlap_token_size=self.chunk_overlap_token_size,
            llm_model_max_async=1,
            embedding_func_max_async=1,
            max_parallel_insert=1,
            enable_llm_cache=False,
        )

    async def initialize(self):
        from lightrag.kg.shared_storage import initialize_pipeline_status
        await self.backend.initialize_storages()
        await initialize_pipeline_status()

    async def ingest(self, docs):
        """docs: list[{"text": str, "path": str}]."""
        if not docs:
            raise ValueError("không có tài liệu để nạp")
        await self.backend.apipeline_enqueue_documents(
            input=[d["text"] for d in docs],
            file_paths=[d["path"] for d in docs],
            process_options=["!"] * len(docs),  # vector-only, không xây KG
        )
        await self.backend.apipeline_process_enqueue_documents()

    async def retrieve(self, query, chunk_top_k=None):
        param = _query_param(
            mode="naive",
            only_need_context=True,
            top_k=10,
            chunk_top_k=chunk_top_k or self.chunk_top_k,
            max_total_tokens=self.max_total_tokens,
            enable_rerank=False,
        )
        return await self.backend.aquery(query, param=param)

    async def answer(self, query):
        param = _query_param(
            mode="naive",
            only_need_context=False,
            top_k=10,
            chunk_top_k=self.chunk_top_k,
            max_total_tokens=self.max_total_tokens,
            enable_rerank=False,
        )
        return await self.backend.aquery(query, param=param)

    async def finalize(self):
        await self.backend.finalize_storages()


class LoopRunner:
    """Chạy coroutine trên một event loop riêng, để Gradio và LightRAG không giẫm chân."""

    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self._closed = False
        self._thread = threading.Thread(target=self.loop.run_forever, daemon=True)
        self._thread.start()

    def run(self, coro):
        if self._closed:
            raise RuntimeError("LoopRunner đã đóng")
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result()

    def close(self):
        if self._closed:
            return
        self._closed = True
        self.loop.call_soon_threadsafe(self.loop.stop)
        self._thread.join(timeout=5)
        if not self.loop.is_closed():
            self.loop.close()
