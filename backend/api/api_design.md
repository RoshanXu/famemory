# 家庭回忆应用 - 后端API接口设计

## 一、API概述

### 1.1 基本信息

| 项目 | 说明 |
|------|------|
| 基础URL | `/api/v1` |
| 数据格式 | JSON |
| 认证方式 | JWT Token |
| 字符编码 | UTF-8 |

### 1.2 通用响应格式

```json
{
    "code": 0,           // 0=成功，其他=错误码
    "message": "success", // 消息
    "data": {}           // 数据体
}
```

### 1.3 错误码

| 错误码 | 说明 |
|--------|------|
| 0 | 成功 |
| 1001 | 参数错误 |
| 1002 | 认证失败 |
| 2001 | 项目不存在 |
| 2002 | 照片不存在 |
| 3001 | AI服务调用失败 |
| 3002 | 视频生成失败 |
| 3003 | 语音合成失败 |

---

## 二、用户接口

### 2.1 用户注册

```
POST /api/v1/auth/register
```

**请求参数：**
```json
{
    "phone": "13800138000",
    "password": "encrypted_password",
    "nickname": "小明"
}
```

**响应：**
```json
{
    "code": 0,
    "data": {
        "user_id": "u_abc123",
        "token": "jwt_token_here"
    }
}
```

### 2.2 用户登录

```
POST /api/v1/auth/login
```

**请求参数：**
```json
{
    "phone": "13800138000",
    "password": "encrypted_password"
}
```

---

## 三、项目接口

### 3.1 创建项目

```
POST /api/v1/projects
```

**请求参数：**
```json
{
    "title": "小明成长记录",
    "style": "温馨感人"
}
```

**响应：**
```json
{
    "code": 0,
    "data": {
        "project_id": "proj_20250520xxx",
        "title": "小明成长记录",
        "status": "draft",
        "created_at": "2025-05-20T10:30:00Z"
    }
}
```

### 3.2 获取项目列表

```
GET /api/v1/projects
```

**查询参数：**
- `page`: 页码（默认1）
- `page_size`: 每页数量（默认10）

**响应：**
```json
{
    "code": 0,
    "data": {
        "items": [
            {
                "project_id": "proj_xxx",
                "title": "小明成长记录",
                "photo_count": 5,
                "status": "completed",
                "video_url": "https://xxx.mp4",
                "created_at": "2025-05-20T10:30:00Z"
            }
        ],
        "total": 10,
        "page": 1,
        "page_size": 10
    }
}
```

### 3.3 获取项目详情

```
GET /api/v1/projects/{project_id}
```

**响应：**
```json
{
    "code": 0,
    "data": {
        "project_id": "proj_xxx",
        "title": "小明成长记录",
        "style": "温馨感人",
        "photos": [
            {
                "photo_id": "p01",
                "url": "https://xxx.jpg",
                "description": "5岁生日",
                "voice_url": "https://xxx.mp3",
                "detected_year": 1995,
                "detected_characters": ["小明", "爷爷"],
                "emotion": "温馨"
            }
        ],
        "characters": [
            {
                "character_id": "c01",
                "name": "小明",
                "voice_profile_id": "vp_xxx"
            }
        ],
        "story": {
            "title": "从蜡烛到西装",
            "chapters": [...],
            "scenes": [...]
        },
        "video_url": "https://xxx.mp4",
        "status": "completed"
    }
}
```

### 3.4 删除项目

```
DELETE /api/v1/projects/{project_id}
```

---

## 四、照片接口

### 4.1 上传照片

```
POST /api/v1/projects/{project_id}/photos
Content-Type: multipart/form-data
```

**请求参数：**
- `file`: 照片文件（支持JPG/PNG，最大20MB）
- `description`: 文字说明（可选）
- `order_index`: 排序索引

**响应：**
```json
{
    "code": 0,
    "data": {
        "photo_id": "p01",
        "url": "https://xxx.jpg",
        "thumbnail_url": "https://xxx_thumb.jpg"
    }
}
```

### 4.2 上传语音说明

```
POST /api/v1/projects/{project_id}/photos/{photo_id}/voice
Content-Type: multipart/form-data
```

**请求参数：**
- `file`: 语音文件（WAV/MP3，最大10MB）

**响应：**
```json
{
    "code": 0,
    "data": {
        "voice_url": "https://xxx.mp3",
        "recognized_text": "这是小明5岁生日那天..."
    }
}
```

### 4.3 更新照片说明

```
PUT /api/v1/projects/{project_id}/photos/{photo_id}
```

**请求参数：**
```json
{
    "description": "更新后的说明",
    "order_index": 0
}
```

### 4.4 删除照片

```
DELETE /api/v1/projects/{project_id}/photos/{photo_id}
```

---

## 五、人物与声音接口

### 5.1 创建人物

```
POST /api/v1/projects/{project_id}/characters
```

**请求参数：**
```json
{
    "name": "爷爷",
    "relationships": ["小明的爷爷"],
    "consistent_traits": ["慈祥", "温和"]
}
```

### 5.2 上传声音样本

```
POST /api/v1/projects/{project_id}/characters/{character_id}/voice
Content-Type: multipart/form-data
```

**请求参数：**
- `file`: 声音样本（WAV/MP3，10秒以上）

**响应：**
```json
{
    "code": 0,
    "data": {
        "voice_profile_id": "vp_xxx",
        "voice_preview_url": "https://xxx.mp3"
    }
}
```

### 5.3 获取声音列表

```
GET /api/v1/projects/{project_id}/voices
```

---

## 六、生成接口

### 6.1 开始生成视频

```
POST /api/v1/projects/{project_id}/generate
```

