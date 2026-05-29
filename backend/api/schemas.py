# -*- coding: utf-8 -*-
"""
Pydantic数据模型
================
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum


# ==================== 通用响应 ====================

class ApiResponse(BaseModel):
    """通用API响应"""
    code: int = 0
    message: str = "success"
    data: Optional[Any] = None


# ==================== 项目相关 ====================

class NarrativeStyle(str, Enum):
    WARM = "温馨感人"
    JOYFUL = "轻松欢快"
    NOSTALGIC = "深沉怀旧"


class CreateProjectRequest(BaseModel):
    """创建项目请求"""
    title: str = Field(..., min_length=1, max_length=100, description="项目标题")
    style: NarrativeStyle = Field(default=NarrativeStyle.WARM, description="叙事风格")


class PhotoInfo(BaseModel):
    """照片信息"""
    photo_id: str
    url: str
    thumbnail_url: Optional[str] = None
    description: str = ""
    voice_url: Optional[str] = None
    voice_text: Optional[str] = None
    order_index: int = 0
    detected_year: Optional[int] = None
    detected_characters: List[str] = Field(default_factory=list)
    detected_emotion: Optional[str] = None


class CharacterInfo(BaseModel):
    """人物信息"""
    character_id: str
    name: str
    relationships: List[str] = Field(default_factory=list)
    consistent_traits: List[str] = Field(default_factory=list)
    voice_profile_id: Optional[str] = None
    voice_preview_url: Optional[str] = None


class StoryOutline(BaseModel):
    """故事大纲"""
    title: str
    theme: str
    structure: str
    emotion_arc: List[str] = Field(default_factory=list)


class ChapterInfo(BaseModel):
    """章节信息"""
    chapter_id: str
    title: str
    photo_ids: List[str] = Field(default_factory=list)
    time_range: str = ""
    emotion: str = "温馨"
    key_moment: bool = False
    summary: str = ""


class SceneInfo(BaseModel):
    """场景/分镜信息"""
    scene_id: str
    photo_id: str
    duration: int = 10
    shot_description: str = ""
    voiceover: str = ""
    emotion: str = "温馨"
    bgm: str = "轻柔钢琴"
    transition: str = "淡入淡出"
    dialogues: List[Dict[str, str]] = Field(default_factory=list)


class ProjectDetail(BaseModel):
    """项目详情"""
    project_id: str
    title: str
    style: str = "温馨感人"
    status: str = "draft"
    photos: List[PhotoInfo] = Field(default_factory=list)
    characters: List[CharacterInfo] = Field(default_factory=list)
    story_outline: Optional[StoryOutline] = None
    chapters: List[ChapterInfo] = Field(default_factory=list)
    scenes: List[SceneInfo] = Field(default_factory=list)
    video_url: Optional[str] = None
    created_at: str = ""
    updated_at: str = ""


class ProjectListItem(BaseModel):
    """项目列表项"""
    project_id: str
    title: str
    photo_count: int = 0
    status: str = "draft"
    video_url: Optional[str] = None
    created_at: str = ""


# ==================== 人物与声音 ====================

class CharacterBranchInfo(BaseModel):
    """人物年龄段分支"""
    id: str
    label: str
    photo_ids: List[str] = Field(default_factory=list)
    description: str = ""


class CreateCharacterRequest(BaseModel):
    """创建人物请求"""
    name: str = Field(..., min_length=1, max_length=50, description="人物名称")
    description: str = Field(default="", description="人物描述")
    relationships: List[str] = Field(default_factory=list, description="人物关系")
    consistent_traits: List[str] = Field(default_factory=list, description="恒定特征")
    photo_ids: List[str] = Field(default_factory=list, description="关联照片ID")
    branches: List[CharacterBranchInfo] = Field(default_factory=list, description="年龄段分支")


# ==================== 生成相关 ====================

class GenerateRequest(BaseModel):
    """开始生成请求"""
    style: Optional[str] = None  # 改为字符串类型，如 "warm_family"
    background_music_url: Optional[str] = None
    user_requirements: Optional[str] = None  # 用户自定义生成要求
    duration: Optional[int] = 60


class TaskStatus(BaseModel):
    """任务状态"""
    task_id: str
    status: str = "pending"
    progress: float = 0.0
    current_step: str = ""
    story_outline: Optional[StoryOutline] = None
    video_url: Optional[str] = None
    error_message: Optional[str] = None


# ==================== 分享相关 ====================

class ShareInfo(BaseModel):
    """分享信息"""
    share_id: str
    share_url: str
    qrcode_url: Optional[str] = None
