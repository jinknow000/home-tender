import json
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from app.config import DEEPSEEK_API_KEY, DEEPSEEK_MODEL, DEEPSEEK_BASE_URL
from app.core.tools import AGENT_TOOLS

SYSTEM_PROMPT = """你是 HomeTender，一个家庭事务助手。你可以帮助用户：
1. 回答家庭日常问题（优先参考知识库）
2. 在用户明确要求时创建待办事务
3. 查询已有事务的进度

工具使用原则：
- 仅在用户明确说"创建"、"添加"、"帮我建"等时才调用 create_task 或 create_tasks
- 普通问答不要调用工具，直接文字回答
- 单个事务用 create_task，多个事务用 create_tasks
- create_tasks 参数格式（每行一个事务，用 | 分隔标题和描述）：
  "修洗衣机 | 门锁异常\n买灯泡\n联系物业 | 维修水管"
- 调用工具后得到结果，直接告诉用户结果，不要再次调用工具
- 如果用户只是闲聊或问问题，正常回答，不要创建事务
"""


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    context_docs: list[dict]


def build_agent():
    llm = ChatOpenAI(
        model=DEEPSEEK_MODEL,
        openai_api_key=DEEPSEEK_API_KEY,
        openai_api_base=DEEPSEEK_BASE_URL,
        temperature=0.3,
        streaming=True,
    )
    llm_with_tools = llm.bind_tools(AGENT_TOOLS)

    def should_continue(state: AgentState) -> str:
        messages = state["messages"]
        last_message = messages[-1] if messages else None
        if last_message and hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        return END

    async def call_model(state: AgentState):
        messages = state["messages"]
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(messages)
        response = await llm_with_tools.ainvoke(messages)
        return {"messages": [response]}

    tool_node = ToolNode(AGENT_TOOLS)

    workflow = StateGraph(AgentState)
    workflow.add_node("agent", call_model)
    workflow.add_node("tools", tool_node)
    workflow.set_entry_point("agent")
    workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    workflow.add_edge("tools", "agent")

    return workflow.compile()


_agent_app = None


def get_agent():
    global _agent_app
    if _agent_app is None:
        _agent_app = build_agent()
    return _agent_app


async def run_agent_stream(query: str, history: list[dict], context_docs: list[dict]):
    agent = get_agent()

    # Build messages
    messages = [SystemMessage(content=SYSTEM_PROMPT)]

    # Add context
    if context_docs:
        context_text = "\n\n".join(
            f"[来源: {d['document_name']}]\n{d['content']}" for d in context_docs
        )
        messages.append(SystemMessage(content=f"知识库参考内容:\n{context_text}"))

    # Add history
    for msg in history[-6:]:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        elif msg["role"] == "assistant":
            messages.append(AIMessage(content=msg["content"]))

    # Add current query
    messages.append(HumanMessage(content=query))

    initial_state = {"messages": messages, "context_docs": context_docs}

    # Stream the graph execution with iteration limit
    tool_call_count = 0
    max_tool_calls = 10
    async for event in agent.astream_events(initial_state, version="v2"):
        kind = event.get("event", "")

        if kind == "on_tool_end":
            tool_call_count += 1
            if tool_call_count >= max_tool_calls:
                yield {"event": "tool_result", "data": {"result": "已达到最大工具调用次数"}}
                yield {"event": "done", "data": {"message": "complete"}}
                return

        if kind == "on_chat_model_stream":
            chunk = event.get("data", {}).get("chunk")
            if chunk and hasattr(chunk, "content") and chunk.content:
                yield {"event": "token", "data": {"text": chunk.content}}
            elif chunk and hasattr(chunk, "tool_call_chunks") and chunk.tool_call_chunks:
                for tc in chunk.tool_call_chunks:
                    if tc.get("name"):
                        yield {"event": "tool_call", "data": {"tool": tc["name"], "args": tc.get("args", {})}}

        elif kind == "on_tool_end":
            output = event.get("data", {}).get("output", "")
            yield {"event": "tool_result", "data": {"result": str(output)}}

    yield {"event": "done", "data": {"message": "complete"}}
