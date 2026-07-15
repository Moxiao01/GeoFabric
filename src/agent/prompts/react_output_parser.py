"""自定义 ReAct Output Parser — 正确处理多 Action 输出。

原版 ReActSingleInputOutputParser 的正则在 LLM 一次输出多个 Action 时
会将第二个 Action Input 错误地拼入第一个的 tool_input，导致 Pydantic 验证失败。
"""

from __future__ import annotations

import re
import warnings

warnings.filterwarnings(
    "ignore",
    message="`langchain-community` is being sunset.*",
    category=DeprecationWarning,
)

from langchain_core.agents import AgentAction, AgentFinish
from langchain_core.exceptions import OutputParserException
from langchain_classic.agents.agent import AgentOutputParser

FINAL_ANSWER_ACTION = "Final Answer:"


class ReActMultiActionOutputParser(AgentOutputParser):
    """解析 ReAct 输出，正确处理多 Action 场景。

    核心改进：正则只匹配到下一个 Action: 或文本末尾，
    避免 greedy .* 吞掉后续 Action 块。
    """

    def parse(self, text: str) -> AgentAction | AgentFinish:
        includes_answer = FINAL_ANSWER_ACTION in text

        # 只匹配第一个 Action/Action Input 对
        # Action Input 的内容匹配到下一个 "Action:" 或文本末尾
        regex = (
            r"Action\s*\d*\s*:\s*(.*?)\s*"
            r"Action\s*\d*\s*Input\s*\d*\s*:\s*(.*?)(?=\s*Action\s*\d*\s*:|$)"
        )
        action_match = re.search(regex, text, re.DOTALL)

        if action_match:
            if includes_answer:
                msg = (
                    "Parsing LLM output produced both a final answer "
                    f"and a parse-able action: {text}"
                )
                raise OutputParserException(msg)

            action = action_match.group(1).strip()
            tool_input = action_match.group(2).strip().strip('"')
            return AgentAction(action, tool_input, text)

        if includes_answer:
            return AgentFinish(
                {"output": text.rsplit(FINAL_ANSWER_ACTION, maxsplit=1)[-1].strip()},
                text,
            )

        # 检查是否有 Action 但缺少 Action Input
        if re.search(r"Action\s*\d*\s*:\s*", text):
            if not re.search(r"Action\s*\d*\s*Input\s*\d*\s*:", text):
                raise OutputParserException(
                    f"Could not parse LLM output: `{text}`",
                    observation="Invalid Format: Missing 'Action Input:' after 'Action:'",
                    llm_output=text,
                    send_to_llm=True,
                )

        raise OutputParserException(
            f"Could not parse LLM output: `{text}`",
            observation="Invalid Format: Missing 'Action:' after 'Thought:'",
            llm_output=text,
            send_to_llm=True,
        )

    @property
    def _type(self) -> str:
        return "react-multi-action"
