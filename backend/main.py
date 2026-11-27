from __future__ import annotations

import asyncio
import io
import json
import os
import re
import zipfile
from datetime import datetime, date
from pathlib import Path
from typing import Optional, Dict, Any, List

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from blog_agent import blog_app, safe_slug

try:
    from graph import app as gemini_blog_graph
except Exception:
    gemini_blog_graph = None

try:
    from sse_starlette.sse import EventSourceResponse
except Exception:
    EventSourceResponse = None

app = FastAPI(
    title="Blog Writing Agent API",
    description="LangGraph Multi-Agent Technical Blog Generator with Research, Planning & Image Synthesis",
    version="1.0.0"
)

# Enable CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure folders exist
IMAGES_DIR = Path("images")
IMAGES_DIR.mkdir(exist_ok=True)
BLOGS_DIR = Path("blogs")
BLOGS_DIR.mkdir(exist_ok=True)

# Mount images directory for static serving
app.mount("/images", StaticFiles(directory=str(IMAGES_DIR)), name="images")


class GenerateRequest(BaseModel):
    topic: str = Field(..., description="Blog topic or research theme")
    as_of: Optional[str] = Field(default_factory=lambda: date.today().isoformat(), description="As-of date ISO YYYY-MM-DD")


def _extract_title_from_md(md: str, fallback: str) -> str:
    for line in md.splitlines():
        if line.startswith("# "):
            t = line[2:].strip()
            if t:
                return t
    return fallback


def _bundle_zip(md_text: str, md_filename: str, images_dir: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr(md_filename, md_text.encode("utf-8"))
        if images_dir.exists() and images_dir.is_dir():
            for p in images_dir.rglob("*"):
                if p.is_file():
                    z.write(p, arcname=f"images/{p.name}")
    return buf.getvalue()


def _images_zip(images_dir: Path) -> Optional[bytes]:
    if not images_dir.exists() or not images_dir.is_dir():
        return None
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in images_dir.rglob("*"):
            if p.is_file():
                z.write(p, arcname=p.name)
    return buf.getvalue()


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "openrouter": bool(os.getenv("OPENROUTER_API_KEY")),
        "openai": bool(os.getenv("OPENAI_API_KEY")),
        "tavily": bool(os.getenv("TAVILY_API_KEY")),
        "google": bool(os.getenv("GOOGLE_API_KEY")),
    }


@app.get("/api/images/{filename}")
def get_image(filename: str):
    image_path = IMAGES_DIR / filename
    if not image_path.exists() or not image_path.is_file():
        raise HTTPException(status_code=404, detail="Image not found")
    media_type = "image/png"
    if filename.lower().endswith(".jpg") or filename.lower().endswith(".jpeg"):
        media_type = "image/jpeg"
    elif filename.lower().endswith(".svg"):
        media_type = "image/svg+xml"
    elif filename.lower().endswith(".webp"):
        media_type = "image/webp"
    return FileResponse(image_path, media_type=media_type)


@app.get("/api/blogs")
def list_blogs():
    blogs = []
    seen = set()

    search_dirs = [BLOGS_DIR, Path(".")]
    for d in search_dirs:
        if not d.exists():
            continue
        for p in sorted(d.glob("*.md"), key=lambda f: f.stat().st_mtime, reverse=True):
            if p.name in seen or p.name in ["README.md", "PRESENTATION_GUIDE.md", "AGENTS.md", "CLAUDE.md"]:
                continue
            seen.add(p.name)
            try:
                content = p.read_text(encoding="utf-8", errors="replace")
                title = _extract_title_from_md(content, p.stem)
                snippet = content[:200].replace("\n", " ").strip()
                blogs.append({
                    "filename": p.name,
                    "title": title,
                    "snippet": snippet,
                    "size_bytes": p.stat().st_size,
                    "modified_at": datetime.fromtimestamp(p.stat().st_mtime).isoformat(),
                })
            except Exception:
                continue

    return {"blogs": blogs}


