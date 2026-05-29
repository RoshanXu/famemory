# -*- coding: utf-8 -*-
"""
FastAPI主应用
==============
"""

import os
import time

# 绕过代理
for k in ["HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"]:
    os.environ.pop(k, None)

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from datetime import datetime
import uuid
import asyncio
from typing import Dict
import shutil

from config import APP_CONFIG, STORAGE_CONFIG
from backend.api.schemas import (
    ApiResponse, CreateProjectRequest, PhotoInfo, CharacterInfo,
    ProjectDetail, ProjectListItem, CreateCharacterRequest,
    GenerateRequest, TaskStatus, StoryOutline, ChapterInfo, SceneInfo,
    NarrativeStyle
)
from backend.task_logger import task_logger

# ==================== 应用初始化 ====================

app = FastAPI(
    title="家庭回忆应用 API",
    description="将家庭照片转化为动人的回忆视频",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件服务 - 提供上传的照片访问
uploads_dir = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "uploads"))
print(f"[DEBUG] 静态文件目录: {uploads_dir}, 存在: {os.path.exists(uploads_dir)}")
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")

# ==================== 内存存储（开发阶段，后续替换为数据库） ====================

projects_db: Dict[str, dict] = {}
tasks_db: Dict[str, dict] = {}

# ==================== 任务持久化存储 ====================
import json

TASKS_FILE = "data/tasks.json"

def load_tasks():
    """从文件加载任务数据"""
    global tasks_db
    if os.path.exists(TASKS_FILE):
        try:
            with open(TASKS_FILE, "r", encoding="utf-8") as f:
                tasks_db = json.load(f)
            print(f"[INFO] 已加载 {len(tasks_db)} 个历史任务记录")
        except Exception as e:
            print(f"[WARN] 加载任务数据失败: {e}")
            tasks_db = {}

def save_tasks():
    """保存任务数据到文件"""
    try:
        os.makedirs(os.path.dirname(TASKS_FILE), exist_ok=True)
        with open(TASKS_FILE, "w", encoding="utf-8") as f:
            json.dump(tasks_db, f, ensure_ascii=False, indent=2)
        
        # 同时同步保存到各项目的uploads文件夹
        for task_id, task in tasks_db.items():
            project_id = task.get("project_id")
            if project_id:
                project_tasks_file = f"uploads/{project_id}/tasks.json"
                try:
                    # 读取该项目已有的任务（如果有）
                    project_tasks = {}
                    if os.path.exists(project_tasks_file):
                        with open(project_tasks_file, "r", encoding="utf-8") as f:
                            project_tasks = json.load(f)
                    
                    # 更新该项目的任务
                    project_tasks[task_id] = task
                    
                    # 保存
                    with open(project_tasks_file, "w", encoding="utf-8") as f:
                        json.dump(project_tasks, f, ensure_ascii=False, indent=2)
                except Exception as e:
                    print(f"[WARN] 保存项目任务文件失败 {project_tasks_file}: {e}")
    except Exception as e:
        print(f"[ERROR] 保存任务数据失败: {e}")

# 应用启动时加载历史任务
load_tasks()

# ==================== 健康检查 ====================

@app.get("/health")
async def health_check():
    return {"status": "ok", "version": APP_CONFIG["version"]}


# ==================== 项目接口 ====================

@app.post("/api/v1/projects", response_model=ApiResponse)
async def create_project(req: CreateProjectRequest):
    """创建项目"""
    project_id = f"proj_{uuid.uuid4().hex[:12]}"
    now = datetime.now().isoformat()

    projects_db[project_id] = {
        "project_id": project_id,
        "title": req.title,
        "style": req.style.value,
        "status": "draft",
        "photos": [],
        "characters": [],
        "story_outline": None,
        "chapters": [],
        "scenes": [],
        "video_url": None,
        "created_at": now,
        "updated_at": now
    }

    return ApiResponse(data={
        "project_id": project_id,
        "title": req.title,
        "status": "draft",
        "created_at": now
    })


@app.get("/api/v1/projects", response_model=ApiResponse)
async def list_projects():
    """获取项目列表"""
    items = []
    for p in projects_db.values():
        items.append(ProjectListItem(
            project_id=p["project_id"],
            title=p["title"],
            photo_count=len(p["photos"]),
            status=p["status"],
            video_url=p.get("video_url"),
            created_at=p["created_at"]
        ).model_dump())

    return ApiResponse(data={"items": items, "total": len(items)})


@app.get("/api/v1/projects/{project_id}", response_model=ApiResponse)
async def get_project(project_id: str):
    """获取项目详情"""
    project = projects_db.get(project_id)
    if not project:
        return ApiResponse(code=2001, message="项目不存在")

    return ApiResponse(data=project)


@app.delete("/api/v1/projects/{project_id}", response_model=ApiResponse)
async def delete_project(project_id: str):
    """删除项目"""
    if project_id not in projects_db:
        return ApiResponse(code=2001, message="项目不存在")

    del projects_db[project_id]
    return ApiResponse(data={"deleted": True})


# ==================== 照片接口 ====================

