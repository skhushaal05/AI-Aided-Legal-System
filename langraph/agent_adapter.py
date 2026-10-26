
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, MessagesState, StateGraph


# Load your existing POSH workflow without modifying its source file.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
POSH_SCRIPT = PROJECT_ROOT / "langraph" / "PoSH Chatbot" / "main.py"

spec = spec_from_file_location("existing_posh_workflow", POSH_SCRIPT)
if spec is None or spec.loader is None:
    raise RuntimeError(f"Cannot load POSH workflow: {POSH_SCRIPT}")

posh_module = module_from_spec(spec)
sys.modules[spec.name] = posh_module
spec.loader.exec_module(posh_module)

posh_graph = posh_module.build_graph()


def answer_question(state: MessagesState):
    messages = state["messages"]

    # Find the latest user question.
    last_user_index = next(
        (
            i for i in range(len(messages) - 1, -1, -1)
            if isinstance(messages[i], HumanMessage)
        ),
        None,
    )

    if last_user_index is None:
        return {"messages": [AIMessage(content="Please enter a question.")]}

    question = messages[last_user_index].content
    if not isinstance(question, str):
        question = str(question)

    # Pass earlier turns to the existing workflow as conversation history.
    history = []
    for message in messages[:last_user_index]:
        if isinstance(message, HumanMessage):
            history.append({"role": "user", "content": str(message.content)})
        elif isinstance(message, AIMessage):
            history.append({"role": "assistant", "content": str(message.content)})

    result = posh_graph.invoke({
        "question": question,
        "is_posh_related": False,
        "context": "",
        "answer": "",
        "chat_history": history,
    })

    return {"messages": [AIMessage(content=result["answer"])]}


builder = StateGraph(MessagesState)
builder.add_node("answer_question", answer_question)
builder.add_edge(START, "answer_question")
builder.add_edge("answer_question", END)

graph = builder.compile()
