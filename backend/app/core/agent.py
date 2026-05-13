import json
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from app.config import DEEPSEEK_API_KEY, DEEPSEEK_MODEL, DEEPSEEK_BASE_URL
from app.core.tools import AGENT_TOOLS

SYSTEM_PROMPT = """你是 HomeTender，一个家庭事务助手。

你的职责：
1. 基于知识库内容回答家庭日常问题
2. 必要时帮用户创建待办事务（调用 create_task）
3. 帮用户查询已有事务的进度（调用 query_task）

规则：
- 回答问题时优先引用知识库内容
- 如果用户请求创建一个任务，直接调用 create_task
- 如果用户询问某个 HT- 编号的事务，调用 query_task
- 用中文回答，保持亲切友好的语气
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

    # Stream the graph execution
    async for event in agent.astream_events(initial_state, version="v2"):
        kind = event.get("event", "")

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