@app.post("/api/v1/projects/{project_id}/photos", response_model=ApiResponse)
async def add_photo(
    project_id: str,
    file: UploadFile = File(None),
    description: str = Form(""),
    story_text: str = Form(""),
    order_index: int = Form(0)
):
    """添加照片，支持上传文件"""
    project = projects_db.get(project_id)
    if not project:
        return ApiResponse(code=2001, message="项目不存在")

    photo_id = f"p{len(project['photos']) + 1:02d}"
    now = datetime.now().isoformat()

    # 保存上传的文件
    file_path = None
    file_ext = ".jpg"  # 默认扩展名
    if file and file.filename:
        upload_dir = os.path.join(os.path.dirname(__file__), "..", "uploads", project_id)
        os.makedirs(upload_dir, exist_ok=True)
        
        file_ext = os.path.splitext(file.filename)[1] or ".jpg"
        file_name = f"{photo_id}{file_ext}"
        full_path = os.path.join(upload_dir, file_name)
        
        with open(full_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        file_path = os.path.abspath(full_path)
        print(f"[DEBUG] 照片已保存: {file_path}, 大小: {os.path.getsize(file_path)} bytes")
    else:
        print(f"[DEBUG] 未收到文件, file={file}, filename={file.filename if file else 'N/A'}")

    photo = {
        "photo_id": photo_id,
        "url": f"/uploads/{project_id}/{photo_id}{file_ext}" if file_path else f"https://placeholder/{photo_id}.jpg",
        "file_path": file_path,
        "description": description,
        "story_text": story_text,
        "voice_url": None,
        "voice_text": None,
        "order_index": order_index,
        "detected_year": None,
        "detected_characters": [],
        "detected_emotion": None,
        "created_at": now
    }

    print(f"[DEBUG] 保存照片数据: photo_id={photo_id}, description={description!r}, story_text={story_text!r}")

    project["photos"].append(photo)
    project["updated_at"] = now

    # 初始化项目日志
    task_logger.get_or_create_log(project_id)

    return ApiResponse(data={
        "photo_id": photo_id,
        "url": photo["url"],
        "description": description,
        "file_path": file_path,
    })


@app.get("/api/v1/projects/{project_id}/photos", response_model=ApiResponse)
async def list_photos(project_id: str):
    """获取照片列表"""
    project = projects_db.get(project_id)
    if not project:
        return ApiResponse(code=2001, message="项目不存在")

    return ApiResponse(data={"photos": project["photos"]})


@app.put("/api/v1/projects/{project_id}/photos/{photo_id}", response_model=ApiResponse)
async def update_photo(project_id: str, photo_id: str, description: str = "", story_text: str = "", order_index: int = -1):
    """更新照片说明"""
    project = projects_db.get(project_id)
    if not project:
        return ApiResponse(code=2001, message="项目不存在")

    for photo in project["photos"]:
        if photo["photo_id"] == photo_id:
            if description:
                photo["description"] = description
            if story_text:
                photo["story_text"] = story_text
            if order_index >= 0:
                photo["order_index"] = order_index
            project["updated_at"] = datetime.now().isoformat()
            return ApiResponse(data={"updated": True})

    return ApiResponse(code=2002, message="照片不存在")


@app.delete("/api/v1/projects/{project_id}/photos/{photo_id}", response_model=ApiResponse)
async def delete_photo(project_id: str, photo_id: str):
    """删除照片"""
    project = projects_db.get(project_id)
    if not project:
        return ApiResponse(code=2001, message="项目不存在")

    project["photos"] = [p for p in project["photos"] if p["photo_id"] != photo_id]
    project["updated_at"] = datetime.now().isoformat()
    return ApiResponse(data={"deleted": True})


# ==================== 人物接口 ====================

@app.post("/api/v1/projects/{project_id}/characters", response_model=ApiResponse)
async def create_character(project_id: str, req: CreateCharacterRequest):
    """创建人物，并更新照片的detected_characters"""
    project = projects_db.get(project_id)
    if not project:
        return ApiResponse(code=2001, message="项目不存在")

    character_id = f"c{len(project['characters']) + 1:02d}"

    character = {
        "character_id": character_id,
        "name": req.name,
        "description": req.description,
        "relationships": req.relationships,
        "consistent_traits": req.consistent_traits,
        "photo_ids": req.photo_ids,
        "branches": [b.dict() for b in req.branches] if req.branches else [],
        "voice_profile_id": None,
        "voice_preview_url": None
    }

    project["characters"].append(character)

    # 更新照片的detected_characters字段
    for photo in project["photos"]:
        if photo["photo_id"] in req.photo_ids:
            if req.name not in photo["detected_characters"]:
                photo["detected_characters"].append(req.name)

    return ApiResponse(data={"character_id": character_id, "name": req.name})


@app.post("/api/v1/projects/{project_id}/detect-characters", response_model=ApiResponse)
async def detect_characters(project_id: str):
    """自动识别照片内容+人物（使用豆包图片理解模型）"""
    import os
    for k in ["HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"]:
        os.environ.pop(k, None)

    project = projects_db.get(project_id)
    if not project:
        return ApiResponse(code=2001, message="项目不存在")

    if not project["photos"]:
        return ApiResponse(code=1001, message="请先上传照片")

    try:
        import httpx
        import json
        import base64
        from config import SEEDANCE_CONFIG

        api_key = SEEDANCE_CONFIG["api_key"]
        base_url = SEEDANCE_CONFIG["base_url"].rstrip("/")
        model = "doubao-seed-2-0-lite-260428"
        
        print(f"[DEBUG] 使用图片理解模型: {model}")

        # ===== 合并步骤：图片识别(C) + 人物识别(D)，一次调用完成 =====
        all_photo_descriptions = []
        all_characters_raw = []  # 收集所有照片的人物识别结果

        for p in project["photos"]:
            photo_id = p.get("photo_id", "")
            photo_path = p.get("file_path", "")
            user_desc = p.get("description", "") or ""  # A: 用户填写的照片描述
            story_text = p.get("story_text", "") or ""   # B: 背后的故事

            if not (photo_path and os.path.exists(photo_path)):
                all_photo_descriptions.append({
                    "photo_id": photo_id,
                    "user_description": user_desc,
                    "story_text": story_text,
                    "ai_description": "一张家庭照片",
                    "description": "一张家庭照片",
                    "auto_generated": False
                })
                continue

            start_time = int(time.time() * 1000)
            try:
                with open(photo_path, "rb") as f:
                    img_b64 = base64.b64encode(f.read()).decode("utf-8")

                # 构建prompt，包含用户填写的A(描述)和B(故事)
                context_parts = []
                if user_desc.strip():
                    context_parts.append(f"用户描述：{user_desc}")
                if story_text.strip():
                    context_parts.append(f"背后的故事：{story_text}")

                print(f"[DEBUG] 照片 {photo_id} - 用户描述: {user_desc[:50] if user_desc else '无'}, 故事: {story_text[:50] if story_text else '无'}")

                # 合并prompt：同时要求返回照片描述、人物识别、年份
                if context_parts:
                    context_text = '\n'.join(context_parts)
                    prompt_text = (
                        f"请根据以下用户提供的背景信息，分析这张照片。\n\n"
                        f"{context_text}\n\n"
                        f"请完成以下任务，严格按JSON格式返回：\n"
                        f"{{{{\n"
                        f"  \"description\": \"用一两句话客观描述照片中实际看到的内容（场景、人物动作、氛围）\",\n"
                        f"  \"estimated_year\": \"推测照片拍摄年份（如2020），如果无法判断返回null\",\n"
                        f"  \"characters\": [\n"
                        f"    {{{{\n"
                        f"      \"name\": \"人物称呼\",\n"
                        f"      \"gender\": \"男/女\",\n"
                        f"      \"suggested_relationship\": \"推测关系\",\n"
                        f"      \"features\": \"外貌特征描述\"\n"
                        f"    }}}}]\n"
                        f"}}}}\n"
                        f"注意：description要客观描述图片内容，characters只识别图中真实存在的人物。"
                    )
                else:
                    prompt_text = (
                        f"请分析这张照片，严格按JSON格式返回：\n"
                        f"{{{{\n"
                        f"  \"description\": \"用一两句话描述照片内容（场景、人物动作、氛围）\",\n"
                        f"  \"estimated_year\": \"推测照片拍摄年份（如2020），如果无法判断返回null\",\n"
                        f"  \"characters\": [\n"
                        f"    {{{{\n"
                        f"      \"name\": \"人物称呼\",\n"
                        f"      \"gender\": \"男/女\",\n"
                        f"      \"suggested_relationship\": \"推测关系\",\n"
                        f"      \"features\": \"外貌特征描述\"\n"
                        f"    }}}}]\n"
                        f"}}}}"
                    )

                headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
                payload = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": "你是一个家庭照片分析助手。请严格按JSON格式返回结果，不要返回其他内容。"},
                        {"role": "user", "content": [
                            {"type": "text", "text": prompt_text},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}}
                        ]}
                    ],
                    "temperature": 0.3,
                    "max_tokens": 1000
                }
                async with httpx.AsyncClient() as http_client:
                    resp = await http_client.post(
                        f"{base_url}/chat/completions",
                        json=payload, headers=headers, timeout=30
                    )
                    resp.raise_for_status()
                    result = resp.json()

                reply = result.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                duration = int(time.time() * 1000) - start_time

                # 解析JSON结果
                try:
                    json_start = reply.find("{")
                    json_end = reply.rfind("}") + 1
                    if json_start >= 0 and json_end > json_start:
                        parsed = json.loads(reply[json_start:json_end])
                    else:
                        parsed = {}
                except json.JSONDecodeError:
                    parsed = {}

                ai_desc = parsed.get("description", "一张家庭照片")
                photo_characters = parsed.get("characters", [])
                
                # 提取年份
                estimated_year = parsed.get("estimated_year")
                detected_year = None
                if estimated_year:
                    try:
                        detected_year = int(estimated_year)
                    except (ValueError, TypeError):
                        pass
                if detected_year:
                    p["detected_year"] = detected_year
                    print(f"[DEBUG] 照片 {photo_id} 识别年份: {detected_year}")

                # 记录日志
                task_logger.log_step(
                    project_id=project_id,
                    step=f"photo_analysis_{photo_id}",
                    model=model,
                    input_content={
                        "photo_id": photo_id,
                        "user_description": user_desc,
                        "story_text": story_text,
                        "prompt": prompt_text,
                        "image_size": os.path.getsize(photo_path)
                    },
                    output_content={
                        "ai_description": ai_desc,
                        "characters": photo_characters,
                        "raw_reply": reply
                    },
                    duration_ms=duration
                )

                # 保存结果
                p["ai_description"] = ai_desc
                all_photo_descriptions.append({
                    "photo_id": photo_id,
                    "user_description": user_desc,
                    "story_text": story_text,
                    "ai_description": ai_desc,
                    "description": ai_desc,
                    "auto_generated": True
                })

                # 收集人物识别结果
                for char in photo_characters:
                    all_characters_raw.append({
                        **char,
                        "photo_id": photo_id
                    })

            except Exception as e:
                print(f"[DEBUG] 照片 {photo_id} 分析失败: {e}")
                task_logger.log_step(
                    project_id=project_id,
                    step=f"photo_analysis_{photo_id}",
                    model=model,
                    input_content={"photo_id": photo_id},
                    output_content={},
                    error=str(e)
                )
                all_photo_descriptions.append({
                    "photo_id": photo_id,
                    "user_description": user_desc,
                    "story_text": story_text,
                    "ai_description": "一张家庭照片",
                    "description": "一张家庭照片",
                    "auto_generated": False
                })

        # ===== 汇总人物识别结果，合并相同人物 =====
        start_time = int(time.time() * 1000)
        
        # 按 name 分组合并人物
        character_map = {}
        for char in all_characters_raw:
            name = char.get("name", "未知人物")
            if name not in character_map:
                character_map[name] = {
                    "name": name,
                    "gender": char.get("gender", "未知"),
                    "suggested_relationship": char.get("suggested_relationship", ""),
                    "branches": []
                }
            # 添加到对应 branch
            branch_label = char.get("features", "")[:20] if char.get("features") else "默认"
            photo_id = char.get("photo_id", "")
            
            # 检查是否已有该照片的 branch
            found = False
            for branch in character_map[name]["branches"]:
                if photo_id in branch.get("photo_ids", []):
                    found = True
                    break
            
            if not found:
                character_map[name]["branches"].append({
                    "label": branch_label,
                    "photo_ids": [photo_id],
                    "features": char.get("features", "")
                })

        characters = list(character_map.values())
        duration = int(time.time() * 1000) - start_time

        # 记录人物汇总日志
        task_logger.log_step(
            project_id=project_id,
            step="character_summary",
            model=model,
            input_content={
                "raw_characters": all_characters_raw
            },
            output_content={
                "characters": characters
            },
            duration_ms=duration
        )

        # ===== 生成CG风格图片（用于后续视频生成） =====
        cg_start_time = int(time.time() * 1000)
        cg_results = []
        
        print(f"[DEBUG] ========== 开始CG风格图片生成 ==========")
        print(f"[DEBUG] 项目ID: {project_id}")
        print(f"[DEBUG] 照片数量: {len(project['photos'])}")
        
        try:
            from backend.clients.seedream_client import SeedreamClient
            seedream_client = SeedreamClient(api_key=SEEDANCE_CONFIG["api_key"])
            print(f"[DEBUG] SeedreamClient 初始化成功，API Key: {SEEDANCE_CONFIG['api_key'][:20]}...")
            
            for p in project["photos"]:
                photo_id = p.get("photo_id", "")
                photo_path = p.get("file_path", "")
                
                if not (photo_path and os.path.exists(photo_path)):
                    cg_results.append({"photo_id": photo_id, "cg_url": None, "cg_local_path": None, "error": "无照片文件"})
                    continue
                
                try:
                    # 构建CG风格提示词，结合用户描述
                    user_desc = p.get("description", "") or ""
                    ai_desc = p.get("ai_description", "") or ""
                    
                    cg_prompt = (
                        "将这张照片转换为精美的CG动画风格插画。"
                        "保持人物的外貌特征、姿势、表情和场景构图不变，"
                        "使用温暖柔和的色彩，细腻的光影效果，"
                        "画面质感接近吉卜力动画风格，温馨治愈的氛围。"
                    )
                    if user_desc:
                        cg_prompt += f" 场景背景：{user_desc}"
                    if ai_desc:
                        cg_prompt += f" 画面参考：{ai_desc}"
                    
                    print(f"[DEBUG] 开始生成CG风格图片: {photo_id}...")
                    # 从配置读取图片生成模型
                    img_model_config = SEEDANCE_CONFIG.get("models", {}).get("image_generation", {})
                    cg_url = await seedream_client.generate_cg_style(
                        image_path=photo_path,
                        prompt=cg_prompt,
                        model=img_model_config.get("model", "doubao-seedream-4-5-251128"),
                        size=img_model_config.get("size", "adaptive"),
                        watermark=img_model_config.get("watermark", False),
                        sequential_image_generation="disabled"  # 生成单图
                    )
                    
                    cg_local_path = None
                    if cg_url:
                        # 下载CG图片并保存到本地
                        try:
                            import httpx
                            headers = {}
                            if not cg_url.startswith("data:"):
                                headers = {"Authorization": f"Bearer {SEEDANCE_CONFIG['api_key']}"}
                            
                            async with httpx.AsyncClient() as dl_client:
                                cg_resp = await dl_client.get(cg_url, headers=headers, timeout=60)
                                cg_resp.raise_for_status()
                                
                                # 保存到项目文件夹
                                cg_dir = os.path.dirname(photo_path)
                                cg_local_path = os.path.join(cg_dir, f"{photo_id}_cg.png")
                                with open(cg_local_path, "wb") as f:
                                    f.write(cg_resp.content)
                                
                                print(f"[DEBUG] CG图片已保存: {cg_local_path}")
                                
                                # 更新照片的cg_style_url为本地图标路径
                                p["cg_style_url"] = f"/uploads/{project_id}/{photo_id}_cg.png"
                                p["cg_local_path"] = cg_local_path
                        except Exception as dl_err:
                            print(f"[DEBUG] 下载CG图片失败: {dl_err}")
                            # 仍然保存URL
                            p["cg_style_url"] = cg_url
                        
                        cg_results.append({"photo_id": photo_id, "cg_url": cg_url, "cg_local_path": cg_local_path})
                        print(f"[DEBUG] 已设置 cg_style_url: {p.get('cg_style_url')}")
                    else:
                        cg_results.append({"photo_id": photo_id, "cg_url": None, "cg_local_path": None, "error": "生成失败"})
                        
                except Exception as e:
                    print(f"[DEBUG] CG风格图片生成异常: {photo_id} - {e}")
                    cg_results.append({"photo_id": photo_id, "cg_url": None, "cg_local_path": None, "error": str(e)})
            
            cg_duration = int(time.time() * 1000) - cg_start_time
            
            # 验证 cg_style_url 是否保存成功
            print(f"[DEBUG] CG生成完成，验证 projects_db 中的 cg_style_url:")
            for p in projects_db[project_id]["photos"]:
                print(f"[DEBUG]   照片 {p.get('photo_id')}: cg_style_url = {p.get('cg_style_url')}")
            
            # 记录CG生成日志
            img_model_config = SEEDANCE_CONFIG.get("models", {}).get("image_generation", {})
            task_logger.log_step(
                project_id=project_id,
                step="cg_style_generation",
                model=img_model_config.get("model", "doubao-seedream-4-5-251128"),
                input_content={
                    "photo_count": len(project["photos"])
                },
                output_content={
                    "cg_results": cg_results
                },
                duration_ms=cg_duration
            )
            
        except ImportError as ie:
            print(f"[DEBUG] SeedreamClient 导入失败: {ie}")
            cg_results.append({"error": f"SeedreamClient 导入失败: {ie}"})
        except Exception as e:
            print(f"[DEBUG] CG生成过程异常: {e}")
            import traceback
            traceback.print_exc()
            cg_results.append({"error": f"CG生成异常: {e}"})

        return ApiResponse(data={
            "photo_descriptions": all_photo_descriptions,
            "characters": characters,
            "cg_results": cg_results
        })

    except Exception as e:
        return ApiResponse(code=3001, message=f"人物识别失败: {str(e)}")