**请求参数：**
```json
{
    "style": "温馨感人",
    "background_music_url": "https://xxx.mp3"
}
```

**响应：**
```json
{
    "code": 0,
    "data": {
        "task_id": "task_xxx",
        "status": "processing"
    }
}
```

### 6.2 查询生成进度

```
GET /api/v1/tasks/{task_id}
```

**响应：**
```json
{
    "code": 0,
    "data": {
        "task_id": "task_xxx",
        "status": "processing",
        "progress": 0.65,
        "current_step": "生成视频 - 第3/5个场景",
        "story": {
            "title": "从蜡烛到西装",
            "outline": {...}
        }
    }
}
```

### 6.3 WebSocket实时进度

```
WS /api/v1/ws/tasks/{task_id}
```

**推送消息：**
```json
{
    "type": "progress",
    "progress": 0.65,
    "step": "生成视频 - 第3/5个场景"
}
```

```json
{
    "type": "completed",
    "progress": 1.0,
    "video_url": "https://xxx.mp4",
    "story": {...}
}
```

---

## 七、分享接口

### 7.1 生成分享链接

```
POST /api/v1/projects/{project_id}/share
```

**响应：**
```json
{
    "code": 0,
    "data": {
        "share_id": "share_xxx",
        "share_url": "https://family.app/share/share_xxx",
        "qrcode_url": "https://xxx/qrcode.png"
    }
}
```

### 7.2 获取分享内容

```
GET /api/v1/share/{share_id}
```

---

## 八、接口调用流程

### 8.1 完整视频生成流程

```
1. 注册/登录 → 获取token

2. 创建项目
   POST /api/v1/projects
   → project_id

3. 上传照片（可批量）
   POST /api/v1/projects/{project_id}/photos
   → photo_id列表

4. 上传语音说明（可选）
   POST /api/v1/projects/{project_id}/photos/{photo_id}/voice
   → recognized_text

5. 创建人物
   POST /api/v1/projects/{project_id}/characters
   → character_id

6. 上传声音样本（可选）
   POST /api/v1/projects/{project_id}/characters/{character_id}/voice
   → voice_profile_id

7. 开始生成
   POST /api/v1/projects/{project_id}/generate
   → task_id

8. 轮询进度（WebSocket或轮询）
   GET /api/v1/tasks/{task_id}
   或 WS /api/v1/ws/tasks/{task_id}

9. 生成完成
   获取 video_url

10. 生成分享
    POST /api/v1/projects/{project_id}/share
    → share_url
```

---

## 九、技术实现

### 9.1 目录结构

```
backend/
├── main.py                 # FastAPI入口
├── config.py               # 配置（从config/导入）
├── api/
│   ├── __init__.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py         # 认证接口
│   │   ├── projects.py     # 项目接口
│   │   ├── photos.py       # 照片接口
│   │   ├── characters.py   # 人物接口
│   │   └── tasks.py        # 任务接口
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py      # Pydantic模型
│   └── middleware/
│       ├── __init__.py
│       └── auth.py         # 认证中间件
├── clients/                # AI客户端
├── services/               # 业务逻辑
├── models/                 # 数据库模型
├── utils/                  # 工具函数
└── workers/
    └── tasks.py           # Celery异步任务
```

### 9.2 FastAPI入口示例

```python
# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import auth, projects, photos, tasks

app = FastAPI(title="家庭回忆应用 API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router, prefix="/api/v1/auth", tags=["认证"])
app.include_router(projects.router, prefix="/api/v1/projects", tags=["项目"])
app.include_router(photos.router, prefix="/api/v1/photos", tags=["照片"])
app.include_router(tasks.router, prefix="/api/v1/tasks", tags=["任务"])

@app.get("/health")
async def health():
    return {"status": "ok"}
```

### 9.3 Celery异步任务

```python
# workers/tasks.py
from celery import Celery
from backend.services import FamilyMemoryEngine

celery_app = Celery('tasks', broker='redis://localhost:6379/0')

@celery_app.task
def generate_memory_video(project_id: str):
    engine = FamilyMemoryEngine(...)
    result = asyncio.run(engine.create_memory_video(project_id))
    return result
```

---

## 十、部署建议

### 10.1 推荐架构

```
                    ┌─────────────┐
                    │   Nginx     │
                    │  (反向代理)  │
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
        ┌─────┴─────┐ ┌────┴────┐ ┌────┴────┐
        │  API Server │ │  Worker  │ │ WebSocket│
        │  (FastAPI)  │ │ (Celery) │ │ Server   │
        └─────┬─────┘ └────┬────┘ └──────────┘
              │            │
     ┌────────┴────────────┴────────┐
     │                                │
┌────┴────┐                   ┌────────┴────────┐
│  MySQL  │                   │      Redis       │
│ (数据)  │                   │ (缓存/消息队列)   │
└─────────┘                   └──────────────────┘
              │
     ┌────────┴────────┐
     │                 │
┌────┴────┐      ┌─────┴─────┐
│   OSS   │      │火山引擎ARK │
│ (文件)  │      │ (视频生成) │
└─────────┘      └───────────┘
```

### 10.2 环境变量

```bash
# .env
MINIMAX_API_KEY=xxx
MINIMAX_GROUP_ID=xxx
DEEPSEEK_API_KEY=xxx
SEEDANCE_API_KEY=ark-xxx
DATABASE_URL=mysql://user:pass@host:3306/db
REDIS_URL=redis://localhost:6379/0
OSS_ACCESS_KEY_ID=xxx
OSS_ACCESS_KEY_SECRET=xxx
OSS_BUCKET_NAME=family-memory
```