@app.get("/api/blogs/{filename}")
def get_blog(filename: str):
    path = BLOGS_DIR / filename
    if not path.exists():
        path = Path(filename)
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Blog file not found")

    content = path.read_text(encoding="utf-8", errors="replace")
    title = _extract_title_from_md(content, path.stem)
    return {
        "filename": filename,
        "title": title,
        "content": content,
    }


@app.get("/api/download/md/{filename}")
def download_markdown(filename: str):
    path = BLOGS_DIR / filename
    if not path.exists():
        path = Path(filename)
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Blog file not found")

    content = path.read_text(encoding="utf-8", errors="replace")
    return Response(
        content=content.encode("utf-8"),
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@app.get("/api/download/bundle/{filename}")
def download_bundle(filename: str):
    path = BLOGS_DIR / filename
    if not path.exists():
        path = Path(filename)
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="Blog file not found")

    content = path.read_text(encoding="utf-8", errors="replace")
    zip_bytes = _bundle_zip(content, filename, IMAGES_DIR)
    zip_name = f"{path.stem}_bundle.zip"
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{zip_name}"'}
    )


@app.get("/api/download/images")
def download_all_images():
    zip_bytes = _images_zip(IMAGES_DIR)
    if not zip_bytes:
        raise HTTPException(status_code=404, detail="No images to download")
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="images.zip"'}
    )


@app.post("/api/generate")
async def generate_blog_stream(req: GenerateRequest):
    if not req.topic.strip():
        raise HTTPException(status_code=400, detail="Topic cannot be empty")

    inputs: Dict[str, Any] = {
        "topic": req.topic.strip(),
        "mode": "",
        "needs_research": False,
        "queries": [],
        "evidence": [],
        "plan": None,
        "as_of": req.as_of or date.today().isoformat(),
        "recency_days": 7,
        "sections": [],
        "merged_md": "",
        "md_with_placeholders": "",
        "image_specs": [],
        "final": "",
    }

    async def event_generator():
        queue: asyncio.Queue = asyncio.Queue()
        loop = asyncio.get_running_loop()

        def sync_worker():
            try:
                # Stream updates
                for step in blog_app.stream(inputs, stream_mode="updates"):
                    loop.call_soon_threadsafe(queue.put_nowait, ("update", step))
                
                # Fetch final result
                final_out = blog_app.invoke(inputs)
                loop.call_soon_threadsafe(queue.put_nowait, ("final", final_out))
            except Exception as e:
                loop.call_soon_threadsafe(queue.put_nowait, ("error", str(e)))
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, ("done", None))

        # Run LangGraph pipeline in background thread so it doesn't block async event loop
        loop.run_in_executor(None, sync_worker)

        # Track accumulated state
        accumulated: Dict[str, Any] = dict(inputs)

        while True:
            event_type, payload = await queue.get()

            if event_type == "done":
                break

            elif event_type == "error":
                err_data = json.dumps({"type": "error", "message": payload})
                yield f"event: error\ndata: {err_data}\n\n"
                break

            elif event_type == "update":
                node_name = "unknown"
                node_data = payload
                if isinstance(payload, dict) and len(payload) == 1:
                    node_name = next(iter(payload.keys()))
                    node_data = next(iter(payload.values()))

                # Update accumulated state
                if isinstance(node_data, dict):
                    accumulated.update(node_data)

                # Format clean summary
                plan_data = accumulated.get("plan")
                tasks_count = 0
                if plan_data:
                    if hasattr(plan_data, "tasks"):
                        tasks_count = len(plan_data.tasks)
                    elif isinstance(plan_data, dict):
                        tasks_count = len(plan_data.get("tasks", []))

                summary = {
                    "node": node_name,
                    "mode": accumulated.get("mode"),
                    "needs_research": accumulated.get("needs_research"),
                    "queries": (accumulated.get("queries") or [])[:5],
                    "evidence_count": len(accumulated.get("evidence") or []),
                    "tasks_count": tasks_count,
                    "sections_done": len(accumulated.get("sections") or []),
                    "images_count": len(accumulated.get("image_specs") or []),
                    "timestamp": datetime.now().strftime("%H:%M:%S")
                }

                event_str = json.dumps({"type": "node_update", "summary": summary, "node": node_name})
                yield f"event: update\ndata: {event_str}\n\n"

            elif event_type == "final":
                out = payload
                plan_obj = out.get("plan")
                plan_dict = None
                if plan_obj:
                    if hasattr(plan_obj, "model_dump"):
                        plan_dict = plan_obj.model_dump()
                    elif isinstance(plan_obj, dict):
                        plan_dict = plan_obj
                    else:
                        plan_dict = json.loads(json.dumps(plan_obj, default=str))

                evidence_list = []
                for e in out.get("evidence") or []:
                    if hasattr(e, "model_dump"):
                        evidence_list.append(e.model_dump())
                    elif isinstance(e, dict):
                        evidence_list.append(e)

                final_md = out.get("final") or out.get("merged_md") or ""
                blog_title = "Technical Blog"
                if plan_dict and plan_dict.get("blog_title"):
                    blog_title = plan_dict["blog_title"]
                else:
                    blog_title = _extract_title_from_md(final_md, "blog")

                filename = f"{safe_slug(blog_title)}.md"

                final_payload = {
                    "type": "final",
                    "plan": plan_dict,
                    "evidence": evidence_list,
                    "final": final_md,
                    "image_specs": out.get("image_specs") or [],
                    "filename": filename,
                    "title": blog_title,
                }

                event_str = json.dumps(final_payload, default=str)
                yield f"event: final\ndata: {event_str}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