@app.get("/api/v1/projects/{project_id}/characters", response_model=ApiResponse)
async def list_characters(project_id: str):
    """获取人物列表"""
    project = projects_db.get(project_id)
    if not project:
        return ApiResponse(code=2001, message="项目不存在")

    return ApiResponse(data={"characters": project["characters"]})


# ==================== 故事生成接口 ====================

@app.post("/api/v1/projects/{project_id}/generate-story", response_model=ApiResponse)
async def generate_story(project_id: str, req: GenerateRequest = None):
    """生成故事脚本（调用DeepSeek）"""
    if req is None:
        req = GenerateRequest()
    
    project = projects_db.get(project_id)
    if not project:
        return ApiResponse(code=2001, message="项目不存在")

    if not project["photos"]:
        return ApiResponse(code=1001, message="请先上传照片")

    user_requirements = req.user_requirements or ""

    try:
        from backend.clients import DeepSeekStoryClient, Photo, Character, NarrativeStyle
        from config import DEEPSEEK_CONFIG

        client = DeepSeekStoryClient(api_key=DEEPSEEK_CONFIG["api_key"])

        # 直接使用 detect-characters 已保存的数据（A+B+C+D）
        # 转换照片数据
        photos = []
        for p in project["photos"]:
            desc = p.get("description", "") or ""
            story_text = p.get("story_text", "") or ""
            ai_desc = p.get("ai_description", "") or ""
            
            # 如果用户没填描述，用AI识别的作为兜底
            if not desc.strip() and ai_desc.strip():
                desc = ai_desc
            
            photos.append(Photo(
                photo_id=p["photo_id"],
                url=p["url"],
                description=desc,                       # A: 用户描述（无则用C兜底）
                story_text=story_text,                  # B: 背后故事
                ai_description=ai_desc,                 # C: AI识别
                year=p.get("detected_year"),
                characters=p.get("detected_characters", []),
                emotion_tag=p.get("detected_emotion")
            ))

        # 转换人物数据，结合用户编辑的描述和年龄段分支
        characters = []
        for c in project["characters"]:
            chars = c.get("relationships", [])
            traits = c.get("consistent_traits", [])
            # 如果有 description 字段，拆分为 traits
            desc = c.get("description", "")
            if desc and not traits:
                traits = [desc]
            # 构建人物信息，包含年龄段分支
            char_info = f"{c['name']}"
            if chars:
                char_info += f" (关系: {', '.join(chars)})"
            if traits:
                char_info += f" | 特征: {', '.join(traits)}"
            # 添加年龄段分支信息
            branches = c.get("branches", [])
            if branches:
                char_info += " | 年龄段: "
                branch_info = []
                for b in branches:
                    label = b.get("label", "")
                    branch_desc = b.get("description", "")
                    if label and branch_desc:
                        branch_info.append(f"{label}({branch_desc})")
                    elif label:
                        branch_info.append(label)
                char_info += "; ".join(branch_info)
            
            characters.append(Character(
                character_id=c["character_id"],
                name=char_info,
                relationships=chars,
                consistent_traits=traits
            ))

        # 确定叙事风格
        style_map = {
            "温馨感人": NarrativeStyle.WARM,
            "轻松欢快": NarrativeStyle.JOYFUL,
            "深沉怀旧": NarrativeStyle.NOSTALGIC
        }
        style = style_map.get(project["style"], NarrativeStyle.WARM)

        # 如果用户有自定义要求，添加一个特殊人物条目来传递
        if user_requirements:
            characters.append(Character(
                character_id="__user_requirements__",
                name="",
                relationships=[],
                consistent_traits=[],
                evolution_notes=user_requirements
            ))

        # 生成故事大纲
        outline = await client.generate_story_outline(photos, characters, style)

        # 生成故事大纲
        project["story_outline"] = {
            "title": outline.title,
            "theme": outline.theme,
            "structure": outline.structure,
            "emotion_arc": outline.emotion_arc
        }

        # 生成章节
        project["chapters"] = [
            {
                "chapter_id": ch.chapter_id,
                "title": ch.title,
                "photo_ids": ch.photo_ids,
                "time_range": ch.time_range,
                "emotion": ch.emotion,
                "key_moment": ch.key_moment,
                "summary": ch.summary
            }
            for ch in outline.chapters
        ]

        # 生成分镜（传入characters以生成更好的故事主线）
        photo_dict = {p.photo_id: p for p in photos}
        scenes = await client.generate_storyboard(outline, photo_dict, characters, style, project_id, task_logger)

        project["scenes"] = [
            {
                "scene_id": s.scene_id,
                "photo_id": s.photo_id,
                "duration": s.duration,
                "shot_description": s.shot_description,
                "voiceover": s.voiceover,
                "emotion": s.emotion,
                "bgm": s.bgm,
                "transition": s.transition
            }
            for s in scenes
        ]

        project["status"] = "story_ready"
        project["updated_at"] = datetime.now().isoformat()

        return ApiResponse(data={
            "story_outline": project["story_outline"],
            "chapters": project["chapters"],
            "scenes": project["scenes"]
        })

    except Exception as e:
        return ApiResponse(code=3001, message=f"故事生成失败: {str(e)}")


