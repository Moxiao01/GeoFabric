"""函数映射链 — 意图类别 → 算法匹配 → 参数提取。"""

from __future__ import annotations

from operator import itemgetter

from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableSequence
from src.agent.llm import create_chat_model

from src.agent.chains.parsers import OperationOutput
from src.core.config import get_config
from src.qgis.algorithms import get_algorithms_by_category

MAPPING_PROMPT = """You are a QGIS algorithm expert.

Based on the user's intent category and original request, select the best matching
algorithm and extract the parameters.

Intent category: {intent}
User request: {user_input}

Available algorithms for this category:
{algorithms}

Return a JSON object with:
- algorithm: the QGIS algorithm ID (e.g. "native:buffer")
- parameters: a dict of algorithm parameters with values extracted from the user request
- output_format: preferred output format (GPKG, GeoTIFF, SHP, GeoJSON, CSV)
- confidence: your confidence in this mapping (0.0 to 1.0)

Return ONLY the JSON object, no other text."""


def _format_algorithms(intent: str) -> str:
    """将意图类别对应的算法列表格式化为文本。"""
    algos = get_algorithms_by_category(intent.split("_")[0])
    lines: list[str] = []
    for algo_id, info in algos.items():
        params = ", ".join(
            f"{p['name']}({p['type']})"
            + (" [required]" if p.get("required") else "")
            for p in info["params"]
        )
        lines.append(f"- {algo_id}: {info['display_name']} — {info.get('description', '')}")
        lines.append(f"  Parameters: {params}")
    return "\n".join(lines) if lines else "No algorithms found for this category."


def create_mapping_chain() -> RunnableSequence:
    """创建函数映射链。

    输入: {"intent": "vector_buffer", "user_input": "对道路做500米缓冲区"}
    输出: OperationOutput 实例
    """
    config = get_config()

    prompt = PromptTemplate.from_template(MAPPING_PROMPT)
    llm = create_chat_model(config.llm, streaming=False)

    chain = (
        {
            "intent": itemgetter("intent"),
            "user_input": itemgetter("user_input"),
            "algorithms": lambda x: _format_algorithms(x["intent"]),
        }
        | prompt
        | llm
        | (lambda msg: OperationOutput.model_validate_json(msg.content))
    )

    return chain
