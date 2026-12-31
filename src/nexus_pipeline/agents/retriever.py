"""Knowledge base indexing and retrieval, with local fallback search."""

from pathlib import Path

from nexus_pipeline.config import Settings
from nexus_pipeline.models import Evidence


class KnowledgeAgent:
    def __init__(self, settings: Settings):
        self.settings = settings

    def index(self) -> int:
        files = self._documents()
        if not files:
            return 0
        if self.settings.use_llm:
            from langchain_chroma import Chroma
            from langchain_openai import OpenAIEmbeddings
            from langchain_text_splitters import RecursiveCharacterTextSplitter
            from langchain_core.documents import Document

            splitter = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=120)
            docs = []
            for path in files:
                docs.extend(splitter.split_documents([Document(
                    page_content=path.read_text(encoding="utf-8", errors="replace"),
                    metadata={"source": str(path)},
                )]))
            store = Chroma(persist_directory=str(self.settings.nexus_vector_dir),
                           embedding_function=OpenAIEmbeddings(
                               model=self.settings.nexus_embedding_model,
                               api_key=self.settings.openai_api_key,
                           ))
            store.add_documents(docs)
            return len(docs)
        return sum(1 for _ in files)

    def retrieve(self, query: str) -> list[Evidence]:
        if self.settings.use_llm and self.settings.nexus_vector_dir.exists():
            from langchain_chroma import Chroma
            from langchain_openai import OpenAIEmbeddings

            store = Chroma(persist_directory=str(self.settings.nexus_vector_dir),
                           embedding_function=OpenAIEmbeddings(
                               model=self.settings.nexus_embedding_model,
                               api_key=self.settings.openai_api_key,
                           ))
            matches = store.similarity_search_with_relevance_scores(query, k=self.settings.nexus_top_k)
            return [Evidence(source=str(doc.metadata.get("source", "knowledge base")),
                             content=doc.page_content, relevance=round(score, 3))
                    for doc, score in matches]

        terms = {word.lower() for word in query.split() if len(word) > 3}
        scored: list[tuple[int, Path, str]] = []
        for path in self._documents():
            content = path.read_text(encoding="utf-8", errors="replace")
            score = sum(content.lower().count(term) for term in terms)
            if score:
                scored.append((score, path, content))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [Evidence(source=str(path), content=content[:4000], relevance=float(score))
                for score, path, content in scored[:self.settings.nexus_top_k]]

    def _documents(self) -> list[Path]:
        if not self.settings.nexus_kb_dir.exists():
            return []
        return sorted(path for path in self.settings.nexus_kb_dir.rglob("*")
                      if path.is_file() and path.suffix.lower() in {".md", ".txt"})
