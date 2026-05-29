# -*- coding: utf-8 -*-
"""
DeepSeek 故事生成客户端
========================

基于DeepSeek 4.0 Pro的故事生成、对话生成模块
"""

import httpx
import json
import asyncio
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from enum import Enum


class NarrativeStyle(Enum):
    """叙事风格"""
    WARM = "温馨感人"
    JOYFUL = "轻松欢快"
    NOSTALGIC = "深沉怀旧"


class NarrativeStructure(Enum):
    """叙事结构"""
    LINEAR = "线性叙事"
    REVERSE = "倒叙叙事"
    THEMATIC = "主题叙事"


@dataclass
class Photo:
    """照片数据结构"""
    photo_id: str
    url: str
    description: str = ""           # A: 用户填写的照片描述
    story_text: str = ""            # B: 背后的故事
    ai_description: str = ""        # C: AI识别的照片内容
    voice_description_url: Optional[str] = None
    timestamp: Optional[str] = None
    year: Optional[int] = None
    characters: List[str] = field(default_factory=list)
    location: Optional[str] = None
    emotion_tag: Optional[str] = None


@dataclass
class Character:
    """人物数据结构"""
    character_id: str
    name: str
    relationships: List[str] = field(default_factory=list)  # 与其他人物的关系
    consistent_traits: List[str] = field(default_factory=list)  # 恒定特征
    evolution_notes: str = ""  # 变化说明


@dataclass
class Chapter:
    """章节结构"""
    chapter_id: str
    title: str
    photo_ids: List[str]
    time_range: str = ""
    emotion: str = "温馨"
    key_moment: bool = False
    summary: str = ""
    narration: str = ""


@dataclass
class Scene:
    """场景/分镜结构"""
    scene_id: str
    photo_id: str
    duration: int = 10
    shot_description: str = ""
    voiceover: str = ""
    emotion: str = "温馨"
    bgm: str = "轻柔钢琴"
    transition: str = "淡入淡出"
    dialogues: List[Dict] = field(default_factory=list)


@dataclass
class StoryOutline:
    """故事大纲"""
    title: str
    theme: str
    structure: str
    emotion_arc: List[str]
    chapters: List[Chapter]
    characters: List[Character] = field(default_factory=list)
    estimated_duration: int = 0


@dataclass
class StoryScript:
    """完整故事脚本"""
    outline: StoryOutline
    scenes: List[Scene]
    total_duration: int
    bgm_suggestions: List[str] = field(default_factory=list)


