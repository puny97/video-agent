import os

from dotenv import load_dotenv
from langchain_openrouter import ChatOpenRouter
from pydantic import SecretStr

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY") or ""
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL") or "nvidia/nemotron-3.5-super-vl:free"


def get_llm():
    return ChatOpenRouter(
        model=OPENROUTER_MODEL,
        api_key=SecretStr(OPENROUTER_API_KEY),
        temperature=0.2,
    )
