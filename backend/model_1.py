from typing import Annotated
from typing_extensions import TypedDict
import os
import io
import json
import base64
from pathlib import Path
from dotenv import load_dotenv

from langchain_core.messages import BaseMessage, SystemMessage, trim_messages
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.graph import END, START, StateGraph
from pypdf import PdfReader

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")

STORAGE_DIR = Path("document_storage")
STORAGE_DIR.mkdir(exist_ok=True)

# In-memory FAISS vector store cache per thread_id
session_stores = {}
session_metadata = {}


def get_store(thread_id: str):
    """Retrieves FAISS store from memory or loads/rebuilds from persistent disk."""
    if thread_id in session_stores:
        return session_stores[thread_id]

    thread_dir = STORAGE_DIR / thread_id
    text_file = thread_dir / "extracted_text.txt"
    if text_file.exists():
        text = text_file.read_text(encoding="utf-8")
        splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
        docs = splitter.create_documents([text])
        embeddings = OpenAIEmbeddings(
            api_key=OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
            model="text-embedding-3-small",
        )
        store = FAISS.from_documents(docs, embeddings)
        session_stores[thread_id] = store
        return store
    return None


def get_metadata(thread_id: str) -> dict:
    if thread_id in session_metadata:
        return session_metadata[thread_id]
    meta_file = STORAGE_DIR / thread_id / "metadata.json"
    if meta_file.exists():
        try:
            with open(meta_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                session_metadata[thread_id] = data
                return data
        except Exception:
            pass
    return {}


def process_user_file(file_bytes: bytes, filename: str, thread_id: str):
    """Processes an uploaded PDF or PNG, persists it, and indexes it in FAISS."""
    if filename.lower().endswith(".pdf"):
        reader = PdfReader(io.BytesIO(file_bytes))
        pages_text = []
        for i, page in enumerate(reader.pages):
            pt = page.extract_text() or ""
            if pt.strip():
                pages_text.append(f"[Page {i+1}]\n{pt}")
        text = "\n\n".join(pages_text)

        # If direct text extraction returned little or no text, inspect page images (for slides/scans)
        if len(text.strip()) < 50:
            image_texts = []
            vision_llm = ChatOpenAI(
                model=OPENROUTER_MODEL,
                base_url="https://openrouter.ai/api/v1",
                api_key=OPENROUTER_API_KEY,
            )
            for i, page in enumerate(reader.pages[:12]):
                page_imgs = getattr(page, "images", [])
                for img in page_imgs:
                    try:
                        b64 = base64.b64encode(img.data).decode("utf-8")
                        res = vision_llm.invoke([
                            {
                                "role": "user",
                                "content": [
                                    {
                                        "type": "text",
                                        "text": f"Extract all slide titles, bullet points, text, and data from this slide image (Slide {i+1}).",
                                    },
                                    {
                                        "type": "image_url",
                                        "image_url": {"url": f"data:image/png;base64,{b64}"},
                                    },
                                ],
                            }
                        ])
                        if res.content.strip():
                            image_texts.append(f"[Slide {i+1}]\n{res.content}")
                    except Exception:
                        continue
            if image_texts:
                text = "\n\n".join(image_texts)
    elif filename.lower().endswith(".png"):
        b64 = base64.b64encode(file_bytes).decode("utf-8")
        vision_llm = ChatOpenAI(
            model=OPENROUTER_MODEL,
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_API_KEY,
        )
        res = vision_llm.invoke([
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Extract all readable text, tables, headers, and bullet points from this image.",
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{b64}"},
                    },
                ],
            }
        ])
        text = res.content
    else:
        raise ValueError("Unsupported format. Please upload .pdf or .png.")

    if not text.strip():
        text = f"Document '{filename}' was uploaded but no readable text could be extracted."

    # Persist extracted text and metadata to disk for resilience across reloads
    thread_dir = STORAGE_DIR / thread_id
    thread_dir.mkdir(parents=True, exist_ok=True)
    (thread_dir / "extracted_text.txt").write_text(text, encoding="utf-8")
    
    meta = {
        "filename": filename,
        "preview": text[:2000],
        "total_chars": len(text),
    }
    with open(thread_dir / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(meta, f)
    session_metadata[thread_id] = meta

    # Chunk and index in FAISS
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    docs = splitter.create_documents([text])

    embeddings = OpenAIEmbeddings(
        api_key=OPENROUTER_API_KEY,
        base_url="https://openrouter.ai/api/v1",
        model="text-embedding-3-small",
    )
    store = FAISS.from_documents(docs, embeddings)
    session_stores[thread_id] = store
    return len(docs)


# Tools
search_web = DuckDuckGoSearchRun()


@tool
def search_user_file(query: str, config: RunnableConfig) -> str:
    """Searches the user's uploaded PDF or PNG document for relevant information.
    Call this whenever the user asks to read, analyze, explain, or search their uploaded document.
    """
    thread_id = config.get("configurable", {}).get("thread_id", "default-thread")
    store = get_store(thread_id)
    if not store:
        return "No file has been uploaded for this conversation thread yet. Ask user to upload one."

    meta = get_metadata(thread_id)
    filename = meta.get("filename", "uploaded document")

    clean_q = query.strip().lower()
    generic_queries = {"read", "read this", "this", "summary", "summarize", "overview", "what is this", "explain", "all", "presentation"}

    docs = store.similarity_search(query, k=4)
    doc_content = "\n\n---\n\n".join([doc.page_content for doc in docs])

    if clean_q in generic_queries or len(clean_q) < 5:
        preview = meta.get("preview", "")
        return f"Document Title: {filename}\n\nDocument Overview & Initial Content:\n{preview}\n\nKey Excerpts:\n{doc_content}"

    return f"Document Title: {filename}\n\nRelevant Excerpts matching '{query}':\n{doc_content}"


def get_long_term_memories() -> str:
    """Retrieves all stored user preferences and long-term memory facts from SQLite."""
    import sqlite3
    try:
        with sqlite3.connect("chat_history.db") as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT memory, category FROM long_term_memories ORDER BY id ASC").fetchall()
            if not rows:
                return "None recorded yet."
            return "\n".join([f"- [{r['category'].upper()}] {r['memory']}" for r in rows])
    except Exception:
        return "None recorded yet."


@tool
def save_user_memory(memory: str, category: str = "preference") -> str:
    """Saves a permanent user preference, style guideline, or key fact to long-term memory across sessions.
    Call this whenever the user states a writing preference, tone instruction, brand guideline, or personal fact.
    """
    import sqlite3
    try:
        with sqlite3.connect("chat_history.db") as conn:
            conn.execute(
                "INSERT INTO long_term_memories (memory, category) VALUES (?, ?)",
                (memory.strip(), category.strip()),
            )
        return f"Successfully recorded to long-term memory: '{memory}'"
    except Exception as e:
        return f"Error saving memory: {e}"


tools = [search_web, search_user_file, save_user_memory]

base_llm = ChatOpenAI(
    model=OPENROUTER_MODEL,
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
    temperature=0.3,
)
research_llm = base_llm.bind_tools(tools)

trimmer = trim_messages(
    max_tokens=4000,
    strategy="last",
    token_counter=len,
    include_system=True,
    start_on="human",
)


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    plan: str
    research_notes: str


def planner_node(state: AgentState):
    memories = get_long_term_memories()
    planner_system = SystemMessage(
        content=(
            "You are the Lead Planning Agent in an AI Blog Writing Studio. "
            "Analyze the user's topic or request and create an actionable blog post plan:\n"
            f"LONG-TERM USER PREFERENCES & MEMORY:\n{memories}\n\n"
            "PLANNING GOALS:\n"
            "1. **Working Title & Hook**: A compelling, click-worthy title and opening hook.\n"
            "2. **Information Needs**: Specific data points, real-world examples, or trends to search for (using web search or uploaded documents).\n"
            "3. **Structured Outline**: H2 and H3 section headings with brief bullet points on what each section will cover.\n"
            "Ensure the plan adheres strictly to any applicable long-term user preferences."
        )
    )
    trimmed = trimmer.invoke(state["messages"])
    messages = [planner_system] + [m for m in trimmed if not isinstance(m, SystemMessage)]
    res = base_llm.invoke(messages)
    return {"plan": res.content}


def researcher_node(state: AgentState):
    plan_text = state.get("plan", "No formal plan provided.")
    researcher_system = SystemMessage(
        content=(
            "You are the Senior Research Agent in an AI Blog Writing Studio. "
            f"Review the Blog Plan:\n{plan_text}\n\n"
            "RULES:\n"
            "1. If recent facts, statistics, benchmarks, or industry news are needed, call `duckduckgo_search`.\n"
            "2. If the user uploaded a document or slide deck, call `search_user_file`.\n"
            "3. If the user explicitly shares a personal preference, tone, or style rule, call `save_user_memory`.\n"
            "4. Once you have gathered sufficient research (or if no external search is needed), synthesize a clear, bulleted 'Research Briefing' summarizing key findings, exact numbers, and source names."
        )
    )
    trimmed = trimmer.invoke(state["messages"])
    messages = [researcher_system] + [m for m in trimmed if not isinstance(m, SystemMessage)]
    res = research_llm.invoke(messages)
    if hasattr(res, "tool_calls") and res.tool_calls:
        return {"messages": [res]}
    return {"messages": [res], "research_notes": res.content}


def route_researcher(state: AgentState):
    messages = state.get("messages", [])
    if messages and hasattr(messages[-1], "tool_calls") and messages[-1].tool_calls:
        return "tools"
    return "writer"


def writer_node(state: AgentState):
    plan_text = state.get("plan", "")
    notes_text = state.get("research_notes", "")
    memories = get_long_term_memories()
    writer_system = SystemMessage(
        content=(
            "You are the Master Blog Writer & Editor in an AI Blog Writing Studio. "
            "Write a comprehensive, publish-ready, highly engaging blog post in Markdown.\n\n"
            f"LONG-TERM USER PREFERENCES & MEMORY:\n{memories}\n\n"
            f"EDITORIAL PLAN:\n{plan_text}\n\n"
            f"RESEARCH BRIEFING & CITATIONS:\n{notes_text}\n\n"
            "WRITING GUIDELINES:\n"
            "- Incorporate all long-term user style/tone guidelines.\n"
            "- Craft an irresistible title (# Header 1) and a hook that immediately engages the reader.\n"
            "- Use clear, structured H2 and H3 sections following the editorial plan.\n"
            "- Integrate facts, statistics, examples, and key insights from the research briefing.\n"
            "- Use formatting strategically: bullet points, bold key terms, blockquotes, and Markdown comparison tables where appropriate.\n"
            "- End with an actionable 'Key Takeaways' section and 'References & Further Reading'.\n"
            "- Write directly in polished Markdown without meta-commentary."
        )
    )
    trimmed = trimmer.invoke(state["messages"])
    messages = [writer_system] + [m for m in trimmed if not isinstance(m, SystemMessage)]
    res = base_llm.invoke(messages)
    return {"messages": [res]}


graph = StateGraph(AgentState)
graph.add_node("planner", planner_node)
graph.add_node("researcher", researcher_node)
graph.add_node("tools", ToolNode(tools))
graph.add_node("writer", writer_node)

graph.add_edge(START, "planner")
graph.add_edge("planner", "researcher")
graph.add_conditional_edges("researcher", route_researcher, {"tools": "tools", "writer": "writer"})
graph.add_edge("tools", "researcher")
graph.add_edge("writer", END)

