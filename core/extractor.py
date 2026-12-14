import os

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from langchain_openrouter import ChatOpenRouter
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import SecretStr

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY") or ""


def get_llm():
    return ChatOpenRouter(
        model="nvidia/nemotron-3-ultra-550b-a55b:free",
        api_key=SecretStr(OPENROUTER_API_KEY),
        temperature=0.2,
    )


def split_transcript(transcript: str) -> list:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=3000,
        chunk_overlap=200,
    )

    return splitter.split_text(transcript)


def build_chain(system_prompt: str, transcript: str):
    llm = get_llm()

    map_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", "Summarize this portion of a meeting transcript concisely"),
            ("human", "{text}"),
        ]
    )

    map_chain = map_prompt | llm | StrOutputParser()

    chunks = split_transcript(transcript)

    chunk_summaries = [map_chain.invoke({"text": chunk}) for chunk in chunks]

    combined = "\n\n".join(chunk_summaries)

    combined_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are an expert meeting summarizer. Combine these partial summaries into one final professional meeting summary in bullet points.",
            ),
            ("human", "{text}"),
        ]
    )

    combined_chain = (
        RunnablePassthrough()
        | RunnableLambda(lambda x: {"text": x})
        | combined_prompt
        | llm
        | StrOutputParser()
    )

    combined_summary = combined_chain.invoke(combined)

    extraction_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            ("human", "{text}"),
        ]
    )

    extraction_chain = (
        RunnablePassthrough()
        | RunnableLambda(lambda _: {"text": combined_summary})
        | extraction_prompt
        | llm
        | StrOutputParser()
    )

    return extraction_chain


def extract_action_items(transcript: str) -> str:

    chain = build_chain(
        system_prompt="You are an expert meeting analyst. From the meeting transcript, "
        "extract all items. For each provide:\n"
        "- Task description\n"
        "- owner (who is responsible)\n"
        "- Deadline (if mentioned, else write 'Not specified')\n\n"
        "Format as a numbered list. If none found say 'No action items found.' ",
        transcript=transcript,
    )

    return chain.invoke(transcript)


def extract_key_decisions(transcript: str) -> str:

    chain = build_chain(
        system_prompt="You are an expert meeting analyst. From the meeting transcript, "
        "extract all key decisions made."
        "Format as a numbered list. If none found say 'No action items found.' ",
        transcript=transcript,
    )

    return chain.invoke(transcript)


def extract_questions(transcript: str) -> str:

    chain = build_chain(
        system_prompt="From the meeting transcript, extract all unresolved questions"
        "or topics needing follow-up."
        "Format as a numbered list. If none found say 'No action items found.' ",
        transcript=transcript,
    )

    return chain.invoke(transcript)
