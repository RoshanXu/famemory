# -*- coding: utf-8 -*-
"""
家庭回忆应用 - 故事创作引擎
============================

整合照片分析、故事生成、视频生成、语音合成的完整流程
"""

import asyncio
import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime

# 导入客户端
from ..clients import (
    MiniMaxSpeechClient,
    VoiceManager,
    DeepSeekStoryClient,
    StoryEngine,
    DoubaoSeedanceClient,
    NarrativeStyle,
    Photo,
    Character,
    Scene,
    StoryScript
)


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class GenerationTask:
    """生成任务"""
    task_id: str
    user_id: str
    status: TaskStatus = TaskStatus.PENDING
    progress: float = 0.0  # 0.0 - 1.0
    current_step: str = ""
    story_script: Optional[StoryScript] = None
    video_urls: List[str] = field(default_factory=list)
    final_video_url: Optional[str] = None
    error_message: Optional[str] = None
    created_at: str = ""
    updated_at: str = ""
    
    def to_dict(self) -> Dict:
        return {
            "task_id": self.task_id,
            "status": self.status.value,
            "progress": self.progress,
            "current_step": self.current_step,
            "video_urls": self.video_urls,
            "final_video_url": self.final_video_url,
            "error_message": self.error_message
        }


@dataclass
class PhotoWithAnalysis:
    """照片及AI分析结果"""
    photo_id: str
    url: str
    local_path: Optional[str] = None
    
    # 用户输入
    text_description: str = ""
    voice_description_url: Optional[str] = None
    voice_text: Optional[str] = None  # 语音转文字结果
    
    # AI分析结果
    detected_characters: List[Dict] = field(default_factory=list)
    detected_year: Optional[int] = None
    detected_location: Optional[str] = None
    detected_emotion: Optional[str] = None
    scene_description: Optional[str] = None  # 场景描述


@dataclass
class FamilyMemoryProject:
    """家庭回忆项目"""
    project_id: str
    user_id: str
    title: str
    photos: List[PhotoWithAnalysis] = field(default_factory=list)
    characters: List[Character] = field(default_factory=list)
    voice_profiles: Dict[str, str] = field(default_factory=dict)  # character_id -> voice_id
    style: NarrativeStyle = NarrativeStyle.WARM
    background_music_url: Optional[str] = None
    
    # 生成结果
    current_task: Optional[GenerationTask] = None


