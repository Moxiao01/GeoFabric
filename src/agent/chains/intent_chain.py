"""意图识别链 — 轻量分类确定 GIS 意图类别。"""

from __future__ import annotations

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableSequence
from src.agent.llm import create_chat_model

from src.agent.prompts.intent_prompt import INTENT_CLASSIFY_PROMPT
from src.core.config import get_config


def create_intent_chain() -> RunnableSequence:
    """创建意图识别链。

    输入: {"user_input": "对道路做500米缓冲区"}
    输出: "vector_buffer"
    """
    config = get_config()

    prompt = PromptTemplate.from_template(INTENT_CLASSIFY_PROMPT)
    llm = create_chat_model(config.llm, model=config.llm.model_mini, streaming=False)

    return prompt | llm | StrOutputParser()
