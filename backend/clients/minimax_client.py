# -*- coding: utf-8 -*-
"""
MiniMax 语音客户端
==================

包含：语音识别(ASR)、语音合成(TTS)、声音克隆三大功能
"""

import httpx
import base64
import asyncio
import time
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from enum import Enum
import json


class VoiceEmotion(Enum):
    """语音情感类型"""
    NEUTRAL = "neutral"
    WARM = "warm"           # 温馨
    CHEERFUL = "cheerful"   # 欢快
    GENTLE = "gentle"       # 柔和
    NOSTALGIC = "nostalgic" # 怀念
    SAD = "sad"             # 伤感


@dataclass
class VoiceProfile:
    """声音档案"""
    profile_id: str
    character_id: str
    character_name: str
    voice_id: str
    sample_audio_url: str
    voice_features: Dict[str, Any] = field(default_factory=dict)
    clone_settings: Dict[str, Any] = field(default_factory=dict)
    usage_count: int = 0
    created_at: str = ""
    updated_at: str = ""


@dataclass
class ASRResult:
    """语音识别结果"""
    text: str
    language: str = "zh-CN"
    duration: float = 0.0
    segments: List[Dict] = field(default_factory=list)


@dataclass
class TTSResult:
    """语音合成结果"""
    audio_data: bytes
    duration: float = 0.0
    format: str = "mp3"


