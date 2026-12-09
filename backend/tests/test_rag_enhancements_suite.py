"""Offline unit tests for CampusPilot AI RAG enhancements and bug fixes."""

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from starlette.requests import Request

from app.api.routes.chat import _resolve_visitor_session_id
from app.schemas.chat import ChatMessage, ChatRequest, Role
from app.schemas.search import SearchResultChunk, SemanticSearchResponse
from app.services.chunking import ChunkingService
from app.services.cleaning import TextCleaner
from app.services.gemini import GeminiService
from app.services.rag import RAGService
from app.services.semantic_search import SemanticSearchService


def _make_chunk(
    chunk_id: str,
    doc_id: str = "doc-1",
    chunk_index: int = 0,
    score: float = 0.75,
    content: str = "Sample academic content.",
) -> SearchResultChunk:
    return SearchResultChunk(
        chunk_id=chunk_id,
        document_id=doc_id,
        filename="notes.pdf",
        chunk_index=chunk_index,
        page_number=1,
        content=content,
        similarity_score=score,
        scope="shared",
        token_count=10,
        character_count=len(content),
    )


class TestRAGEnhancementsSuite(unittest.IsolatedAsyncioTestCase):
    def test_cleaning_ligatures_and_invisible_chars(self):
        cleaner = TextCleaner()
        raw = "ﬁlter ﬂow eﬀect oﬃce baﬄe\u200b\u00ad algo-\nrithm"
        self.assertEqual(cleaner.clean_text(raw), "filter flow effect office baffle algorithm")

    def test_chunking_consistent_atom_joining(self):
        chunker = ChunkingService()
        text = (
            ("Operating systems schedule processes fairly. " * 20)
            + "\n\n"
            + ("Virtual memory maps virtual addresses to physical frames. " * 20)
        )
        chunks = chunker.chunk_page(
            cleaned_page_text=text,
            page_number=4,
            filename="os.pdf",
            start_chunk_index=0,
            target_tokens=100,
            overlap_tokens=15,
        )
        self.assertGreaterEqual(len(chunks), 2)
        self.assertTrue(all(c.page_number == 4 for c in chunks))

    def test_rag_deduplicate_overlapping_chunks(self):
        c1 = _make_chunk("c1", "d1", 0, 0.88, "Dijkstra shortest path algorithm uses a priority queue for greedy relaxation.")
        c2 = _make_chunk("c2", "d1", 1, 0.84, "Dijkstra shortest path algorithm uses a priority queue for greedy relaxation today.")
        c3 = _make_chunk("c3", "d1", 2, 0.80, "Bellman Ford handles negative edge weights via V minus 1 relaxations.")

        deduped = RAGService._deduplicate_chunks([c1, c2, c3])
        self.assertEqual([c.chunk_id for c in deduped], ["c1", "c3"])

    def test_rag_hybrid_rerank_boosts_exact_abbreviation(self):
        c_generic = _make_chunk(
            "c1", "d1", 0, 0.78,
            "IP addressing divides networks into subnets using variable length masks.",
        )
        c_exact = _make_chunk(
            "c2", "d1", 1, 0.76,
            "CIDR (Classless Inter-Domain Routing) aggregates routes with prefix notation.",
        )

        reranked = RAGService._rerank_hybrid("What is CIDR in networking?", [c_generic, c_exact])
        self.assertEqual(reranked[0].chunk_id, "c2")
        self.assertEqual(reranked[0].similarity_score, 0.76)

    def test_contextualize_follow_up_query(self):
        history = [
            ChatMessage(role=Role.USER, content="Explain B+ Tree indexing in DBMS"),
            ChatMessage(role=Role.MODEL, content="B+ Trees store all keys in leaf nodes..."),
        ]
        enriched = RAGService.contextualize_query("Explain its time complexity", history)
        self.assertIn("Explain B+ Tree indexing in DBMS", enriched)

        standalone = RAGService.contextualize_query(
            "What are the four Coffman conditions for deadlock in operating systems?",
            history,
        )
        self.assertEqual(
            standalone,
            "What are the four Coffman conditions for deadlock in operating systems?",
        )

    async def test_retrieve_context_expands_pool_for_academic_filters(self):
        mock_search = MagicMock()
        mock_search.search = AsyncMock(
            return_value=SemanticSearchResponse(
                query="deadlock",
                total_results=1,
                results=[_make_chunk("c1", "d1", 0, 0.85, "Deadlock requires mutual exclusion.")],
                execution_time_ms=5.0,
                status="success",
            )
        )
        mock_supa = MagicMock()
        mock_supa.get_user_document = AsyncMock(return_value={"id": "d1", "subject_id": "subj-os"})

        rag = RAGService(search_service=mock_search, supabase_service=mock_supa, default_top_k=4)
        ctx = await rag.retrieve_context(user_id="u1", query="deadlock", subject_id="subj-os")

        self.assertTrue(ctx.has_relevant_context)
        called_top_k = mock_search.search.call_args.kwargs["top_k"]
        self.assertGreater(called_top_k, 4)

    def test_semantic_search_doc_matches_filters(self):
        doc = {"id": "d1", "subject_id": "s1", "semester_id": "sem5", "unit_id": "u2"}
        self.assertTrue(SemanticSearchService._doc_matches_filters(doc, subject_id="s1", unit_id="u2"))
        self.assertFalse(SemanticSearchService._doc_matches_filters(doc, subject_id="s2"))
        self.assertFalse(SemanticSearchService._doc_matches_filters(doc, unit_id="u9"))

    async def test_gemini_stream_fallback_before_first_chunk(self):
        service = GeminiService()
        service.settings.gemini_api_key = "test-key"

        async def ok_stream():
            yield SimpleNamespace(text="Fallback ")
            yield SimpleNamespace(text="answer")

        async def fake_generate_stream(model, contents, config):
            if model == "gemini-3.5-flash-lite":
                raise RuntimeError("transient overload")
            return ok_stream()

        fake_client = MagicMock()
        fake_client.aio.models.generate_content_stream = AsyncMock(side_effect=fake_generate_stream)
        service._client = fake_client

        req = ChatRequest(message="Explain paging", history=[])
        collected = []
        async for piece in service.stream_response(req):
            collected.append(piece)

        self.assertEqual("".join(collected), "Fallback answer")

    def test_visitor_session_id_normalization(self):
        scope = {
            "type": "http",
            "headers": [(b"x-forwarded-for", b"203.0.113.10, 10.0.0.1")],
            "client": ("127.0.0.1", 12345),
        }
        req = Request(scope)
        self.assertEqual(_resolve_visitor_session_id(req, "   "), "ip_203.0.113.10")
        self.assertEqual(_resolve_visitor_session_id(req, " visitor-abc "), "visitor-abc")


if __name__ == "__main__":
    unittest.main()

