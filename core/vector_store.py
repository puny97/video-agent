import os
from uuid import NAMESPACE_URL, uuid5

from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain_text_splitters import RecursiveCharacterTextSplitter

COLLECTION_NAME = "video_transcripts"


def get_embeddings():
    return OpenAIEmbeddings(model="text-embedding-3-small")


def get_connection_string() -> str:
    connection = os.getenv("DATABASE_URL") or ""

    if connection.startswith("postgresql://"):
        connection = connection.replace("postgresql://", "postgresql+psycopg://", 1)

    if not connection:
        raise ValueError("DATABASE URL is not configured")

    return connection


def generate_chunk_id(video_id: str, chunk_index: int) -> str:
    """
    Generate a deterministic UUID for a transcript chunk.

    The same video_id and chunk_index always produce the same UUID.
    """

    return str(uuid5(NAMESPACE_URL, f"video-agent:{video_id}:{chunk_index}"))


def build_vector_store(transcript: str, video_id: str) -> PGVector:

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)

    chunks = splitter.split_text(transcript)

    docs = [
        Document(page_content=chunk, metadata={"chunk_index": i, "video_id": video_id})
        for i, chunk in enumerate(chunks)
    ]

    ids = [generate_chunk_id(video_id, i) for i in range(len(docs))]

    embeddings = get_embeddings()

    vector_store = PGVector.from_documents(
        documents=docs,
        embedding=embeddings,
        ids=ids,
        collection_name=COLLECTION_NAME,
        connection=get_connection_string(),
        use_jsonb=True,
    )

    return vector_store


def load_vector_store() -> PGVector:
    embeddings = get_embeddings()

    vector_store = PGVector(
        embeddings=embeddings,
        collection_name=COLLECTION_NAME,
        connection=get_connection_string(),
        use_jsonb=True,
    )

    return vector_store


def get_retriever(vector_store: PGVector, video_id: str, k: int = 4):
    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": k, "filter": {"video_id": video_id}},
    )
