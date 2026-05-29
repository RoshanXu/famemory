# -*- coding: utf-8 -*-
"""
Seedream 图片生成客户端
用于将真实照片转换为CG动画风格
"""

import httpx
import json
import os
from typing import Optional, Dict, Any


class SeedreamClient:
    """豆包 Seedream 图片生成客户端"""
    
    def __init__(self, api_key: str, base_url: str = "https://ark.cn-beijing.volces.com/api/v3"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.generation_endpoint = f"{self.base_url}/images/generations"
    
    def _get_headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
    
    def _image_to_base64(self, image_path: str) -> str:
        """将本地图片转为 base64"""
        import base64
        ext = os.path.splitext(image_path)[1].lstrip(".") or "jpg"
        mime = f"image/{ext}"
        with open(image_path, "rb") as f:
            img_data = f.read()
        b64_encoded = base64.b64encode(img_data).decode('utf-8')
        return f"data:{mime};base64,{b64_encoded}"
    
    async def generate_cg_style(
        self,
        image_path: str,
        prompt: str = "",
        model: str = "doubao-seedream-4-5-251128",
        size: str = "adaptive",
        watermark: bool = False,
        sequential_image_generation: str = "disabled",
        timeout: int = 120
    ) -> Optional[str]:
        """
        将真实照片转换为CG动画风格
        
        Args:
            image_path: 原始照片路径
            prompt: 风格转换提示词（描述目标CG风格）
            model: 使用的模型
            size: 输出尺寸
            watermark: 是否添加水印
            sequential_image_generation: 是否生成组图 (disabled/auto)
            timeout: 超时时间（秒）
            
        Returns:
            生成图片的URL，失败返回None
        """
        # 默认CG风格提示词
        if not prompt:
            prompt = (
                "将这张照片转换为精美的CG动画风格插画，"
                "保持人物的外貌特征、姿势和场景构图不变，"
                "使用温暖柔和的色彩，细腻的光影效果，"
                "画面质感接近吉卜力动画风格，温馨治愈的氛围"
            )
        
        # 读取图片为base64
        image_b64 = self._image_to_base64(image_path)
        
        payload = {
            "model": model,
            "prompt": prompt,
            "image": image_b64,
            "size": size,
            "watermark": watermark,
            "sequential_image_generation": sequential_image_generation,
            "response_format": "url"
        }
        
        print(f"[DEBUG] Seedream请求: model={model}, prompt={prompt[:50]}...")
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.generation_endpoint,
                    json=payload,
                    headers=self._get_headers(),
                    timeout=timeout
                )
                
                if response.status_code != 200:
                    print(f"[ERROR] Seedream请求失败: {response.status_code} - {response.text[:300]}")
                    return None
                
                result = response.json()
                
                # 提取图片URL
                data = result.get("data", [])
                if data and isinstance(data, list):
                    for item in data:
                        if "url" in item:
                            url = item["url"]
                            print(f"[DEBUG] CG风格图片生成成功: {url[:100]}...")
                            return url
                        if "b64_json" in item:
                            print(f"[DEBUG] CG风格图片生成成功(base64)")
                            return f"data:image/png;base64,{item['b64_json']}"
                
                print(f"[ERROR] Seedream响应中无图片URL: {json.dumps(result, ensure_ascii=False)[:200]}")
                return None
                
        except Exception as e:
            print(f"[ERROR] Seedream生成失败: {e}")
            return None