class BlogRequest(BaseModel):
    topic: str = Field(min_length=3, max_length=500)


@app.post("/api/blog/generate")
async def generate_blog_gemini(request: BlogRequest):
    """Generate technical blog using Google Gemini multi-agent LangGraph workflow."""
    if not gemini_blog_graph:
        raise HTTPException(status_code=500, detail="Gemini graph agent is not configured or failed to load")

    async def event_generator():
        try:
            yield {
                "event": "progress",
                "data": json.dumps({"message": "Starting multi-agent pipeline..."}),
            }

            final_state = {}
            initial_state = {
                "topic": request.topic,
                "as_of": date.today().isoformat(),
                "sections": [],
            }

            async for event in gemini_blog_graph.astream(initial_state, stream_mode="updates"):
                for node_name, node_output in event.items():
                    if isinstance(node_output, dict):
                        final_state.update(node_output)

                    if node_name == "router":
                        mode = node_output.get("mode", "standard")
                        msg = f"Router: Mode '{mode}' selected"
                    elif node_name == "research":
                        evidence_count = len(node_output.get("evidence", []))
                        msg = f"Research complete ({evidence_count} sources found)"
                    elif node_name == "orchestrator":
                        tasks_count = len(node_output.get("plan", {}).tasks if hasattr(node_output.get("plan"), "tasks") else [])
                        msg = f"Plan created: {tasks_count} sections outlined"
                    elif node_name == "worker":
                        msg = "Drafting sections..."
                    elif node_name == "reducer":
                        msg = "Images planned & content merged"
                    else:
                        msg = f"{node_name} completed"

                    yield {
                        "event": "progress",
                        "data": json.dumps({"node": node_name, "message": msg}),
                    }

            final_blog = final_state.get("final") or final_state.get("merged_md") or ""
            plan_obj = final_state.get("plan")
            plan_dump = plan_obj.model_dump() if hasattr(plan_obj, "model_dump") else None

            yield {
                "event": "complete",
                "data": json.dumps({
                    "blog": final_blog,
                    "plan": plan_dump,
                }),
            }
        except Exception as exc:
            yield {
                "event": "error",
                "data": json.dumps({"message": str(exc)}),
            }

    if EventSourceResponse:
        return EventSourceResponse(event_generator())
    else:
        async def raw_stream():
            async for ev in event_generator():
                yield f"event: {ev['event']}\ndata: {ev['data']}\n\n"
        return StreamingResponse(
            raw_stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "Connection": "keep-alive"}
        )