# ==================== 视频生成接口 ====================

@app.post("/api/v1/projects/{project_id}/generate-video", response_model=ApiResponse)
async def generate_video(project_id: str):
    """生成视频（调用Seedance）"""
    project = projects_db.get(project_id)
    if not project:
        return ApiResponse(code=2001, message="项目不存在")

    if not project.get("scenes"):
        return ApiResponse(code=1001, message="请先生成故事脚本")

    # 创建异步任务
    task_id = f"task_{uuid.uuid4().hex[:12]}"
    tasks_db[task_id] = {
        "task_id": task_id,
        "project_id": project_id,
        "status": "processing",
        "progress": 0.0,
        "current_step": "初始化...",
        "scene_results": {},  # 各场景的生成结果
        "created_at": datetime.now().isoformat()
    }

    # 后台执行视频生成
    asyncio.create_task(_generate_video_background(task_id, project_id))

    return ApiResponse(data={"task_id": task_id, "status": "processing"})


async def _generate_video_background(task_id: str, project_id: str):
    """后台视频生成任务 - 使用 P(照片) + E(创作脚本)"""
    from backend.clients import DoubaoSeedanceClient
    from config import SEEDANCE_CONFIG

    client = DoubaoSeedanceClient(
        api_key=SEEDANCE_CONFIG["api_key"],
        base_url=SEEDANCE_CONFIG["base_url"]
    )

    try:
        # 直接从 projects_db 读取，确保获取最新数据
        project = projects_db.get(project_id)
        if not project:
            raise Exception(f"项目 {project_id} 不存在")
        scenes = project.get("scenes", [])
        photos = {p["photo_id"]: p for p in project.get("photos", [])}
        print(f"[DEBUG] 视频生成 - 项目 {project_id}, 照片数: {len(photos)}")
        for pid, p in photos.items():
            print(f"[DEBUG]   照片 {pid}: cg_style_url = {p.get('cg_style_url')}")
        total = len(scenes)
        video_urls = []

        for i, scene in enumerate(scenes):
            progress = (i + 1) / total
            tasks_db[task_id]["progress"] = progress
            tasks_db[task_id]["current_step"] = f"生成第 {i+1}/{total} 个场景..."
            save_tasks()  # 每次进度更新时保存

            try:
                # 获取对应的照片 P
                photo_id = scene.get("photo_id")
                photo = photos.get(photo_id, {})
                photo_path = photo.get("file_path", "")
                
                # 优先使用CG风格图片，如果没有则使用原图
                cg_url = photo.get("cg_style_url")
                cg_local_path = photo.get("cg_local_path")
                print(f"[DEBUG] 照片 {photo_id} - cg_style_url: {cg_url}, cg_local_path: {cg_local_path}")
                
                # 将照片转为 base64，作为首帧参考图
                first_frame = None
                if cg_local_path and os.path.exists(cg_local_path):
                    # 使用本地CG图片文件
                    try:
                        import base64 as b64mod
                        with open(cg_local_path, "rb") as img_file:
                            cg_b64 = b64mod.b64encode(img_file.read()).decode("utf-8")
                        first_frame = f"data:image/png;base64,{cg_b64}"
                        print(f"[DEBUG] 使用本地CG风格图片作为首帧: {photo_id}")
                    except Exception as e:
                        print(f"[DEBUG] 读取本地CG图片失败: {e}")
                elif cg_url and cg_url.startswith("data:"):
                    # 使用CG图片的base64数据
                    first_frame = cg_url
                    print(f"[DEBUG] 使用CG风格图片(base64)作为首帧: {photo_id}")
                elif cg_url and cg_url.startswith("http"):
                    # 下载远程CG图片
                    try:
                        import httpx as dl_client
                        async with dl_client.AsyncClient() as dl:
                            cg_resp = await dl.get(cg_url, timeout=30)
                            cg_resp.raise_for_status()
                            import base64 as b64mod
                            cg_b64 = b64mod.b64encode(cg_resp.content).decode("utf-8")
                            first_frame = f"data:image/png;base64,{cg_b64}"
                        print(f"[DEBUG] 使用远程CG风格图片作为首帧: {photo_id}")
                    except Exception as e:
                        print(f"[DEBUG] 下载CG图片失败: {e}")
                
                # 如果没有CG图片，使用原图
                if not first_frame and photo_path and os.path.exists(photo_path):
                    import base64 as b64mod
                    with open(photo_path, "rb") as img_file:
                        img_base64 = b64mod.b64encode(img_file.read()).decode("utf-8")
                    ext = os.path.splitext(photo_path)[1].lstrip(".") or "jpg"
                    mime = f"image/{ext}" if ext in ("png", "jpeg", "jpg", "webp") else "image/jpeg"
                    first_frame = f"data:{mime};base64,{img_base64}"
                
                # 构建创作脚本 E: 镜头描述 + 旁白 + 情感
                shot_desc = scene.get("shot_description", "")
                voiceover = scene.get("voiceover", "")
                emotion = scene.get("emotion", "温馨")
                prompt = f"{shot_desc}。旁白：{voiceover}。整体氛围：{emotion}。"
                
                # 根据原图尺寸判断视频比例
                video_ratio = "16:9"  # 默认横版
                try:
                    from PIL import Image
                    with Image.open(photo_path) as img:
                        width, height = img.size
                        if height > width:
                            video_ratio = "9:16"  # 竖版
                            print(f"[DEBUG] 照片 {photo_id} 为竖版 ({width}x{height})，使用 9:16 比例")
                        else:
                            print(f"[DEBUG] 照片 {photo_id} 为横版 ({width}x{height})，使用 16:9 比例")
                except Exception as e:
                    print(f"[DEBUG] 无法读取图片尺寸，使用默认 16:9 比例: {e}")
                
                # ===== 生成分镜图片 =====
                storyboard_image = first_frame  # 默认用CG图
                storyboard_local_path = None
                scene_id = scene.get("scene_id", f"scene_{i+1}")
                
                if cg_local_path and os.path.exists(cg_local_path):
                    try:
                        from backend.clients.seedream_client import SeedreamClient
                        seedream_client = SeedreamClient(api_key=SEEDANCE_CONFIG["api_key"])
                        
                        # 分镜图提示词：基于CG图，生成符合场景描述的画面
                        storyboard_prompt = (
                            f"参考这张CG图片的画面和人物位置，"
                            f"生成符合以下描述的画面：{shot_desc}。"
                            f"保持CG图的风格、色彩和人物特征。"
                        )
                        
                        # 异步生成
                        print(f"[DEBUG] 开始生成分镜图 {scene_id}...")
                        cg_resp = await seedream_client._generate_image(
                            prompt=storyboard_prompt,
                            image_path=cg_local_path,
                            model="doubao-seedream-4-5-251128",
                            size="2K",
                            watermark=False
                        )
                        
                        if cg_resp and cg_resp.get("data") and cg_resp["data"][0].get("url"):
                            storyboard_url = cg_resp["data"][0]["url"]
                            
                            # 下载并保存分镜图
                            import httpx as dl_client
                            async with dl_client.AsyncClient() as dl:
                                sb_resp = await dl.get(storyboard_url, timeout=30)
                                sb_resp.raise_for_status()
                                
                                video_dir = os.path.dirname(photo_path)
                                storyboard_local_path = os.path.join(video_dir, f"{scene_id}_storyboard.png")
                                with open(storyboard_local_path, "wb") as f:
                                    f.write(sb_resp.content)
                                
                                # 转为 base64 用于视频生成
                                import base64 as b64mod
                                with open(storyboard_local_path, "rb") as f:
                                    sb_b64 = b64mod.b64encode(f.read()).decode("utf-8")
                                storyboard_image = f"data:image/png;base64,{sb_b64}"
                                
                                print(f"[DEBUG] 分镜图已生成: {storyboard_local_path}")
                                
                                # 保存分镜图路径到场景数据
                                project["scenes"][i]["storyboard_image"] = f"/uploads/{project_id}/{scene_id}_storyboard.png"
                                project["scenes"][i]["storyboard_local_path"] = storyboard_local_path
                        else:
                            print(f"[DEBUG] 分镜图生成失败，使用CG图")
                    except Exception as sb_err:
                        print(f"[DEBUG] 生成分镜图失败: {sb_err}，使用CG图")
                
                print(f"[DEBUG] 生成视频 - 场景{i+1}: photo_id={photo_id}, ratio={video_ratio}, has_first_frame={storyboard_image is not None}, prompt={prompt[:100]}...")

                vid_task_id = await client.generate_video(
                    prompt=prompt,
                    first_frame_image=storyboard_image,  # 使用分镜图作为首帧
                    duration=min(scene.get("duration", 5), 8),  # Seedance 最大8秒
                    ratio=video_ratio,
                    generate_audio=False
                )
                
                print(f"[DEBUG] 场景{i+1} Seedance任务ID: {vid_task_id}")

                result = await client.wait_for_completion(vid_task_id, max_wait=300)
                video_url = result.get("output", {}).get("video_url", "")

                # 更新场景状态
                scene_id = scene.get("scene_id", f"scene_{i+1}")
                if video_url:
                    # 下载视频并保存到本地
                    local_video_path = None
                    try:
                        import httpx as dl_client
                        async with dl_client.AsyncClient() as dl:
                            video_resp = await dl.get(video_url, timeout=60)
                            video_resp.raise_for_status()
                            
                            # 保存到项目文件夹
                            video_dir = os.path.dirname(photo_path)
                            local_video_path = os.path.join(video_dir, f"{scene_id}.mp4")
                            with open(local_video_path, "wb") as f:
                                f.write(video_resp.content)
                            
                            print(f"[DEBUG] 场景{i+1} 视频已下载: {local_video_path}")
                    except Exception as dl_err:
                        print(f"[DEBUG] 下载视频失败: {dl_err}")
                    
                    video_urls.append(video_url)
                    print(f"[DEBUG] 场景{i+1} 视频生成成功: {video_url}")
                    tasks_db[task_id]["scene_results"][scene_id] = {
                        "status": "completed",
                        "video_url": video_url,
                        "local_path": local_video_path,
                        "seedance_task_id": vid_task_id,
                        "storyboard_image": project["scenes"][i].get("storyboard_image"),
                        "storyboard_local_path": storyboard_local_path
                    }
                else:
                    tasks_db[task_id]["scene_results"][scene_id] = {
                        "status": "completed",
                        "video_url": None,
                        "warning": "未返回视频URL"
                    }
                save_tasks()  # 场景完成后保存

            except Exception as e:
                error_msg = str(e)
                print(f"[ERROR] 场景 {scene.get('scene_id')} 生成失败: {error_msg}")
                
                # 更新场景状态
                scene_id = scene.get("scene_id", f"scene_{i+1}")
                tasks_db[task_id]["scene_results"][scene_id] = {
                    "status": "failed",
                    "error": error_msg
                }
                
                # 检查是否是敏感内容错误
                if "InputImageSensitiveContentDetected" in error_msg:
                    tasks_db[task_id]["status"] = "failed"
                    tasks_db[task_id]["error_message"] = "视频生成失败：输入图片包含真实人物，无法生成视频。请使用不含真实人物的照片重试。"
                    return
                
                import traceback
                traceback.print_exc()

        tasks_db[task_id]["status"] = "completed"
        tasks_db[task_id]["progress"] = 1.0
        tasks_db[task_id]["current_step"] = "完成"
        tasks_db[task_id]["video_urls"] = video_urls

        project["status"] = "completed"
        project["video_url"] = video_urls[0] if video_urls else None
        project["updated_at"] = datetime.now().isoformat()
        save_tasks()  # 任务最终完成时保存

    except Exception as e:
        tasks_db[task_id]["status"] = "failed"
        tasks_db[task_id]["error_message"] = str(e)
        save_tasks()  # 任务失败时保存