class DeepSeekStoryClient:
    """DeepSeek故事生成客户端"""
    
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.deepseek.com/v1"
    ):
        """
        初始化客户端
        
        Args:
            api_key: API Key
            base_url: API基础地址
        """
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.chat_endpoint = f"{self.base_url}/chat/completions"
    
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: str = "deepseek-chat",
        temperature: float = 0.7,
        max_tokens: int = 8192
    ) -> str:
        """
        通用的Chat API调用
        
        Args:
            messages: 消息列表
            model: 模型名称
            temperature: 温度参数
            max_tokens: 最大token数
            
        Returns:
            str: 生成的文本
        """
        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.chat_endpoint,
                json=payload,
                headers=self._get_headers(),
                timeout=120
            )
            response.raise_for_status()
            result = response.json()
            
            return result["choices"][0]["message"]["content"]
    
    async def generate_story_outline(
        self,
        photos: List[Photo],
        characters: List[Character],
        style: NarrativeStyle = NarrativeStyle.WARM,
        max_chapters: int = 5
    ) -> StoryOutline:
        """
        生成故事大纲
        
        Args:
            photos: 照片列表
            characters: 人物列表
            style: 叙事风格
            max_chapters: 最大章节数
            
        Returns:
            StoryOutline: 故事大纲
        """
        # 构建Prompt
        prompt = self._build_outline_prompt(photos, characters, style, max_chapters)
        
        messages = [
            {"role": "system", "content": self._get_outline_system_prompt()},
            {"role": "user", "content": prompt}
        ]
        
        response = await self.chat(messages)
        
        # 解析JSON响应
        try:
            data = json.loads(response)
            return self._parse_outline(data)
        except json.JSONDecodeError:
            # 如果不是JSON，尝试提取JSON部分
            json_start = response.find("{")
            json_end = response.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                data = json.loads(response[json_start:json_end])
                return self._parse_outline(data)
            raise ValueError(f"无法解析故事大纲响应: {response[:200]}...")
    
    def _get_outline_system_prompt(self) -> str:
        """获取故事大纲系统提示"""
        return """你是一位资深纪录片编剧，擅长将零散的照片素材编织成动人的家庭故事。

你的任务是：
1. 分析照片的时间线索，识别人生阶段
2. 分析人物关系，识别情感主线
3. 设计情感起伏曲线
4. 选取2-4个关键节点作为章节高潮
5. 确定最优叙事结构（线性/倒叙/主题式）

输出要求：
- 故事要有情感共鸣打动人
- 尊重时间顺序，体现成长脉络
- 结尾要有升华，留下回味
- 每个章节至少包含一个情感高点

请以JSON格式输出故事大纲。"""
    
    def _build_outline_prompt(
        self,
        photos: List[Photo],
        characters: List[Character],
        style: NarrativeStyle,
        max_chapters: int
    ) -> str:
        """构建故事大纲Prompt"""
        # 构建照片信息（包含 A+B+C）
        photo_info = []
        for p in photos:
            parts = []
            if p.description:
                parts.append(f"用户描述：{p.description}")
            if p.story_text:
                parts.append(f"背后故事：{p.story_text}")
            if p.ai_description:
                parts.append(f"AI识别：{p.ai_description}")
            
            info = f"- 照片{p.photo_id}: " + "；".join(parts) if parts else f"- 照片{p.photo_id}: （无描述）"
            if p.year:
                info += f" (时间: {p.year}年)"
            if p.characters:
                info += f" (人物: {', '.join(p.characters)})"
            if p.emotion_tag:
                info += f" (情感: {p.emotion_tag})"
            photo_info.append(info)
        
        # 构建人物信息
        char_info = []
        for c in characters:
            info = f"- {c.name}: {', '.join(c.relationships)}"
            if c.consistent_traits:
                info += f" | 特征: {', '.join(c.consistent_traits)}"
            char_info.append(info)
        
        prompt = f"""请根据以下照片和人物信息，创作一个{style.value}的故事大纲。

【照片信息】（包含用户描述和背后故事）
{chr(10).join(photo_info)}

【人物信息】
{chr(10).join(char_info)}

【叙事风格】{style.value}
【最大章节数】{max_chapters}

【重要要求】
1. 故事标题(title)必须根据用户填写的照片描述和背后故事来总结提炼
2. 核心主题(theme)要体现用户描述中的情感内涵和故事背景
3. 不要脱离用户提供的背景信息凭空想象

请以JSON格式输出故事大纲，格式如下：
{{
    "title": "故事标题（10字以内，基于用户描述和故事总结）",
    "theme": "核心主题（一句话，体现用户描述的情感内涵）",
    "structure": "线性叙事/倒叙叙事/主题叙事",
    "emotion_arc": ["情感1", "情感2", ...],
    "chapters": [
        {{
            "chapter_id": "C01",
            "title": "章节标题",
            "photo_ids": ["p1", "p2"],
            "time_range": "1995-1998",
            "emotion": "情感基调",
            "key_moment": true/false,
            "summary": "章节内容摘要"
        }}
    ]
}}"""
        
        return prompt
    
    def _parse_outline(self, data: Dict) -> StoryOutline:
        """解析故事大纲"""
        chapters = []
        for c in data.get("chapters", []):
            chapters.append(Chapter(
                chapter_id=c.get("chapter_id", ""),
                title=c.get("title", ""),
                photo_ids=c.get("photo_ids", []),
                time_range=c.get("time_range", ""),
                emotion=c.get("emotion", "温馨"),
                key_moment=c.get("key_moment", False),
                summary=c.get("summary", "")
            ))
        
        return StoryOutline(
            title=data.get("title", "未命名"),
            theme=data.get("theme", ""),
            structure=data.get("structure", "线性叙事"),
            emotion_arc=data.get("emotion_arc", []),
            chapters=chapters
        )
    
    async def generate_storyboard(
        self,
        story_outline: StoryOutline,
        photos: Dict[str, Photo],
        characters: List[Character],
        style: NarrativeStyle = NarrativeStyle.WARM,
        project_id: str = None,
        task_logger = None
    ) -> List[Scene]:
        """
        生成分镜脚本：先编故事主线，再切分成10-15秒片段
        
        Args:
            story_outline: 故事大纲
            photos: 照片字典 {photo_id: Photo}
            characters: 人物列表
            style: 叙事风格
            project_id: 项目ID（用于日志记录）
            task_logger: 任务日志记录器
            
        Returns:
            List[Scene]: 分镜列表
        """
        # 第一步：生成完整的故事主线
        story_mainline = await self._generate_story_mainline(
            story_outline, photos, characters, style, project_id, task_logger
        )
        
        # 第二步：将故事主线切分成10-15秒的片段
        scenes = await self._split_into_scenes(
            story_mainline, photos, style, project_id, task_logger
        )
        
        return scenes
    
    async def _generate_story_mainline(
        self,
        outline: StoryOutline,
        photos: Dict[str, Photo],
        characters: List[Character],
        style: NarrativeStyle,
        project_id: str = None,
        task_logger = None
    ) -> str:
        """生成故事主线（完整的叙述文本），必须基于照片内容"""
        import time
        
        # 按时间顺序排序照片
        sorted_photos = sorted(photos.items(), key=lambda x: x[1].year or 0)
        
        # 构建照片信息（按时间顺序）- 包含 A+B+C
        photo_info = []
        photo_data_for_log = []
        for pid, p in sorted_photos:
            # A: 用户描述, B: 背后故事, C: AI识别
            parts = []
            if p.description:
                parts.append(f"【用户描述】{p.description}")
            if p.story_text:
                parts.append(f"【背后故事】{p.story_text}")
            if p.ai_description:
                parts.append(f"【AI识别】{p.ai_description}")
            
            if not parts:
                parts.append("（无描述）")
            
            info = f"- {pid}:\n  " + "\n  ".join(parts)
            if p.year:
                info += f"\n  （{p.year}年）"
            if p.characters:
                info += f"\n  [人物: {', '.join(p.characters)}]"
            photo_info.append(info)
            photo_data_for_log.append({
                "id": pid,
                "user_description": p.description,      # A
                "story_text": p.story_text,             # B
                "ai_description": p.ai_description,     # C
                "year": p.year,
                "characters": p.characters
            })
        
        # 构建人物信息
        char_info = []
        char_data_for_log = []
        for c in characters:
            info = f"- {c.name}"
            if c.relationships:
                info += f" ({', '.join(c.relationships)})"
            if c.consistent_traits:
                info += f" | 特征: {', '.join(c.consistent_traits)}"
            char_info.append(info)
            char_data_for_log.append({
                "name": c.name,
                "relationships": c.relationships,
                "traits": c.consistent_traits
            })
        
        prompt = f"""请根据以下照片和人物信息，创作一个完整的家庭故事叙述文本。

【故事标题】{outline.title}
【故事主题】{outline.theme}
【叙事风格】{style.value}

【照片清单】（按时间顺序，故事必须基于这些照片）
{chr(10).join(photo_info)}

【人物信息】
{chr(10).join(char_info)}

【严格要求】
1. 故事必须基于上述照片的具体内容，不能脱离照片瞎编
2. 每张照片的内容都要在故事中有体现
3. 提到人物时要使用照片中出现的具体场景和动作
4. 用第一人称或第三人称叙述，口语化、有情感
5. 故事要有起承转合，情感有起伏
6. 总字数控制在300-500字
7. 不要分章节，写成连贯的叙述

【示例】
如果照片是"爸爸在厨房做饭"，故事应该写：
"记得小时候，爸爸总是在厨房里忙碌，为我们准备可口的饭菜..."
而不是泛泛地说"爸爸很爱我"。

请直接输出故事文本，不要JSON格式。"""

        messages = [
            {"role": "system", "content": "你是一位资深家庭纪录片编剧。你的任务是严格按照照片内容创作故事，每个情节都必须能在照片中找到对应，不能脱离照片凭空想象。"},
            {"role": "user", "content": prompt}
        ]
        
        start_time = int(time.time() * 1000)
        response = await self.chat(messages, max_tokens=2000)
        duration = int(time.time() * 1000) - start_time
        
        # 记录日志
        if project_id and task_logger:
            task_logger.log_step(
                project_id=project_id,
                step="story_generation_mainline",
                model="deepseek-4.0-pro",
                input_content={
                    "story_title": outline.title,
                    "story_theme": outline.theme,
                    "style": style.value,
                    "photos": photo_data_for_log,
                    "characters": char_data_for_log,
                    "prompt": prompt
                },
                output_content={
                    "story_mainline": response
                },
                duration_ms=duration
            )
        
        return response
    
    async def _split_into_scenes(
        self,
        story_mainline: str,
        photos: Dict[str, Photo],
        style: NarrativeStyle,
        project_id: str = None,
        task_logger = None
    ) -> List[Scene]:
        """将故事主线切分成多个视频片段，每个片段对应一张照片（一张照片可对应多个场景）"""
        import time
        
        # 构建照片列表（带 A+B+C 详细描述）
        photo_list = []
        photo_data_for_log = []
        for pid, p in photos.items():
            parts = []
            if p.description:
                parts.append(f"【用户描述】{p.description}")
            if p.story_text:
                parts.append(f"【背后故事】{p.story_text}")
            if p.ai_description:
                parts.append(f"【AI识别】{p.ai_description}")
            
            if not parts:
                parts.append("（无描述）")
            
            info = f"{pid}:\n  " + "\n  ".join(parts)
            if p.year:
                info += f"\n  （{p.year}年）"
            if p.characters:
                info += f"\n  [人物: {', '.join(p.characters)}]"
            photo_list.append(info)
            photo_data_for_log.append({
                "id": pid,
                "user_description": p.description,
                "story_text": p.story_text,
                "ai_description": p.ai_description,
                "year": p.year,
                "characters": p.characters
            })
        
        # 计算期望的场景数量：每张照片至少3个场景，最多5个
        min_scenes = len(photos) * 3
        max_scenes = len(photos) * 5
        
        prompt = f"""请将以下故事主线切分成多个视频片段（场景）。

【故事主线】
{story_mainline}

【可用照片清单】
{chr(10).join(photo_list)}

【严格要求 - 必须遵守】
1. 【数量要求】必须生成 {min_scenes}-{max_scenes} 个视频片段，不能少于{min_scenes}个
2. 【照片复用】同一张照片可以被多个片段引用，每个片段用不同的镜头角度描述
3. 【旁白分配】将故事主线拆分成{min_scenes}-{max_scenes}段，每段作为对应片段的旁白
4. 【时间分配】每个片段时长5-8秒（旁白约20-40字）
5. 【镜头变化】每个片段的 shot_description 必须不同（特写、中景、全景、推拉摇移等）
6. 【故事连贯】片段按故事发展顺序排列，整体构成完整叙事
7. 【情感匹配】每个片段的 emotion 和 bgm 要与该段旁白情感匹配
8. 【分镜提示词】每个场景的 shot_description 必须包含：
   - 镜头运动：推、拉、摇、移、跟、固定等
   - 画面构图：景别（远/全/中/近/特）、人物位置、视线方向
   - 光影氛围：自然光/暖光/冷光/逆光/侧光等
   - 人物动作：具体的手势、表情、姿态变化
   - 情绪节奏：紧张/舒缓/高潮/平缓等

【输出格式】
必须返回包含 {min_scenes}-{max_scenes} 个场景的JSON数组，格式如下：
[
    {{
        "scene_id": "S01",
        "photo_id": "p01",
        "duration": 6,
        "shot_description": "【镜头】全景固定镜头，从会议厅后方缓缓推向木质发言台。【构图】两人并肩站立于画面中央偏下，男子抬手比划，女子持手机看向麦克风。【光影】暖黄色侧光从左上方照射，在木质桌面上投下柔和光影。【动作】男子双手缓缓抬起做表达手势，女子低头查看手机后抬头，氛围正式而温暖。【情绪节奏】开场铺垫，紧张中带着期待。",
        "voiceover": "18岁那年深秋的下午，我和她并肩站在辩论赛场上",
        "emotion": "紧张又温暖",
        "bgm": "轻柔钢琴",
        "transition": "淡入"
    }},
    {{
        "scene_id": "S02", 
        "photo_id": "p01",
        "duration": 7,
        "shot_description": "【镜头】中景跟拍镜头，缓慢从左侧移动至两人中间。【构图】聚焦两人上半身，女子侧脸占画面右侧三分之一，男子双手位于画面左侧。【光影】阳光从窗户斜射入，在女子发丝上形成金色轮廓光。【动作】女子突然抬头，目光炯炯有神；男子侧头看向她，表情专注。【情绪节奏】情绪升温，默契配合的高光时刻。",
        "voiceover": "阳光透过木质窗棂洒进来，在深红色的地板上投下斑驳的光影",
        "emotion": "温馨",
        "bgm": "轻柔钢琴",
        "transition": "叠化"
    }}
    // ... 继续生成更多场景，确保总数在 {min_scenes}-{max_scenes} 之间
]"""

        messages = [
            {"role": "system", "content": "你是一位专业的视频分镜师。你的任务是确保每个视频片段的旁白都严格对应其照片的具体内容，不能脱离照片瞎编。"},
            {"role": "user", "content": prompt}
        ]
        
        start_time = int(time.time() * 1000)
        response = await self.chat(messages, max_tokens=3000)
        duration = int(time.time() * 1000) - start_time
        
        # 解析响应
        try:
            data = json.loads(response)
            scenes = self._parse_storyboard(data)
            
            # 验证：确保每个scene的photo_id都在photos中
            valid_scenes = []
            for scene in scenes:
                if scene.photo_id in photos:
                    valid_scenes.append(scene)
                else:
                    print(f"[WARN] 忽略无效的scene，photo_id={scene.photo_id}不存在")
            
            # 记录日志
            if project_id and task_logger:
                scenes_for_log = []
                for s in valid_scenes:
                    scenes_for_log.append({
                        "scene_id": s.scene_id,
                        "photo_id": s.photo_id,
                        "duration": s.duration,
                        "voiceover": s.voiceover,
                        "emotion": s.emotion
                    })
                task_logger.log_step(
                    project_id=project_id,
                    step="story_generation_scenes",
                    model="deepseek-4.0-pro",
                    input_content={
                        "story_mainline": story_mainline[:500] + "..." if len(story_mainline) > 500 else story_mainline,
                        "photos": photo_data_for_log,
                        "prompt": prompt
                    },
                    output_content={
                        "scenes": scenes_for_log,
                        "raw_response": response[:1000] + "..." if len(response) > 1000 else response
                    },
                    duration_ms=duration
                )
            
            return valid_scenes
        except json.JSONDecodeError:
            json_start = response.find("[")
            json_end = response.rfind("]") + 1
            if json_start >= 0 and json_end > json_start:
                data = json.loads(response[json_start:json_end])
                scenes = self._parse_storyboard(data)
                valid_scenes = [s for s in scenes if s.photo_id in photos]
                return valid_scenes
            raise ValueError(f"无法解析分镜脚本响应")
    
    def _parse_storyboard(self, data: List) -> List[Scene]:
        """解析分镜脚本"""
        scenes = []
        for s in data:
            scenes.append(Scene(
                scene_id=s.get("scene_id", ""),
                photo_id=s.get("photo_id", ""),
                duration=s.get("duration", 10),
                shot_description=s.get("shot_description", ""),
                voiceover=s.get("voiceover", ""),
                emotion=s.get("emotion", "温馨"),
                bgm=s.get("bgm", "轻柔钢琴"),
                transition=s.get("transition", "淡入淡出")
            ))
        return scenes
    
    async def generate_dialogue(
        self,
        scene: Scene,
        characters: List[Character],
        photo_context: Photo
    ) -> List[Dict]:
        """
        为场景生成对话
        
        Args:
            scene: 场景信息
            characters: 涉及的人物
            photo_context: 照片上下文
            
        Returns:
            List[Dict]: 对话列表
        """
        # 构建人物关系
        char_info = []
        for c in characters:
            info = f"- {c.name}: "
            if c.relationships:
                info += f"与{', '.join(c.relationships)}的关系"
            char_info.append(info)
        
        prompt = f"""请为以下场景设计一段2-3轮的亲人对话：

【场景信息】
- 照片描述：{photo_context.description}
- 时间：{photo_context.year or '未知'}年
- 涉及人物：{', '.join([c.name for c in characters])}
- 情感基调：{scene.emotion}

【人物关系】
{chr(10).join(char_info)}

【已有旁白】
{scene.voiceover}

请设计对话，要求：
1. 符合人物身份和关系
2. 自然融入场景和情感
3. 每句控制在15字以内
4. 体现人物之间的情感连接

输出格式（JSON数组）：
[
    {{
        "speaker": "人物名",
        "text": "对话内容",
        "emotion": "情感"
    }}
]"""
        
        messages = [
            {"role": "system", "content": "你是一个家庭纪录片编剧，擅长设计自然的亲人对话。"},
            {"role": "user", "content": prompt}
        ]
        
        response = await self.chat(messages, temperature=0.8)
        
        # 解析响应
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            json_start = response.find("[")
            json_end = response.rfind("]") + 1
            if json_start >= 0 and json_end > json_start:
                return json.loads(response[json_start:json_end])
            return []


