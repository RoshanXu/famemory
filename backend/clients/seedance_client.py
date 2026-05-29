# -*- coding: utf-8 -*-
"""
豆包Seedance 2.0 视频生成客户端
================================

基于火山引擎ARK API的视频生成客户端

API文档: https://console.volcengine.com/ark
"""

import httpx
import asyncio
import base64
import time
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from enum import Enum


class VideoRatio(Enum):
    """支持的画幅比例"""
    RATIO_16_9 = "16:9"
    RATIO_9_16 = "9:16"
    RATIO_1_1 = "1:1"


@dataclass
class ReferenceImage:
    """参考图片"""
    url: str  # 图片URL
    role: str = "reference_image"  # 角色：reference_image / first_frame / last_frame


@dataclass
class ReferenceVideo:
    """参考视频"""
    url: str  # 视频URL
    role: str = "reference_video"


@dataclass
class ReferenceAudio:
    """参考音频"""
    url: str  # 音频URL
    role: str = "reference_audio"


class DoubaoSeedanceClient:
    """豆包Seedance 2.0 视频生成客户端"""
    
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://ark.cn-beijing.volces.com/api/v3"
    ):
        """
        初始化客户端
        
        Args:
            api_key: API Key，格式为 ark-xxx
            base_url: API基础地址
        """
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.task_endpoint = f"{self.base_url}/contents/generations/tasks"
        
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
    
    async def generate_video(
        self,
        prompt: str,
        first_frame_image: Optional[str] = None,
        last_frame_image: Optional[str] = None,
        reference_images: Optional[List[str]] = None,
        reference_video: Optional[str] = None,
        reference_audio: Optional[str] = None,
        ratio: str = "16:9",
        duration: int = 10,
        watermark: bool = False,
        generate_audio: bool = True,
        timeout: int = 120
    ) -> str:
        """
        生成视频
        
        Args:
            prompt: 视频描述Prompt
            first_frame_image: 首帧图片URL
            last_frame_image: 尾帧图片URL（用于首尾帧过渡）
            reference_images: 参考图片URL列表
            reference_video: 参考视频URL
            reference_audio: 参考音频URL（背景音乐）
            ratio: 画幅比例，如 "16:9"
            duration: 视频时长（秒），5-16秒
            watermark: 是否添加水印
            generate_audio: 是否生成音频
            timeout: 请求超时时间（秒）
            
        Returns:
            task_id: 任务ID，用于查询生成状态
        """
        # 构建content列表
        content = []
        
        # 1. 添加Prompt文本
        content.append({
            "type": "text",
            "text": prompt
        })
        
        # 2. 添加首帧图片
        if first_frame_image:
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": first_frame_image
                },
                "role": "first_frame"
            })
        
        # 3. 添加尾帧图片
        if last_frame_image:
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": last_frame_image
                },
                "role": "last_frame"
            })
        
        # 4. 添加参考图片
        if reference_images:
            for img_url in reference_images:
                content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": img_url
                    },
                    "role": "reference_image"
                })
        
        # 5. 添加参考视频
        if reference_video:
            content.append({
                "type": "video_url",
                "video_url": {
                    "url": reference_video
                },
                "role": "reference_video"
            })
        
        # 6. 添加参考音频
        if reference_audio:
            content.append({
                "type": "audio_url",
                "audio_url": {
                    "url": reference_audio
                },
                "role": "reference_audio"
            })
        
        # 构建请求体
        payload = {
            "model": "doubao-seedance-2-0-260128",
            "content": content,
            "ratio": ratio,
            "duration": duration,
            "watermark": watermark,
            "generate_audio": generate_audio
        }
        
        # 发送请求
        import json
        print(f"[DEBUG] Seedance请求体: {json.dumps(payload, ensure_ascii=False)[:500]}...")
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.task_endpoint,
                json=payload,
                headers=self._get_headers(),
                timeout=timeout
            )
            print(f"[DEBUG] Seedance响应: {response.status_code} - {response.text[:200]}")
            
            if response.status_code != 200:
                error_detail = response.text
                print(f"[ERROR] Seedance请求失败: {error_detail}")
                raise Exception(f"Seedance API错误: {error_detail}")
            
            result = response.json()
            
            return result.get("id") or result.get("task_id")
    
    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """
        查询任务状态
        
        Args:
            task_id: 任务ID
            
        Returns:
            任务状态信息
        """
        status_url = f"{self.task_endpoint}/{task_id}"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                status_url,
                headers=self._get_headers(),
                timeout=30
            )
            response.raise_for_status()
            return response.json()
    
    async def wait_for_completion(
        self,
        task_id: str,
        poll_interval: int = 10,
        max_wait: int = 600
    ) -> Dict[str, Any]:
        """
        等待任务完成
        
        Args:
            task_id: 任务ID
            poll_interval: 轮询间隔（秒）
            max_wait: 最大等待时间（秒）
            
        Returns:
            最终任务状态
        """
        start_time = time.time()
        
        while True:
            elapsed = time.time() - start_time
            if elapsed > max_wait and max_wait > 0:
                raise TimeoutError(f"任务 {task_id} 等待超时 (已等待 {elapsed:.0f} 秒)")
            
            status = await self.get_task_status(task_id)
            print(f"[DEBUG] Seedance任务状态 {task_id}: {status}")
            
            # 检查任务状态 - Seedance 可能返回多种状态值
            status_value = status.get("status", "").lower()
            task_status = status.get("task_status", "").lower()  # 可能的另一种状态字段
            
            # 合并检查多个可能的成功状态值
            final_status = status_value or task_status
            if final_status in ["succeed", "completed", "success", "done"]:
                return status
            elif final_status in ["failed", "error", "failed_status"]:
                error_msg = status.get("error", {}).get("message", "未知错误")
                raise RuntimeError(f"任务 {task_id} 失败: {error_msg}")
            
            # 如果状态是 running/pending/in_progress/created，继续等待
            if final_status in ["running", "pending", "in_progress", "created", ""]:
                pass  # 继续轮询
            else:
                print(f"[WARN] 未知状态值: {final_status}，继续等待")
            
            # 等待后继续轮询
            await asyncio.sleep(poll_interval)