class FamilyMemoryEngine:
    """
    家庭回忆应用 - 故事创作引擎
    
    完整流程：
    1. 上传照片 + 文字/语音说明
    2. 语音识别（语音→文字）
    3. 照片分析（识别人物、场景、情感）
    4. 故事生成（DeepSeek）
    5. 视频生成（豆包Seedance）
    6. 语音合成（MiniMax TTS）
    7. 视频剪辑拼接
    """
    
    def __init__(
        self,
        minimax_client: MiniMaxSpeechClient,
        deepseek_client: DeepSeekStoryClient,
        seedance_client: DoubaoSeedanceClient
    ):
        self.minimax = minimax_client
        self.deepseek = deepseek_client
        self.seedance = seedance_client
        
        # 声音管理器
        self.voice_manager = VoiceManager(minimax_client)
        
        # 故事引擎
        self.story_engine = StoryEngine(deepseek_client)
        
        # 项目存储（实际应该用数据库）
        self.projects: Dict[str, FamilyMemoryProject] = {}
        self.tasks: Dict[str, GenerationTask] = {}
    
    # ==================== 步骤1: 上传和处理照片 ====================
    
    async def process_upload(
        self,
        user_id: str,
        title: str,
        photos_data: List[Dict]
    ) -> str:
        """
        处理上传的照片
        
        Args:
            user_id: 用户ID
            title: 项目标题
            photos_data: 照片数据列表
            
        Returns:
            project_id: 项目ID
        """
        project_id = f"proj_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        # 创建项目
        project = FamilyMemoryProject(
            project_id=project_id,
            user_id=user_id,
            title=title
        )
        
        # 处理每张照片
        for i, photo_data in enumerate(photos_data):
            photo_id = f"p{i+1:02d}"
            
            photo = PhotoWithAnalysis(
                photo_id=photo_id,
                url=photo_data.get("url", ""),
                local_path=photo_data.get("local_path"),
                text_description=photo_data.get("description", "")
            )
            
            # 如果有语音说明，进行语音识别
            if photo_data.get("voice_url"):
                photo.voice_description_url = photo_data["voice_url"]
                # 实际应该下载音频后识别
                # asr_result = await self.minimax.speech_to_text(audio_url=photo.voice_description_url)
                # photo.voice_text = asr_result.text
            
            project.photos.append(photo)
        
        self.projects[project_id] = project
        return project_id
    
    # ==================== 步骤2: 语音识别 ====================
    
    async def recognize_voice_descriptions(self, project_id: str) -> Dict[str, str]:
        """
        识别所有照片的语音说明
        
        Returns:
            Dict[photo_id, recognized_text]
        """
        project = self.projects.get(project_id)
        if not project:
            raise ValueError(f"项目 {project_id} 不存在")
        
        results = {}
        
        for photo in project.photos:
            if photo.voice_description_url:
                try:
                    asr_result = await self.minimax.speech_to_text(
                        audio_url=photo.voice_description_url
                    )
                    photo.voice_text = asr_result.text
                    results[photo.photo_id] = asr_result.text
                    print(f"  [{photo.photo_id}] 语音识别: {asr_result.text[:50]}...")
                except Exception as e:
                    print(f"  [{photo.photo_id}] 语音识别失败: {e}")
                    results[photo.photo_id] = ""
        
        return results
    
    # ==================== 步骤3: 创建声音档案 ====================
    
    async def create_voice_profile(
        self,
        project_id: str,
        character_id: str,
        character_name: str,
        audio_sample_path: Optional[str] = None,
        audio_sample_url: Optional[str] = None
    ) -> str:
        """
        为人物创建声音档案
        
        Returns:
            voice_id
        """
        profile = await self.voice_manager.create_voice_profile(
            character_id=character_id,
            character_name=character_name,
            audio_file_path=audio_sample_path,
            audio_url=audio_sample_url
        )
        
        project = self.projects.get(project_id)
        if project:
            project.voice_profiles[character_id] = profile.voice_id
        
        return profile.voice_id
    
    # ==================== 步骤4: 生成故事 ====================
    
    async def generate_story(
        self,
        project_id: str,
        style: NarrativeStyle = NarrativeStyle.WARM
    ) -> StoryScript:
        """
        生成故事脚本
        
        Args:
            project_id: 项目ID
            style: 叙事风格
            
        Returns:
            StoryScript: 故事脚本
        """
        project = self.projects.get(project_id)
        if not project:
            raise ValueError(f"项目 {project_id} 不存在")
        
        # 转换为故事引擎需要的格式
        photos = []
        for p in project.photos:
            # 合并文字和语音描述
            description = p.text_description
            if p.voice_text:
                description = f"{description} {p.voice_text}" if description else p.voice_text
            
            photos.append(Photo(
                photo_id=p.photo_id,
                url=p.url,
                description=description.strip(),
                year=p.detected_year,
                characters=[c.get("name") for c in p.detected_characters],
                emotion_tag=p.detected_emotion
            ))
        
        # 生成故事
        script = await self.story_engine.create_story(
            photos=photos,
            characters=project.characters,
            style=style
        )
        
        # 保存结果
        project.story_script = script
        project.style = style
        
        return script
    
    # ==================== 步骤5: 生成视频 ====================
    
    async def generate_videos(
        self,
        project_id: str,
        on_progress: Optional[callable] = None
    ) -> List[str]:
        """
        为每个场景生成视频
        
        Args:
            project_id: 项目ID
            on_progress: 进度回调函数
            
        Returns:
            video_urls: 视频URL列表
        """
        project = self.projects.get(project_id)
        if not project or not project.story_script:
            raise ValueError(f"项目 {project_id} 不存在或未生成故事")
        
        video_urls = []
        scenes = project.story_script.scenes
        total = len(scenes)
        
        # 获取照片URL映射
        photo_map = {p.photo_id: p for p in project.photos}
        
        for i, scene in enumerate(scenes):
            progress = (i + 1) / total
            
            if on_progress:
                on_progress(progress, f"正在生成第 {i+1}/{total} 个场景...")
            
            try:
                # 构建Prompt
                prompt = self._build_video_prompt(scene, project)
                
                # 获取照片URL
                photo = photo_map.get(scene.photo_id)
                photo_url = photo.url if photo else ""
                
                if not photo_url:
                    print(f"  警告: 照片 {scene.photo_id} 没有URL")
                    continue
                
                # 调用Seedance生成视频
                task_id = await self.seedance.generate_video(
                    prompt=prompt,
                    first_frame_image=photo_url,
                    ratio="16:9",
                    duration=scene.duration,
                    generate_audio=False  # 我们自己合成音频
                )
                
                # 等待完成
                result = await self.seedance.wait_for_completion(task_id, max_wait=180)
                
                video_url = result.get("output", {}).get("video_url", "")
                if video_url:
                    video_urls.append(video_url)
                    print(f"  [场景{i+1}] 视频生成完成: {video_url[:50]}...")
                else:
                    print(f"  [场景{i+1}] 视频生成失败: 未获取到URL")
                    
            except Exception as e:
                print(f"  [场景{i+1}] 视频生成失败: {e}")
        
        project.current_task.video_urls = video_urls
        return video_urls
    
    def _build_video_prompt(self, scene: Scene, project: FamilyMemoryProject) -> str:
        """构建视频生成Prompt"""
        prompt_parts = []
        
        # 镜头描述
        if scene.shot_description:
            prompt_parts.append(f"镜头: {scene.shot_description}")
        
        # 情感基调
        prompt_parts.append(f"情感: {scene.emotion}")
        
        # 旁白内容（用于理解场景）
        if scene.voiceover:
            prompt_parts.append(f"旁白: {scene.voiceover}")
        
        # 对话内容
        if scene.dialogues:
            dialogue_text = " ".join([d.get("text", "") for d in scene.dialogues])
            prompt_parts.append(f"对话: {dialogue_text}")
        
        # 人物一致性提示
        if project.characters:
            char_names = [c.name for c in project.characters]
            prompt_parts.append(f"人物: {', '.join(char_names)}")
        
        # 拼接为完整Prompt
        prompt = "；".join(prompt_parts)
        
        # 限制Prompt长度
        if len(prompt) > 500:
            prompt = prompt[:497] + "..."
        
        return prompt
    
    # ==================== 步骤6: 生成旁白音频 ====================
    
    async def generate_narrations(
        self,
        project_id: str,
        output_dir: str = "./output/narrations"
    ) -> Dict[str, str]:
        """
        为每个场景生成旁白音频
        
        Returns:
            Dict[scene_id, audio_path]
        """
        project = self.projects.get(project_id)
        if not project or not project.story_script:
            raise ValueError(f"项目 {project_id} 不存在或未生成故事")
        
        narration_urls = {}
        
        for scene in project.story_script.scenes:
            try:
                # 确定使用的声音
                voice_id = None
                # 如果场景涉及特定人物，使用对应声音
                # 暂时使用默认设置
                
                # 生成旁白
                result = await self.minimax.text_to_speech(
                    text=scene.voiceover,
                    voice_id=voice_id,
                    emotion=scene.emotion,
                    speed=0.9,
                    output_path=f"{output_dir}/{scene.scene_id}.mp3"
                )
                
                narration_urls[scene.scene_id] = f"{output_dir}/{scene.scene_id}.mp3"
                print(f"  [{scene.scene_id}] 旁白生成: {result.duration}秒")
                
            except Exception as e:
                print(f"  [{scene.scene_id}] 旁白生成失败: {e}")
        
        return narration_urls
    
    # ==================== 完整流程 ====================
    
    async def create_memory_video(
        self,
        project_id: str,
        on_progress: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        完整的回忆视频创建流程
        
        Args:
            project_id: 项目ID
            on_progress: 进度回调 (progress: float, step: str)
            
        Returns:
            结果字典
        """
        # 创建任务
        task = GenerationTask(
            task_id=f"task_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            user_id=self.projects[project_id].user_id,
            status=TaskStatus.PROCESSING,
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat()
        )
        self.tasks[task.task_id] = task
        self.projects[project_id].current_task = task
        
        try:
            # Step 1: 语音识别
            task.current_step = "语音识别中..."
            task.progress = 0.1
            if on_progress:
                on_progress(0.1, task.current_step)
            
            await self.recognize_voice_descriptions(project_id)
            
            # Step 2: 生成故事
            task.current_step = "生成故事脚本..."
            task.progress = 0.2
            if on_progress:
                on_progress(0.2, task.current_step)
            
            script = await self.generate_story(project_id)
            task.story_script = script
            
            # Step 3: 生成视频
            task.current_step = "生成视频..."
            task.progress = 0.3
            
            def video_progress(prog, step):
                # 视频进度从0.3到0.8
                task.progress = 0.3 + prog * 0.5
                task.current_step = f"生成视频 - {step}"
                if on_progress:
                    on_progress(task.progress, task.current_step)
            
            video_urls = await self.generate_videos(project_id, on_progress=video_progress)
            
            # Step 4: 生成旁白
            task.current_step = "生成旁白..."
            task.progress = 0.85
            if on_progress:
                on_progress(0.85, task.current_step)
            
            narration_urls = await self.generate_narrations(project_id)
            
            # Step 5: 视频剪辑拼接（这里简化，实际需要调用FFmpeg）
            task.current_step = "合成最终视频..."
            task.progress = 0.95
            if on_progress:
                on_progress(0.95, task.current_step)
            
            # 模拟最终视频（实际应该返回拼接后的视频）
            final_video_url = video_urls[0] if video_urls else None
            
            # 完成
            task.status = TaskStatus.COMPLETED
            task.progress = 1.0
            task.current_step = "完成"
            task.final_video_url = final_video_url
            task.updated_at = datetime.now().isoformat()
            
            if on_progress:
                on_progress(1.0, "完成")
            
            return {
                "success": True,
                "task_id": task.task_id,
                "video_urls": video_urls,
                "final_video_url": final_video_url,
                "story": self.story_engine.to_dict(script),
                "narrations": narration_urls
            }
            
        except Exception as e:
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            task.updated_at = datetime.now().isoformat()
            
            return {
                "success": False,
                "task_id": task.task_id,
                "error": str(e)
            }
    
    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """获取任务状态"""
        task = self.tasks.get(task_id)
        return task.to_dict() if task else None
    
    def get_project(self, project_id: str) -> Optional[FamilyMemoryProject]:
        """获取项目"""
        return self.projects.get(project_id)


# ==================== 使用示例 ====================

async def main():
    """使用示例"""
    
    # 初始化引擎
    engine = FamilyMemoryEngine(
        minimax_client=MiniMaxSpeechClient(
            api_key="your-minimax-key",
            group_id="your-group-id"
        ),
        deepseek_client=DeepSeekStoryClient(
            api_key="your-deepseek-key"
        ),
        seedance_client=DoubaoSeedanceClient(
            api_key="your-ark-key"
        )
    )
    
    # 1. 上传照片
    project_id = await engine.process_upload(
        user_id="user_001",
        title="小明成长记录",
        photos_data=[
            {"url": "https://example.com/photo1.jpg", "description": "5岁生日"},
            {"url": "https://example.com/photo2.jpg", "description": "小学入学"},
            {"url": "https://example.com/photo3.jpg", "description": "高中毕业"}
        ]
    )
    print(f"项目创建: {project_id}")
    
    # 2. 语音识别
    await engine.recognize_voice_descriptions(project_id)
    
    # 3. 生成故事
    script = await engine.generate_story(project_id)
    print(f"故事生成: {script.outline.title}")
    
    # 4. 完整流程
    def on_progress(progress, step):
        print(f"[{progress*100:.0f}%] {step}")
    
    result = await engine.create_memory_video(project_id, on_progress=on_progress)
    
    if result["success"]:
        print(f"\n成功！最终视频: {result['final_video_url']}")
    else:
        print(f"\n失败: {result['error']}")


if __name__ == "__main__":
    asyncio.run(main())