class StoryEngine:
    """故事创作引擎 - 整合所有生成能力"""
    
    def __init__(self, deepseek_client: DeepSeekStoryClient):
        self.client = deepseek_client
    
    async def create_story(
        self,
        photos: List[Photo],
        characters: List[Character],
        style: NarrativeStyle = NarrativeStyle.WARM
    ) -> StoryScript:
        """
        创建完整故事
        
        Args:
            photos: 照片列表
            characters: 人物列表
            style: 叙事风格
            
        Returns:
            StoryScript: 完整故事脚本
        """
        # 1. 生成故事大纲
        print("正在生成故事大纲...")
        outline = await self.client.generate_story_outline(
            photos=photos,
            characters=characters,
            style=style
        )
        print(f"大纲生成完成: {outline.title}")
        
        # 2. 构建照片字典
        photo_dict = {p.photo_id: p for p in photos}
        
        # 3. 生成分镜脚本
        print("正在生成分镜脚本...")
        scenes = await self.client.generate_storyboard(
            story_outline=outline,
            photos=photo_dict,
            style=style
        )
        print(f"分镜生成完成: {len(scenes)}个场景")
        
        # 4. 计算总时长
        total_duration = sum(s.duration for s in scenes)
        
        return StoryScript(
            outline=outline,
            scenes=scenes,
            total_duration=total_duration
        )
    
    def to_dict(self, script: StoryScript) -> Dict:
        """将脚本转换为字典"""
        return {
            "title": script.outline.title,
            "theme": script.outline.theme,
            "structure": script.outline.structure,
            "emotion_arc": script.outline.emotion_arc,
            "total_duration": script.total_duration,
            "chapters": [
                {
                    "chapter_id": c.chapter_id,
                    "title": c.title,
                    "photo_ids": c.photo_ids,
                    "time_range": c.time_range,
                    "emotion": c.emotion,
                    "key_moment": c.key_moment,
                    "summary": c.summary
                }
                for c in script.outline.chapters
            ],
            "scenes": [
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
                for s in script.scenes
            ]
        }


