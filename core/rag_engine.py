import os

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from langchain_openrouter import ChatOpenRouter
from pydantic import SecretStr

from core.vector_store import build_vector_store, get_retriever, load_vector_store

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY") or ""


def get_llm():
    return ChatOpenRouter(
        model="nvidia/nemotron-3-ultra-550b-a55b:free",
        api_key=SecretStr(OPENROUTER_API_KEY),
        temperature=0.3,
    )


def format_docs(docs):
    return "\n\n".join([doc.page_content for doc in docs])


def create_rag_chain(retriever):
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                """You are an expert meeting assistant. Answer the user's question based ONLY on the meeting transcript context provided below.
    
                If the answer is not found in the context, say:
                "I could not find this information in the meeting transcript."
    
                Always be concise and precise. If quoting someone, mention it clearly.
    
                context from meeting transcript:
                {context} """,
            ),
            ("human", "{question}"),
        ]
    )

    return (
        {
            "context": retriever | RunnableLambda(format_docs),
            "question": RunnablePassthrough(),
        }
        | prompt
        | get_llm()
        | StrOutputParser()
    )


def build_rag_chain(transcript: str, video_id: str):
    vector_store = build_vector_store(transcript, video_id)

    retriever = get_retriever(vector_store, video_id, k=4)

    return create_rag_chain(retriever)


def load_rag_chain(video_id: str):
    vector_store = load_vector_store()

    retriever = get_retriever(vector_store, video_id, k=4)

    return create_rag_chain(retriever)


def ask_question(rag_chain, question: str) -> str:
    print(f"Question: {question}")
    answer = rag_chain.invoke(question)

    print(f"Answer: {answer}")
    return answer
