import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

def create_deck():
    prs = Presentation()
    # 16:9 widescreen
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    blank_layout = prs.slide_layouts[6]

    # Color Palette: Modern Dark Mode
    BG_COLOR = RGBColor(11, 15, 25)        # #0B0F19 Dark Navy/Slate
    CARD_BG = RGBColor(20, 27, 45)         # #141B2D Card Container
    CARD_BORDER = RGBColor(38, 51, 84)     # Border
    TEXT_WHITE = RGBColor(241, 245, 249)   # #F1F5F9 Primary
    TEXT_MUTED = RGBColor(148, 163, 184)   # #94A3B8 Secondary
    ACCENT_CYAN = RGBColor(56, 189, 248)   # #38BDF8 Highlight Cyan
    ACCENT_GREEN = RGBColor(52, 211, 153)  # #34D399 Success Green
    ACCENT_PURPLE = RGBColor(168, 85, 247) # #A855F7 Purple

    def set_slide_background(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = BG_COLOR
        bg.line.color.rgb = BG_COLOR

    def add_header(slide, title_text, category_text="FORA AI AGENT • COLLEGE PROJECT"):
        # Category / Tag
        cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.45), Inches(10), Inches(0.4))
        tf_cat = cat_box.text_frame
        tf_cat.word_wrap = True
        tf_cat.margin_left = tf_cat.margin_right = tf_cat.margin_top = tf_cat.margin_bottom = 0
        p_cat = tf_cat.paragraphs[0]
        p_cat.text = category_text.upper()
        p_cat.font.size = Pt(11)
        p_cat.font.bold = True
        p_cat.font.color.rgb = ACCENT_CYAN

        # Title
        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.75), Inches(11.5), Inches(0.8))
        tf_title = title_box.text_frame
        tf_title.word_wrap = True
        tf_title.margin_left = tf_title.margin_right = tf_title.margin_top = tf_title.margin_bottom = 0
        p_title = tf_title.paragraphs[0]
        p_title.text = title_text
        p_title.font.size = Pt(26)
        p_title.font.bold = True
        p_title.font.color.rgb = TEXT_WHITE

    def add_card(slide, left, top, width, height, title, items, badge=""):
        # Card Background Shape
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = CARD_BG
        card.line.color.rgb = CARD_BORDER
        card.line.width = Pt(1.2)

        # Card Text Frame
        tb = slide.shapes.add_textbox(left + Inches(0.25), top + Inches(0.2), width - Inches(0.5), height - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

        # Title paragraph
        p_t = tf.paragraphs[0]
        p_t.text = title
        p_t.font.size = Pt(17)
        p_t.font.bold = True
        p_t.font.color.rgb = ACCENT_CYAN if badge == "highlight" else (ACCENT_GREEN if badge == "green" else TEXT_WHITE)
        p_t.space_after = Pt(12)

        for item in items:
            p = tf.add_paragraph()
            p.text = f"•  {item}"
            p.font.size = Pt(13)
            p.font.color.rgb = TEXT_MUTED
            p.space_after = Pt(7)

    # -------------------------------------------------------------
    # SLIDE 1: Title & Project Identity
    # -------------------------------------------------------------
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_background(s1)

    # Tag Badge
    badge_box = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.2), Inches(3.4), Inches(0.45))
    badge_box.fill.solid()
    badge_box.fill.fore_color.rgb = CARD_BG
    badge_box.line.color.rgb = ACCENT_CYAN
    tf_b = badge_box.text_frame
    p_b = tf_b.paragraphs[0]
    p_b.text = "FINAL YEAR CAPSTONE PROJECT"
    p_b.alignment = PP_ALIGN.CENTER
    p_b.font.size = Pt(11)
    p_b.font.bold = True
    p_b.font.color.rgb = ACCENT_CYAN

    # Main Title
    t_box = s1.shapes.add_textbox(Inches(0.8), Inches(1.9), Inches(11.5), Inches(1.6))
    tf1 = t_box.text_frame
    tf1.word_wrap = True
    p1 = tf1.paragraphs[0]
    p1.text = "FORA: Autonomous Multi-Agent\nBlog & Content Studio"
    p1.font.size = Pt(40)
    p1.font.bold = True
    p1.font.color.rgb = TEXT_WHITE

    # Subtitle
    sub_box = s1.shapes.add_textbox(Inches(0.8), Inches(3.7), Inches(11.5), Inches(0.9))
    tf_sub = sub_box.text_frame
    tf_sub.word_wrap = True
    p_sub = tf_sub.paragraphs[0]
    p_sub.text = "An Agentic AI Publishing Engine with Multimodal RAG, Dual-Tier Memory & Real-Time Streaming"
    p_sub.font.size = Pt(18)
    p_sub.font.color.rgb = ACCENT_CYAN

    # Info Cards Bottom
    add_card(s1, Inches(0.8), Inches(4.8), Inches(5.6), Inches(1.9), "Student Presenter", [
        "Candidate Name: [Your Name]",
        "Degree: B.E. / B.Tech in Computer Science / AI",
        "Roll Number / Registration ID: [Your Roll No]"
    ])

    add_card(s1, Inches(6.8), Inches(4.8), Inches(5.6), Inches(1.9), "Project Supervision & Tech Stack", [
        "Project Guide: [Guide Name / Designation]",
        "Core Stack: LangGraph, FastAPI, Next.js 15, FAISS, SQLite",
        "Domain: Generative AI • Multi-Agent Systems • Information Retrieval"
    ])

    # -------------------------------------------------------------
    # SLIDE 2: Problem Statement & Motivation
    # -------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_background(s2)
    add_header(s2, "The Problem: Why Traditional Single-Prompt LLMs Fail")

    w = Inches(3.65)
    h = Inches(4.8)
    y = Inches(1.8)

    add_card(s2, Inches(0.8), y, w, h, "1. Hallucinations & Stale Data", [
        "Monolithic models rely only on frozen training weights.",
        "Fabricates statistics, dates, citations, and benchmarks.",
        "Cannot verify facts via live search engines or current web sources.",
        "Zero grounding in real-time verified data."
    ])

    add_card(s2, Inches(4.8), y, w, h, "2. Monolithic Cognitive Load", [
        "Single-shot generation attempts to outline, research, write, and format simultaneously.",
        "Results in superficial, repetitive content without depth.",
        "Lacks editorial structuring, hooks, and proper narrative flow.",
        "No iterative self-correction or fact validation."
    ])

    add_card(s2, Inches(8.8), y, w, h, "3. Session Amnesia & Docs Gap", [
        "Standard chatbots forget tone, guidelines, and style rules across sessions.",
        "Cannot digest unstructured slide presentations or charts effectively.",
        "Fails on image-only / scanned PDFs without Vision OCR.",
        "User must re-prompt preferences every single conversation."
    ])

    # -------------------------------------------------------------
    # SLIDE 3: Proposed Solution & Objectives
    # -------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_background(s3)
    add_header(s3, "Proposed Solution: The FORA Agentic Content Studio")

    add_card(s3, Inches(0.8), Inches(1.8), Inches(5.6), Inches(2.3), "Decomposed Cognitive Roles", [
        "Replaces monolithic LLM with 3 specialized agents: Planner, Researcher, Writer.",
        "Planner creates outline & identifies research gaps.",
        "Writer focuses purely on high-engagement, publish-ready Markdown."
    ], badge="highlight")

    add_card(s3, Inches(6.8), Inches(1.8), Inches(5.6), Inches(2.3), "Autonomous Tool Execution", [
        "Researcher dynamically calls live DuckDuckGo web search.",
        "Queries local FAISS vector store for uploaded user files.",
        "Cyclic feedback loop: repeats queries until evidence is complete."
    ], badge="green")

    add_card(s3, Inches(0.8), Inches(4.4), Inches(5.6), Inches(2.3), "Multimodal Document RAG", [
        "Upload PDF and PNG slides, reports, and infographics.",
        "Dual-path parsing: PyPDF text extraction + Vision LLM OCR fallback.",
        "Semantic similarity search over thread-isolated FAISS indexes."
    ])

    add_card(s3, Inches(6.8), Inches(4.4), Inches(5.6), Inches(2.3), "Dual Memory & Zero-Latency UX", [
        "Short-term state checkpointing via LangGraph AsyncSqliteSaver.",
        "Permanent cross-session SQLite preferences drawer.",
        "Granular NDJSON streaming: stage badges, tool cards, token stream."
    ])

    # -------------------------------------------------------------
    # SLIDE 4: System Architecture
    # -------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_background(s4)
    add_header(s4, "System Architecture & High-Level Flow")

    col_w = Inches(2.7)
    col_h = Inches(4.8)
    col_y = Inches(1.8)

    add_card(s4, Inches(0.8), col_y, col_w, col_h, "1. Frontend Layer", [
        "Framework: Next.js 15 (React 19, TypeScript).",
        "Styling: Tailwind CSS Dark Studio UI.",
        "Streaming Client: NDJSON parser for real-time tokens.",
        "Interactive: Stage Tracker (Plan/Research/Write), Tool Execution badges, Thread drawer, Memory modal."
    ])

    add_card(s4, Inches(3.8), col_y, col_w, col_h, "2. Backend Gateway", [
        "Framework: FastAPI (Python 3.11).",
        "Async Streaming: StreamingResponse (x-ndjson).",
        "API Endpoints: /chat, /upload, /history/{id}, /threads, /memories, /resume.",
        "Event Emitter: Intercepts LangGraph events (phase, tool_start, tool_end, token)."
    ])

    add_card(s4, Inches(6.8), col_y, col_w, col_h, "3. Multi-Agent Core", [
        "Orchestrator: LangGraph StateGraph.",
        "State Persistence: AsyncSqliteSaver checkpoints.",
        "Nodes: planner_node, researcher_node, ToolNode, writer_node.",
        "LLMs: OpenRouter gpt-4o-mini & OpenAI embeddings."
    ], badge="highlight")

    add_card(s4, Inches(9.8), col_y, col_w, col_h, "4. Storage & Retrieval", [
        "Vector DB: FAISS In-Memory index per thread.",
        "Disk Storage: document_storage/{thread_id}/.",
        "Relational DB: SQLite (chat_history.db) for checkpoints and long_term_memories.",
        "External Search: DuckDuckGo Search API."
    ])

    # -------------------------------------------------------------
    # SLIDE 5: LangGraph Multi-Agent Orchestration
    # -------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_layout)
    set_slide_background(s5)
    add_header(s5, "Multi-Agent Orchestration: LangGraph Workflow")

    w5 = Inches(3.65)
    h5 = Inches(4.8)

    add_card(s5, Inches(0.8), Inches(1.8), w5, h5, "Stage 1: Planner Agent", [
        "System Role: Lead Editorial Planner.",
        "Inputs: User topic + Injected Long-Term Memories.",
        "Outputs: Structured Editorial Plan containing:",
        "  • Working Title & Compelling Hook",
        "  • Information gaps & search requirements",
        "  • H2/H3 Section Outline with bullet points",
        "Adheres strictly to user's saved brand guidelines."
    ])

    add_card(s5, Inches(4.8), Inches(1.8), w5, h5, "Stage 2: Researcher (Cyclic)", [
        "System Role: Senior Fact-Checking Researcher.",
        "Cyclic Routing: Uses route_researcher conditional edge.",
        "Tool Selection:",
        "  • duckduckgo_search: Live web facts/benchmarks.",
        "  • search_user_file: Vector search on uploaded PDF/PNG.",
        "  • save_user_memory: Auto-records style preferences.",
        "Synthesizes a bulleted Research Briefing with citations."
    ], badge="green")

    add_card(s5, Inches(8.8), Inches(1.8), w5, h5, "Stage 3: Writer Agent", [
        "System Role: Master Content Writer & Editor.",
        "Inputs: Editorial Plan + Verified Research + Citations + Memory.",
        "Outputs: Publish-ready Markdown article:",
        "  • Catchy Header & Engaging Introduction",
        "  • Deep explanatory sections & Markdown tables",
        "  • Strategic formatting & Blockquotes",
        "  • Key Takeaways & Reference Bibliography"
    ])

    # -------------------------------------------------------------
    # SLIDE 6: Multimodal RAG Engine
    # -------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_layout)
    set_slide_background(s6)
    add_header(s6, "Multimodal RAG Engine: PDF & Vision OCR Fallback")

    add_card(s6, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.8), "Dual-Path Document Parser", [
        "Handles User Uploads: PDF documents and PNG presentations.",
        "Path A: Digital Text Extraction",
        "  • Uses pypdf to parse structured digital documents rapidly.",
        "Path B: Vision-Language Model (VLM) Fallback",
        "  • Triggered if extracted text < 50 characters (scanned slides/charts).",
        "  • Converts slide images to base64 encoding.",
        "  • Invokes gpt-4o-mini Vision to extract headers, bullet points, and data tables.",
        "Ensures zero information loss from presentation decks."
    ], badge="highlight")

    add_card(s6, Inches(6.8), Inches(1.8), Inches(5.6), Inches(4.8), "Vector Indexing & Retrieval", [
        "Chunking Strategy:",
        "  • RecursiveCharacterTextSplitter (chunk_size=500, overlap=50).",
        "Embeddings Model:",
        "  • OpenAI text-embedding-3-small via OpenRouter.",
        "Vector Storage:",
        "  • In-memory FAISS vector index cached per thread_id.",
        "  • Persisted extracted text & metadata in document_storage/.",
        "Dynamic Tool Integration:",
        "  • search_user_file performs cosine similarity search (k=4).",
        "  • Supplies exact source passages to the Researcher agent."
    ])

    # -------------------------------------------------------------
    # SLIDE 7: Dual-Tier Memory Architecture
    # -------------------------------------------------------------
    s7 = prs.slides.add_slide(blank_layout)
    set_slide_background(s7)
    add_header(s7, "Dual-Tier Memory Architecture: Session & Cross-Thread")

    add_card(s7, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.8), "Tier 1: Short-Term State Checkpoints", [
        "Implementation: LangGraph AsyncSqliteSaver.",
        "Database: SQLite checkpoints and writes tables in chat_history.db.",
        "Capabilities:",
        "  • Preserves full graph execution state across turns.",
        "  • Enables switching between multiple threads in sidebar.",
        "  • Supports resuming after interrupts or tool calls.",
        "Context Management:",
        "  • LangChain trim_messages keeps history <= 4,000 tokens.",
        "  • Always preserves System Prompt and recent user turns."
    ])

    add_card(s7, Inches(6.8), Inches(1.8), Inches(5.6), Inches(4.8), "Tier 2: Permanent Long-Term Preferences", [
        "Implementation: SQLite long_term_memories table.",
        "Persistent Storage: Remains active across all threads and restarts.",
        "Types of Memories:",
        "  • Style rules (e.g., 'Always use technical tone with data tables').",
        "  • Audience guidelines (e.g., 'Targeting software developers').",
        "Dual-Input Mechanisms:",
        "  • Explicit: User creates/deletes via Long-Term Memory UI modal.",
        "  • Autonomous: Researcher calls save_user_memory upon detecting rules.",
        "Injected into system prompts of Planner, Researcher, and Writer."
    ], badge="green")

    # -------------------------------------------------------------
    # SLIDE 8: Full-Stack Engineering & Streaming UX
    # -------------------------------------------------------------
    s8 = prs.slides.add_slide(blank_layout)
    set_slide_background(s8)
    add_header(s8, "Full-Stack Implementation & Streaming Engine")

    col8_w = Inches(3.65)
    col8_h = Inches(4.8)

    add_card(s8, Inches(0.8), Inches(1.8), col8_w, col8_h, "Real-Time Streaming Engine", [
        "Protocol: Async NDJSON (New-Line Delimited JSON).",
        "Backend Event Mapping:",
        "  • on_chain_start -> type: 'phase' (planner/researcher/writer)",
        "  • on_tool_start -> type: 'tool_start' with query",
        "  • on_tool_end -> type: 'tool_end'",
        "  • on_chat_model_stream -> type: 'token' chunk",
        "Zero-latency token streaming direct to frontend."
    ])

    add_card(s8, Inches(4.8), Inches(1.8), col8_w, col8_h, "Intuitive Studio Interface", [
        "Multi-Stage Stepper:",
        "  • Live visual stages: 1. Plan -> 2. Research -> 3. Write.",
        "Live Tool Activity Cards:",
        "  • Shows real-time badge for DuckDuckGo and Document search.",
        "  • Pulsing query animation and completion checkmarks.",
        "Ergonomic Output:",
        "  • One-click 'Copy Markdown' button with feedback.",
        "  • Responsive dark-mode interface with Tailwind CSS."
    ], badge="highlight")

    add_card(s8, Inches(8.8), Inches(1.8), col8_w, col8_h, "Thread & Memory Management", [
        "Thread Navigation Sidebar:",
        "  • Lists previous chat sessions sorted by updated_at.",
        "  • Instant checkpoint restoration via /history/{thread_id}.",
        "  • One-click thread deletion and + New Chat.",
        "Memory Drawer:",
        "  • Slide-over modal to inspect active long-term preferences.",
        "  • Instant add/delete operations with SQLite sync."
    ])

    # -------------------------------------------------------------
    # SLIDE 9: Live Demonstration & Evaluation
    # -------------------------------------------------------------
    s9 = prs.slides.add_slide(blank_layout)
    set_slide_background(s9)
    add_header(s9, "Live Demonstration & Evaluation")

    add_card(s9, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.8), "5-Step Live Demonstration Script", [
        "Step 1: Launch Topic",
        "  • Enter: 'Write a deep dive on Solid-State Battery Breakthroughs'.",
        "Step 2: Observe Stage 1 (Planning)",
        "  • UI highlights Planner stage; checks persistent preferences.",
        "Step 3: Watch Stage 2 (Autonomous Research)",
        "  • Live DuckDuckGo search badge appears with executed queries.",
        "Step 4: Real-Time Token Generation",
        "  • Writer streams comprehensive Markdown with tables & citations.",
        "Step 5: Inspect Memory Drawer",
        "  • Demonstrate persistent cross-thread style enforcement."
    ], badge="highlight")

    add_card(s9, Inches(6.8), Inches(1.8), Inches(5.6), Inches(4.8), "Key Evaluation Highlights", [
        "Factual Grounding & Citations:",
        "  • High accuracy verified through live DuckDuckGo retrieval.",
        "Multimodal Flexibility:",
        "  • Seamlessly incorporates user-uploaded presentations & PDFs.",
        "Stateful Continuity:",
        "  • Zero loss of context across thread switches via SQLite checkpoints.",
        "Production-Grade Performance:",
        "  • Sub-second response initialization and smooth token streaming.",
        "Modularity:",
        "  • Clean separation of agents, tools, memory, and UI."
    ])

    # -------------------------------------------------------------
    # SLIDE 10: Conclusion, Future Scope & Q&A
    # -------------------------------------------------------------
    s10 = prs.slides.add_slide(blank_layout)
    set_slide_background(s10)
    add_header(s10, "Conclusion, Future Enhancements & Q&A")

    add_card(s10, Inches(0.8), Inches(1.8), Inches(5.6), Inches(4.8), "Project Summary & Achievements", [
        "Decomposed Content Creation:",
        "  • Successfully migrated from brittle single prompts to an autonomous 3-agent pipeline.",
        "Multimodal Ingestion:",
        "  • Built dual-path text and Vision LLM parsing with FAISS vector search.",
        "Dual-Tier Memory:",
        "  • Implemented LangGraph checkpoints and cross-session SQLite preferences.",
        "Full-Stack Experience:",
        "  • Delivered a responsive Next.js 15 studio with real-time NDJSON streaming."
    ])

    add_card(s10, Inches(6.8), Inches(1.8), Inches(5.6), Inches(4.8), "Future Enhancements & Viva Defense", [
        "Future Roadmap:",
        "  1. Human-in-the-Loop Outline Approval (interactive interrupt).",
        "  2. Self-Reflection Critic Node for hallucination grading.",
        "  3. One-click publishing to Medium, Dev.to, and WordPress.",
        "",
        "Ready for Technical Q&A (Viva):",
        "  • Architecture, LangGraph routing, FAISS indexing, VLM OCR,",
        "  • Context window management, and SQLite state persistence.",
        "",
        "Thank you! Questions from the panel are welcome."
    ], badge="green")

    output_path = "FORA_AI_Project_Presentation.pptx"
    prs.save(output_path)
    print(f"[SUCCESS] Presentation generated successfully: {output_path}")

if __name__ == "__main__":
    create_deck()
