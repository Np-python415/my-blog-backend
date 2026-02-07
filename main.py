"""
FastAPI 博客 API：使用 SQLite 存储文章。
数据库与 CORS 由 config 根据 ENV 提供（开发/生产）。
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List

import aiosqlite
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import ALLOWED_ORIGINS, DATABASE_URL

logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s")

app = FastAPI(title="Blog Posts API", version="1.0.0")


class Post(BaseModel):
    id: int
    title: str
    content: str
    createdAt: str  # 与前端约定，JSON 里用 camelCase


class SummaryRequest(BaseModel):
    """POST /ai/blog/summary 的请求体。"""
    post_id: int


@app.get("/")
async def root() -> Dict[str, Any]:
    """根路径：浏览器打开 8000 端口时显示 API 说明，避免 404。"""
    return {
        "message": "Blog Posts API",
        "docs": "http://127.0.0.1:8000/docs",
        "posts": "http://127.0.0.1:8000/posts",
        "frontend": "前端页面请访问 http://localhost:3000",
    }


# CORS：开发默认 localhost:3000，生产从 ALLOWED_ORIGINS 读取
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup() -> None:
    """启动时连接数据库（开发为 SQLite）、建表、若无数据则插入示例文章。"""
    conn = await aiosqlite.connect(DATABASE_URL)
    conn.row_factory = aiosqlite.Row  # 用 row["列名"] 取值
    app.state.db = conn

    await conn.execute(
        """
        CREATE TABLE IF NOT EXISTS posts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT    NOT NULL,
            content     TEXT    NOT NULL,
            created_at  TEXT    NOT NULL
        )
        """
    )
    await conn.commit()

    # 若表为空，插入示例数据
    cursor = await conn.execute("SELECT COUNT(*) FROM posts")
    row = await cursor.fetchone()
    if row[0] == 0:
        await conn.executemany(
            """
            INSERT INTO posts (title, content, created_at)
            VALUES (?, ?, ?)
            """,
            [
                (
                    "Next.js App Router：为什么服务端组件更适合博客",
                    "使用 Next.js 14 的 App Router，页面默认是服务端组件（RSC）。"
                    "这让我们可以在服务端直接 fetch 数据，减少客户端 bundle，提升首屏性能。"
                    "同时配合路由段的 loading/error，可以更优雅地处理加载与错误状态。",
                    "2025-02-01T10:00:00Z",
                ),
                (
                    "Tailwind CSS：用卡片风格快速搭建一致的 UI",
                    "Tailwind CSS 通过工具类让你用最少的上下文完成布局、排版和交互。"
                    "对于博客列表，圆角、边框、阴影和 hover 过渡能快速获得现代卡片风格。"
                    "再加上 dark: 变体，就能轻松适配深色模式。",
                    "2025-02-03T14:30:00Z",
                ),
                (
                    "Next.js + API：开发期如何避免缓存导致“数据没更新”",
                    "在开发期你可能会遇到：修改后端示例数据后，前端页面还是显示旧内容。"
                    "这是因为 Next.js 对 fetch 有缓存策略。"
                    "如果你希望每次刷新都拿到最新数据，可以使用 cache: 'no-store'。"
                    "生产环境再根据需求选择 revalidate 来平衡性能与实时性。",
                    "2025-02-05T09:15:00Z",
                ),
            ],
        )
        await conn.commit()


@app.on_event("shutdown")
async def on_shutdown() -> None:
    """关闭时断开 SQLite 连接。"""
    conn: aiosqlite.Connection = app.state.db
    await conn.close()


def row_to_post(row: aiosqlite.Row) -> Post:
    return Post(
        id=row["id"],
        title=row["title"],
        content=row["content"],
        createdAt=row["created_at"],
    )


@app.get("/posts", response_model=List[Post])
async def list_posts(request: Request) -> List[Post]:
    """从 SQLite 查询所有文章，按创建时间倒序。"""
    conn: aiosqlite.Connection = request.app.state.db
    cursor = await conn.execute(
        """
        SELECT id, title, content, created_at
        FROM posts
        ORDER BY created_at DESC
        """
    )
    rows = await cursor.fetchall()
    return [row_to_post(r) for r in rows]


@app.get("/posts/{post_id}", response_model=Post)
async def get_post(post_id: int, request: Request) -> Post:
    """根据 ID 查询单篇文章，找不到返回 404。"""
    conn: aiosqlite.Connection = request.app.state.db
    cursor = await conn.execute(
        """
        SELECT id, title, content, created_at
        FROM posts
        WHERE id = ?
        """,
        (post_id,),
    )
    row = await cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"未找到 id={post_id} 的文章")
    return row_to_post(row)


# ---------------------------------------------------------------------------
# AI 集成演示端点：展示「知识检索 → 提示词工程 → AI 调用」完整工作流
# ---------------------------------------------------------------------------

@app.get("/ai/blog/summary")
async def ai_blog_summary_get() -> Dict[str, Any]:
    """
    浏览器直接打开此 URL 时显示说明：本接口需用 POST 请求。
    """
    return {
        "message": "此接口仅支持 POST 请求，请勿在地址栏直接打开。",
        "method": "POST",
        "url": "http://127.0.0.1:8000/ai/blog/summary",
        "body_example": {"post_id": 1},
        "how_to_test": "PowerShell: Invoke-RestMethod -Uri \"http://127.0.0.1:8000/ai/blog/summary\" -Method POST -Headers @{\"Content-Type\"=\"application/json\"} -Body '{\"post_id\": 1}'",
    }


@app.post("/ai/blog/summary")
async def ai_blog_summary(body: SummaryRequest, request: Request) -> Dict[str, Any]:
    """
    演示将 AI 能力集成到博客系统的完整工作流（三步：知识检索、提示词工程、模拟 AI 调用）。
    面试时可据此逐步讲解；生产环境中第三步可替换为真实大模型 API 调用。
    """
    post_id = body.post_id
    logger = logging.getLogger("ai_blog_summary")

    # -----------------------------------------------------------------------
    # 第一步：【知识检索】根据 post_id 从 SQLite 查询文章完整内容
    # -----------------------------------------------------------------------
    logger.info("[知识检索] 根据 post_id=%s 从数据库查询文章", post_id)
    conn: aiosqlite.Connection = request.app.state.db
    cursor = await conn.execute(
        """
        SELECT id, title, content, created_at
        FROM posts
        WHERE id = ?
        """,
        (post_id,),
    )
    row = await cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"未找到 id={post_id} 的文章")
    retrieved_post = {
        "id": row["id"],
        "title": row["title"],
        "content_preview": (row["content"] or "")[:150] + ("..." if len(row["content"] or "") > 150 else ""),
    }
    full_content = row["content"] or ""
    logger.info("[知识检索] 已获取文章: id=%s, title=%s", row["id"], row["title"])

    # -----------------------------------------------------------------------
    # 第二步：【提示词工程】构建用于生成摘要的详细提示词模板，将文章内容插入
    # -----------------------------------------------------------------------
    logger.info("[提示词工程] 构建摘要生成提示词模板")
    prompt_example = (
        "请为以下技术博客生成一段简洁的中文摘要（2-4 句话），突出核心观点和适用场景。\n\n"
        "---\n"
        f"标题：{row['title']}\n\n"
        "正文：\n"
        f"{full_content}\n"
        "---\n\n"
        "请直接输出摘要，不要重复标题。"
    )
    logger.info("[提示词工程] 提示词长度: %s 字符", len(prompt_example))

    # -----------------------------------------------------------------------
    # 第三步：【模拟 AI 调用】暂不真实调用 API，返回结构化结果与模拟摘要
    # -----------------------------------------------------------------------
    logger.info("[模拟AI调用] 未真实请求大模型，返回模拟摘要")
    simulated_ai_summary = (
        f"本文介绍「{row['title']}」相关要点。"
        "内容涉及技术实践与最佳实践，适合在项目中直接应用。"
        "（此为模拟摘要；生产环境可替换为 OpenAI/DeepSeek 等 API 调用。）"
    )

    return {
        "workflow": ["知识检索", "提示词工程", "AI调用"],
        "retrieved_post": retrieved_post,
        "prompt_example": prompt_example,
        "simulated_ai_summary": simulated_ai_summary,
        "explanation": "此端点完整演示了AI集成工作流。在生产环境中，第三步将替换为调用OpenAI/DeepSeek等大模型API。",
    }


if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