class MiniMaxSpeechClient:
    """MiniMax语音客户端"""
    
    def __init__(
        self,
        api_key: str,
        group_id: str,
        base_url: str = "https://api.minimax.chat/v1"
    ):
        """
        初始化客户端
        
        Args:
            api_key: API Key
            group_id: Group ID
            base_url: API基础地址
        """
        self.api_key = api_key
        self.group_id = group_id
        self.base_url = base_url.rstrip("/")
    
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    # ==================== 语音识别 (ASR) ====================
    
    async def speech_to_text(
        self,
        audio_file_path: Optional[str] = None,
        audio_url: Optional[str] = None,
        language: str = "zh-CN",
        model: str = "speech-02"
    ) -> ASRResult:
        """
        语音识别 - 将语音转换为文字
        
        Args:
            audio_file_path: 本地音频文件路径
            audio_url: 音频URL（二选一）
            language: 识别语言
            model: 使用的模型
            
        Returns:
            ASRResult: 识别结果
        """
        # 构建请求
        url = f"{self.base_url}/speech/recognitions"
        
        if audio_file_path:
            # 读取本地文件并转为base64
            with open(audio_file_path, "rb") as f:
                audio_base64 = base64.b64encode(f.read()).decode()
            
            payload = {
                "model": model,
                "audio_file": audio_base64,
                "language": language
            }
        elif audio_url:
            payload = {
                "model": model,
                "audio_url": audio_url,
                "language": language
            }
        else:
            raise ValueError("必须提供 audio_file_path 或 audio_url")
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json=payload,
                headers=self._get_headers(),
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            
            # 如果是异步任务，轮询获取结果
            if result.get("task_id"):
                result = await self._wait_asr_task(result["task_id"])
            
            return ASRResult(
                text=result.get("text", ""),
                language=result.get("language", language),
                duration=result.get("duration", 0.0),
                segments=result.get("segments", [])
            )
    
    async def _wait_asr_task(self, task_id: str, poll_interval: int = 2, max_wait: int = 60) -> Dict:
        """等待ASR任务完成"""
        url = f"{self.base_url}/speech/recognitions/{task_id}"
        
        start_time = time.time()
        while time.time() - start_time < max_wait:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=self._get_headers(), timeout=30)
                response.raise_for_status()
                result = response.json()
                
                status = result.get("status", "")
                if status == "completed":
                    return result
                elif status == "failed":
                    raise RuntimeError(f"ASR任务失败: {result.get('error')}")
                
                await asyncio.sleep(poll_interval)
        
        raise TimeoutError(f"ASR任务 {task_id} 等待超时")
    
    # ==================== 语音合成 (TTS) ====================
    
    async def text_to_speech(
        self,
        text: str,
        voice_id: Optional[str] = None,
        model: str = "MiniMax-M2.7-highspeed",
        emotion: str = "neutral",
        speed: float = 1.0,
        pitch: int = 0,
        volume: float = 1.0,
        output_path: Optional[str] = None
    ) -> TTSResult:
        """
        语音合成 - 将文字转换为语音
        
        Args:
            text: 要转换的文字
            voice_id: 声音ID（用于声音克隆）
            model: 使用的模型
            emotion: 情感类型
            speed: 语速 (0.5-2.0)
            pitch: 音调 (-10 to 10)
            volume: 音量 (0.0-2.0)
            output_path: 输出文件路径（可选）
            
        Returns:
            TTSResult: 合成结果
        """
        url = f"{self.base_url}/t2a_v2"
        
        # 构建请求体
        payload = {
            "model": model,
            "text": text,
            "stream": False,
            "voice_setting": {
                "voice_id": voice_id if voice_id else "male-qn-qingse",  # 默认音色
                "speed": speed,
                "pitch": pitch,
                "volume": volume,
                "emotion": emotion
            }
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json=payload,
                headers=self._get_headers(),
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            
            # 解析音频数据
            audio_base64 = result.get("data", {}).get("audio_file", "")
            audio_data = base64.b64decode(audio_base64) if audio_base64 else b""
            
            # 保存到文件
            if output_path and audio_data:
                with open(output_path, "wb") as f:
                    f.write(audio_data)
            
            return TTSResult(
                audio_data=audio_data,
                duration=result.get("data", {}).get("duration", 0.0),
                format="mp3"
            )
    
    async def text_to_speech_stream(
        self,
        text: str,
        voice_id: Optional[str] = None,
        model: str = "MiniMax-M2.7-highspeed",
        emotion: str = "neutral",
        speed: float = 1.0
    ):
        """
        流式语音合成 - 用于实时场景
        
        Args:
            text: 要转换的文字
            voice_id: 声音ID
            model: 使用的模型
            emotion: 情感类型
            speed: 语速
            
        Yields:
            bytes: 音频数据块
        """
        url = f"{self.base_url}/t2a_v2"
        
        payload = {
            "model": model,
            "text": text,
            "stream": True,
            "voice_setting": {
                "voice_id": voice_id if voice_id else "male-qn-qingse",
                "speed": speed,
                "emotion": emotion
            }
        }
        
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream("POST", url, json=payload, headers=self._get_headers()) as response:
                response.raise_for_status()
                async for chunk in response.aiter_bytes():
                    if chunk:
                        yield chunk
    
    # ==================== 声音克隆 ====================
    
    async def clone_voice(
        self,
        audio_file_path: Optional[str] = None,
        audio_url: Optional[str] = None,
        voice_name: str = "custom_voice",
        description: str = ""
    ) -> str:
        """
        声音克隆 - 从样本创建声音
        
        Args:
            audio_file_path: 本地音频文件路径（10秒以上）
            audio_url: 音频URL
            voice_name: 声音名称
            description: 声音描述
            
        Returns:
            voice_id: 克隆的声音ID
        """
        url = f"{self.base_url}/voice_clone"
        
        if audio_file_path:
            with open(audio_file_path, "rb") as f:
                audio_data = f.read()
        elif audio_url:
            async with httpx.AsyncClient() as client:
                response = await client.get(audio_url, timeout=30)
                response.raise_for_status()
                audio_data = response.content
        else:
            raise ValueError("必须提供 audio_file_path 或 audio_url")
        
        files = {
            "file": ("voice_sample.wav", audio_data, "audio/wav")
        }
        
        data = {
            "voice_name": voice_name,
            "description": description
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                files=files,
                data=data,
                headers=headers,
                timeout=60
            )
            response.raise_for_status()
            result = response.json()
            
            return result.get("voice_id", "")
    
    async def get_voice_list(self) -> List[Dict]:
        """获取已克隆的声音列表"""
        url = f"{self.base_url}/voice_clone/list"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self._get_headers(), timeout=30)
            response.raise_for_status()
            result = response.json()
            
            return result.get("voice_list", [])
    
    async def delete_voice(self, voice_id: str) -> bool:
        """删除克隆的声音"""
        url = f"{self.base_url}/voice_clone/{voice_id}"
        
        async with httpx.AsyncClient() as client:
            response = await client.delete(url, headers=self._get_headers(), timeout=30)
            return response.status_code == 200


