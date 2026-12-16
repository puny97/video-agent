import os

from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain_text_splitters import RecursiveCharacterTextSplitter

COLLECTION_NAME = "video_transcripts"


def get_embeddings():
    return OpenAIEmbeddings(model="text-embedding-3-small")


def build_vector_store(transcript: str) -> PGVector:

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)

    chunks = splitter.split_text(transcript)

    docs = [
        Document(page_content=chunk, metadata={"chunk_index": i})
        for i, chunk in enumerate(chunks)
    ]

    embeddings = get_embeddings()

    connection = os.getenv("DATABASE_URL") or ""

    connection = connection.replace("postgresql://", "postgresql+psycopg://", 1)

    vector_store = PGVector.from_documents(
        documents=docs,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        connection=connection,
        use_jsonb=True,
    )

    return vector_store


def load_vector_store() -> PGVector:
    embeddings = get_embeddings()

    connection = os.getenv("DATABASE_URL") or ""

    connection = connection.replace("postgresql://", "postgresql+psycopg://", 1)

    vector_store = PGVector(
        embeddings=embeddings,
        collection_name=COLLECTION_NAME,
        connection=connection,
        use_jsonb=True,
    )

    return vector_store


def get_retriever(vector_store: PGVector, k: int = 4):
    return vector_store.as_retriever(search_type="similarity", search_kwargs={"k": k})