@app.get("/api/v1/tasks/{task_id}", response_model=ApiResponse)
async def get_task_status(task_id: str):
    """查询任务状态"""
    task = tasks_db.get(task_id)
    if not task:
        return ApiResponse(code=1001, message="任务不存在")

    return ApiResponse(data=task)


# ==================== 任务日志接口 ====================

@app.post("/api/v1/projects/{project_id}/test-log", response_model=ApiResponse)
async def create_test_log(project_id: str):
    """创建测试日志（用于查看日志格式）"""
    # 记录图片理解步骤
    task_logger.log_step(
        project_id=project_id,
        step="image_understanding",
        model="doubao-seed-2-0-lite-260428",
        input_content={
            "photo_id": "p01",
            "prompt": "请用一两句话描述这张照片的内容",
            "image_size": "1920x1080"
        },
        output_content={
            "description": "爸爸抱着婴儿坐在公园的长椅上，阳光洒在他们身上，画面温馨幸福。",
            "characters": ["爸爸", "婴儿"],
            "scene": "公园"
        },
        duration_ms=1250
    )
    
    # 记录人物识别步骤
    task_logger.log_step(
        project_id=project_id,
        step="character_detection",
        model="doubao-seed-2-0-lite-260428",
        input_content={
            "photo_descriptions": [
                "p01: 爸爸抱着婴儿坐在公园",
                "p02: 爸爸教孩子走路"
            ]
        },
        output_content={
            "characters": [
                {
                    "name": "爸爸",
                    "relationship": "父亲",
                    "branches": [
                        {"label": "青年", "photo_ids": ["p01", "p02"]}
                    ]
                }
            ]
        },
        duration_ms=2100
    )
    
    # 记录故事生成步骤
    task_logger.log_step(
        project_id=project_id,
        step="story_generation",
        model="deepseek-4.0-pro",
        input_content={
            "photos": [
                {"id": "p01", "desc": "爸爸抱着婴儿坐在公园"},
                {"id": "p02", "desc": "爸爸教孩子走路"}
            ],
            "characters": ["爸爸", "孩子"],
            "style": "温馨感人"
        },
        output_content={
            "story_mainline": "记得小时候，爸爸总是在我身边...",
            "scenes": [
                {"scene_id": "S01", "photo_id": "p01", "voiceover": "记得那个阳光明媚的下午..."},
                {"scene_id": "S02", "photo_id": "p02", "voiceover": "渐渐地，我学会了走路..."}
            ]
        },
        duration_ms=3500
    )
    
    # 获取日志路径
    log_path = os.path.join("logs/projects", project_id, "task_log.json")
    
    return ApiResponse(data={
        "message": "测试日志已创建",
        "log_path": log_path,
        "project_id": project_id
    })


@app.get("/api/v1/projects/{project_id}/logs", response_model=ApiResponse)
async def get_project_logs(project_id: str):
    """获取项目任务日志"""
    log = task_logger.get_log(project_id)
    if not log:
        return ApiResponse(code=1001, message="暂无日志")
    
    return ApiResponse(data=log.to_dict())


# ==================== 启动入口 ====================

if __name__ == "__main__":
    import uvicorn

    # 确保上传和输出目录存在
    os.makedirs(STORAGE_CONFIG["local"]["upload_path"], exist_ok=True)
    os.makedirs(STORAGE_CONFIG["local"]["output_path"], exist_ok=True)

    print("=" * 50)
    print("  家庭回忆应用 API 服务")
    print("  http://localhost:8000")
    print("  API文档: http://localhost:8000/docs")
    print("=" * 50)

    uvicorn.run(app, host="0.0.0.0", port=8000)