class StoryVideoGenerator:
    """故事视频生成器 - 封装视频生成逻辑"""
    
    def __init__(self, seedance_client: DoubaoSeedanceClient):
        self.client = seedance_client
    
    async def generate_scene_video(
        self,
        scene_prompt: str,
        photo_url: str,
        duration: int = 10,
        audio_url: Optional[str] = None
    ) -> str:
        """
        为单个场景生成视频
        
        Args:
            scene_prompt: 场景描述Prompt
            photo_url: 照片URL
            duration: 时长（秒）
            audio_url: 背景音乐URL
            
        Returns:
            生成的视频URL
        """
        task_id = await self.client.generate_video(
            prompt=scene_prompt,
            first_frame_image=photo_url,
            ratio="16:9",
            duration=duration,
            reference_audio=audio_url,
            generate_audio=False  # 使用参考音频，不自动生成
        )
        
        # 等待完成
        result = await self.client.wait_for_completion(task_id)
        
        # 提取视频URL
        video_url = result.get("output", {}).get("video_url")
        if not video_url:
            raise RuntimeError(f"任务 {task_id} 完成但未找到视频URL")
        
        return video_url
    
    async def generate_story_videos(
        self,
        scenes: List[Dict[str, Any]],
        background_music: Optional[str] = None
    ) -> List[str]:
        """
        生成故事中的所有场景视频
        
        Args:
            scenes: 场景列表，每个场景包含 photo_url, prompt, duration
            background_music: 背景音乐URL
            
        Returns:
            生成的视频URL列表
        """
        video_urls = []
        
        for i, scene in enumerate(scenes):
            print(f"正在生成第 {i+1}/{len(scenes)} 个场景...")
            
            video_url = await self.generate_scene_video(
                scene_prompt=scene["prompt"],
                photo_url=scene["photo_url"],
                duration=scene.get("duration", 10),
                audio_url=background_music
            )
            
            video_urls.append(video_url)
        
        return video_urls


# ==================== 使用示例 ====================

async def main():
    """使用示例"""
    
    # 初始化客户端
    client = DoubaoSeedanceClient(
        api_key="ark-你的-api-key",
        base_url="https://ark.cn-beijing.volces.com/api/v3"
    )
    
    # 生成单个视频
    prompt = """
    全程使用视频1的第一视角构图。
    第一人称视角，照片中的年轻人举起手机自拍，脸上洋溢着青春的笑容；
    2-4秒：轻轻翻转手腕，展示手机屏幕上的自拍照片；
    4-6秒：手指滑动屏幕，浏览相册中的其他照片；
    6-8秒：画面渐渐模糊过渡到下一张照片。
    """
    
    task_id = await client.generate_video(
        prompt=prompt,
        first_frame_image="https://example.com/photo1.jpg",
        last_frame_image="https://example.com/photo2.jpg",
        ratio="16:9",
        duration=10,
        generate_audio=False
    )
    
    print(f"任务已提交，Task ID: {task_id}")
    
    # 等待完成
    result = await client.wait_for_completion(task_id)
    print(f"任务完成，结果: {result}")
    
    # 使用故事视频生成器
    generator = StoryVideoGenerator(client)
    
    scenes = [
        {
            "photo_url": "https://example.com/photo1.jpg",
            "prompt": "照片1的场景描述...",
            "duration": 10
        },
        {
            "photo_url": "https://example.com/photo2.jpg",
            "prompt": "照片2的场景描述...",
            "duration": 10
        }
    ]
    
    video_urls = await generator.generate_story_videos(scenes)
    print(f"生成的视频: {video_urls}")


if __name__ == "__main__":
    asyncio.run(main())