class VoiceManager:
    """声音管理器 - 管理项目中的人物声音档案"""
    
    def __init__(self, minimax_client: MiniMaxSpeechClient):
        self.client = minimax_client
        self.voice_profiles: Dict[str, VoiceProfile] = {}
    
    async def create_voice_profile(
        self,
        character_id: str,
        character_name: str,
        audio_file_path: Optional[str] = None,
        audio_url: Optional[str] = None
    ) -> VoiceProfile:
        """
        为人物创建声音档案
        
        Args:
            character_id: 人物ID
            character_name: 人物名称
            audio_file_path: 本地音频文件
            audio_url: 音频URL
            
        Returns:
            VoiceProfile: 声音档案
        """
        # 调用声音克隆
        voice_id = await self.client.clone_voice(
            audio_file_path=audio_file_path,
            audio_url=audio_url,
            voice_name=f"voice_{character_id}",
            description=f"声音克隆 - {character_name}"
        )
        
        # 创建档案
        profile = VoiceProfile(
            profile_id=f"vp_{character_id}",
            character_id=character_id,
            character_name=character_name,
            voice_id=voice_id,
            sample_audio_url=audio_url or "",
            created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            updated_at=time.strftime("%Y-%m-%dT%H:%M:%SZ")
        )
        
        self.voice_profiles[character_id] = profile
        return profile
    
    async def generate_narration(
        self,
        text: str,
        character_id: str,
        emotion: str = "neutral",
        output_path: Optional[str] = None
    ) -> TTSResult:
        """
        为场景生成旁白
        
        Args:
            text: 旁白文本
            character_id: 人物ID
            emotion: 情感类型
            output_path: 输出路径
            
        Returns:
            TTSResult: 语音结果
        """
        profile = self.voice_profiles.get(character_id)
        if not profile:
            raise ValueError(f"未找到人物 {character_id} 的声音档案")
        
        return await self.client.text_to_speech(
            text=text,
            voice_id=profile.voice_id,
            emotion=emotion,
            output_path=output_path
        )
    
    def get_profile(self, character_id: str) -> Optional[VoiceProfile]:
        """获取声音档案"""
        return self.voice_profiles.get(character_id)
    
    def list_profiles(self) -> List[VoiceProfile]:
        """列出所有声音档案"""
        return list(self.voice_profiles.values())


# ==================== 使用示例 ====================

async def main():
    """使用示例"""
    
    # 初始化客户端
    client = MiniMaxSpeechClient(
        api_key="your-api-key",
        group_id="your-group-id"
    )
    
    # 1. 语音识别
    print("=== 语音识别 ===")
    result = await client.speech_to_text(
        audio_file_path="./test_audio.wav",
        language="zh-CN"
    )
    print(f"识别结果: {result.text}")
    
    # 2. 语音合成
    print("\n=== 语音合成 ===")
    result = await client.text_to_speech(
        text="每一张照片，都是时光留下的印记。",
        emotion="warm",
        speed=0.9,
        output_path="./narration.mp3"
    )
    print(f"合成完成，时长: {result.duration}秒")
    
    # 3. 声音克隆
    print("\n=== 声音克隆 ===")
    voice_id = await client.clone_voice(
        audio_file_path="./grandpa_voice.wav",
        voice_name="grandpa_voice",
        description="爷爷的声音"
    )
    print(f"克隆成功，Voice ID: {voice_id}")
    
    # 4. 使用克隆声音生成旁白
    print("\n=== 使用克隆声音 ===")
    result = await client.text_to_speech(
        text="小明，今天五岁了，许个愿吧。",
        voice_id=voice_id,
        emotion="warm",
        output_path="./grandpa_narration.mp3"
    )
    print(f"旁白生成完成，时长: {result.duration}秒")
    
    # 5. 声音管理器
    print("\n=== 声音管理器 ===")
    manager = VoiceManager(client)
    
    # 为爷爷创建声音档案
    profile = await manager.create_voice_profile(
        character_id="char_grandpa",
        character_name="爷爷",
        audio_file_path="./grandpa_voice.wav"
    )
    print(f"爷爷声音档案创建成功: {profile.voice_id}")
    
    # 生成旁白
    audio = await manager.generate_narration(
        text="那时候你才这么高点，刚学会走路...",
        character_id="char_grandpa",
        emotion="nostalgic",
        output_path="./scene_narration.mp3"
    )
    print(f"旁白生成: {audio.duration}秒")


if __name__ == "__main__":
    asyncio.run(main())
