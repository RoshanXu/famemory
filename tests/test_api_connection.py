# -*- coding: utf-8 -*-
"""
API连接测试脚本
==============

测试MiniMax、DeepSeek、豆包Seedance三个API的连通性
"""

import asyncio
import sys
import os

# 绕过系统代理，确保API直连
for k in ["HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"]:
    os.environ.pop(k, None)

# 将项目根目录加入Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import MINIMAX_CONFIG, DEEPSEEK_CONFIG, SEEDANCE_CONFIG


async def test_deepseek():
    """测试DeepSeek API连通性"""
    print("=" * 50)
    print("测试 DeepSeek API")
    print("=" * 50)
    
    try:
        import httpx
        
        url = f"{DEEPSEEK_CONFIG['base_url']}/chat/completions"
        headers = {
            "Authorization": f"Bearer {DEEPSEEK_CONFIG['api_key']}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "user", "content": "请用一句话介绍你自己"}
            ],
            "max_tokens": 100
        }
        
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, json=payload, headers=headers)
            
            if response.status_code == 200:
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                print(f"  连接状态: 成功")
                print(f"  模型: {result.get('model', 'unknown')}")
                print(f"  响应: {content[:100]}...")
                return True
            else:
                print(f"  连接状态: 失败")
                print(f"  状态码: {response.status_code}")
                print(f"  错误: {response.text[:200]}")
                return False
                
    except Exception as e:
        print(f"  连接状态: 异常")
        print(f"  错误: {e}")
        return False


async def test_seedance():
    """测试豆包Seedance API连通性"""
    print("\n" + "=" * 50)
    print("测试 豆包 Seedance API")
    print("=" * 50)
    
    try:
        import httpx
        
        url = f"{SEEDANCE_CONFIG['base_url']}/contents/generations/tasks"
        headers = {
            "Authorization": f"Bearer {SEEDANCE_CONFIG['api_key']}",
            "Content-Type": "application/json"
        }
        
        # 发送一个最小化的请求测试连通性
        payload = {
            "model": SEEDANCE_CONFIG['models']['video_generation']['model'],
            "content": [
                {
                    "type": "text",
                    "text": "一只猫在草地上晒太阳"
                }
            ],
            "ratio": "16:9",
            "duration": 5
        }
        
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, json=payload, headers=headers)
            
            if response.status_code == 200:
                result = response.json()
                task_id = result.get("id", "")
                print(f"  连接状态: 成功")
                print(f"  模型: {SEEDANCE_CONFIG['models']['video_generation']['model']}")
                print(f"  Task ID: {task_id}")
                return True
            else:
                print(f"  连接状态: 失败")
                print(f"  状态码: {response.status_code}")
                print(f"  错误: {response.text[:200]}")
                return False
                
    except Exception as e:
        print(f"  连接状态: 异常")
        print(f"  错误: {e}")
        return False


async def test_minimax():
    """测试MiniMax API连通性"""
    print("\n" + "=" * 50)
    print("测试 MiniMax API")
    print("=" * 50)
    
    try:
        import httpx
        
        # 测试TTS接口
        url = f"{MINIMAX_CONFIG['base_url']}/t2a_v2"
        headers = {
            "Authorization": f"Bearer {MINIMAX_CONFIG['api_key']}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": MINIMAX_CONFIG['models']['tts']['model'],
            "text": "你好，这是一段测试语音。",
            "stream": False,
            "voice_setting": {
                "voice_id": "male-qn-qingse",
                "speed": 1.0,
                "pitch": 0,
                "volume": 1.0,
                "emotion": "neutral"
            }
        }
        
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, json=payload, headers=headers)
            
            if response.status_code == 200:
                result = response.json()
                audio_data = result.get("data", {}).get("audio_file", "")
                print(f"  连接状态: 成功")
                print(f"  模型: {MINIMAX_CONFIG['models']['tts']['model']}")
                print(f"  音频数据长度: {len(audio_data)} (base64)")
                return True
            else:
                print(f"  连接状态: 失败")
                print(f"  状态码: {response.status_code}")
                print(f"  错误: {response.text[:200]}")
                return False
                
    except Exception as e:
        print(f"  连接状态: 异常")
        print(f"  错误: {e}")
        return False


async def main():
    """运行所有测试"""
    print("\n" + "=" * 50)
    print("  家庭回忆应用 - API连接测试")
    print("=" * 50)
    
    results = {}
    
    # 测试DeepSeek
    results["DeepSeek"] = await test_deepseek()
    
    # 测试Seedance
    results["Seedance"] = await test_seedance()
    
    # 测试MiniMax
    results["MiniMax"] = await test_minimax()
    
    # 汇总结果
    print("\n" + "=" * 50)
    print("  测试结果汇总")
    print("=" * 50)
    
    for name, success in results.items():
        status = "✅ 通过" if success else "❌ 失败"
        print(f"  {name:12s} {status}")
    
    all_passed = all(results.values())
    print("\n" + ("全部通过！" if all_passed else "部分测试失败，请检查配置。"))


if __name__ == "__main__":
    asyncio.run(main())
