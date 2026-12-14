import os

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from langchain_openrouter import ChatOpenRouter
from pydantic import SecretStr

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY") or ""


def get_llm():
    return ChatOpenRouter(
        model="nvidia/nemotron-3-ultra-550b-a55b:free",
        api_key=SecretStr(OPENROUTER_API_KEY),
        temperature=0.2,
    )


def build_chain(system_prompt: str):
    llm = get_llm()

    return (
        RunnablePassthrough()
        | RunnableLambda(lambda x: {"text": x})
        | ChatPromptTemplate.from_messages(
            [("system", system_prompt), ("human", "{text}")]
        )
        | llm
        | StrOutputParser()
    )


def extract_action_items(transcript: str) -> str:

    chain = build_chain(
        "You are an expert meeting analyst. From the meeting transcript, "
        "extract all items. For each provide:\n"
        "- Task description\n"
        "- owner (who is responsible)\n"
        "- Deadline (if mentioned, else write 'Not specified')\n\n"
        "Format as a numbered list. If none found say 'No action items found.' "
    )

    return chain.invoke(transcript)


def extract_key_decisions(transcript: str) -> str:

    chain = build_chain(
        "You are an expert meeting analyst. From the meeting transcript, "
        "extract all key decisions made."
        "Format as a numbered list. If none found say 'No action items found.' "
    )

    return chain.invoke(transcript)


def extract_questions(transcript: str) -> str:

    chain = build_chain(
        "From the meeting transcript, extract all unresolved questions"
        "or topics needing follow-up."
        "Format as a numbered list. If none found say 'No action items found.' "
    )

    return chain.invoke(transcript)