# ==================== 使用示例 ====================

async def main():
    """使用示例"""
    
    # 初始化客户端
    client = DeepSeekStoryClient(api_key="your-api-key")
    engine = StoryEngine(client)
    
    # 准备照片数据
    photos = [
        Photo(
            photo_id="p1",
            url="https://example.com/photo1.jpg",
            description="5岁生日，小明吹蜡烛，爷爷在旁边笑着看",
            year=1995,
            characters=["小明", "爷爷"],
            emotion_tag="温馨"
        ),
        Photo(
            photo_id="p2",
            url="https://example.com/photo2.jpg",
            description="小学入学，背着书包，爷爷牵着他的手",
            year=1998,
            characters=["小明", "爷爷"],
            emotion_tag="期待"
        ),
        Photo(
            photo_id="p3",
            url="https://example.com/photo3.jpg",
            description="高中毕业，穿校服，全家福",
            year=2012,
            characters=["小明", "爸爸", "妈妈"],
            emotion_tag="喜悦"
        )
    ]
    
    # 准备人物数据
    characters = [
        Character(
            character_id="c1",
            name="小明",
            relationships=["爷爷的孙子", "父母的孩子"],
            consistent_traits=["单眼皮", "开朗"]
        ),
        Character(
            character_id="c2",
            name="爷爷",
            relationships=["小明的爷爷"],
            consistent_traits=["慈祥", "温和"],
            evolution_notes="从健康到衰老，最后离世"
        )
    ]
    
    # 生成故事
    script = await engine.create_story(
        photos=photos,
        characters=characters,
        style=NarrativeStyle.WARM
    )
    
    print(f"\n故事生成完成！")
    print(f"标题: {script.outline.title}")
    print(f"主题: {script.outline.theme}")
    print(f"总时长: {script.total_duration}秒")
    print(f"章节数: {len(script.outline.chapters)}")
    print(f"场景数: {len(script.scenes)}")
    
    # 导出为字典
    story_dict = engine.to_dict(script)
    print(f"\n故事结构: {json.dumps(story_dict, ensure_ascii=False, indent=2)[:500]}...")


if __name__ == "__main__":
    asyncio.run(main())
