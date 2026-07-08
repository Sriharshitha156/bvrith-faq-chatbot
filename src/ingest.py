"""
Phase 1 — Ingest and index.

Loads the BVRITH knowledge-base .docx, splits it into heading-aware chunks,
embeds each chunk, and persists the result to a local Chroma vector store.

Run directly to (re)build the index:
    python -m src.ingest
"""
import os
import re
import sys

from langchain_community.document_loaders import Docx2txtLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import config
from src.llm_provider import get_embeddings


def load_and_section_document(path: str) -> list[Document]:
    """
    Load the .docx and split it into one Document per top-level (H1) section,
    tagging each with a `section` metadata field. Docx2txtLoader flattens
    formatting, so we recover section boundaries by matching our known
    section titles (config.SECTIONS) against paragraph-start lines.
    """
    loader = Docx2txtLoader(path)
    raw_docs = loader.load()
    full_text = raw_docs[0].page_content

    # Build a regex that matches "1. About BVRITH", "2. Departments", etc.
    # at the start of a line, tolerant of the leading numeral docx2txt keeps.
    pattern = re.compile(
        r"^\s*\d+\.\s*(" + "|".join(re.escape(s) for s in config.SECTIONS) + r")\s*$",
        re.MULTILINE,
    )
    matches = list(pattern.finditer(full_text))
    if not matches:
        raise RuntimeError(
            "Could not find any of the expected section headings in the document. "
            "Check that data/BVRITH_Knowledge_Base.docx uses the same H1 titles as "
            "config.SECTIONS."
        )

    section_docs = []
    for i, m in enumerate(matches):
        section_name = m.group(1)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(full_text)
        section_text = full_text[start:end].strip()
        section_docs.append(
            Document(
                page_content=f"{section_name}\n\n{section_text}",
                metadata={"source": config.SOURCE_DOC_NAME, "section": section_name},
            )
        )
    return section_docs


def chunk_documents(section_docs: list[Document]) -> list[Document]:
    """
    RecursiveCharacterTextSplitter *within* each section (never across
    section boundaries), so every chunk's `section` metadata is unambiguous
    even for oversized sections. Splitting on paragraph breaks first
    preserves whole bullet points / table rows wherever possible.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks: list[Document] = []
    for doc in section_docs:
        sub_chunks = splitter.split_documents([doc])
        for j, c in enumerate(sub_chunks):
            c.metadata["chunk_id"] = f"{doc.metadata['section'].replace(' ', '_')}_{j}"
        chunks.extend(sub_chunks)
    return chunks


def build_index(force: bool = False) -> Chroma:
    """Build (or load, if already persisted) the Chroma vector store."""
    embeddings = get_embeddings()

    if os.path.isdir(config.CHROMA_DIR) and os.listdir(config.CHROMA_DIR) and not force:
        print(f"Loading existing index from {config.CHROMA_DIR} ...")
        store = Chroma(
            collection_name=config.COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=config.CHROMA_DIR,
        )
        print(f"Loaded index. Chunk count: {store._collection.count()}")
        return store

    print(f"Building new index from {config.SOURCE_DOC_PATH} ...")
    section_docs = load_and_section_document(config.SOURCE_DOC_PATH)
    print(f"Found {len(section_docs)} top-level sections: "
          f"{[d.metadata['section'] for d in section_docs]}")

    chunks = chunk_documents(section_docs)
    print(f"Split into {len(chunks)} chunks "
          f"(chunk_size={config.CHUNK_SIZE}, overlap={config.CHUNK_OVERLAP}).")

    store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=config.COLLECTION_NAME,
        persist_directory=config.CHROMA_DIR,
    )
    store.persist()
    print(f"Index persisted to {config.CHROMA_DIR}. Chunk count: {store._collection.count()}")
    return store


if __name__ == "__main__":
    force_rebuild = "--force" in sys.argv
    vs = build_index(force=force_rebuild)

    # Sanity check: reload from disk and confirm the chunk count matches,
    # per the lab's "verify persistence across restarts" requirement.
    print("\nVerifying persistence by reloading from disk...")
    reloaded = Chroma(
        collection_name=config.COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=config.CHROMA_DIR,
    )
    print(f"Reloaded chunk count: {reloaded._collection.count()}")
