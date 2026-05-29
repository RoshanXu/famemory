# -*- coding: utf-8 -*-
"""
家庭回忆应用 - 配置文件模板
============================

使用说明：
1. 复制此文件为 config.py
2. 填入你的实际API Key
3. config.py 已被 .gitignore 忽略，不会提交到Git

注意：请勿将包含真实API Key的 config.py 分享给他人！
"""

# ==================== MiniMax 配置 ====================
MINIMAX_CONFIG = {
    # API Key - 从MiniMax控制台获取
    # 获取地址：https://www.minimaxi.com/user-center/basic-information/interface-key
    "api_key": "your-minimax-api-key-here",
    
    # Group ID - 从MiniMax控制台获取
    "group_id": "your-group-id-here",
    
    # API基础地址
    "base_url": "https://api.minimax.chat/v1",
    
    # 模型配置
    "models": {
        # 语音合成模型 - 高速版
        "tts": {
            "model": "MiniMax-M2.7-highspeed",
            "description": "高速语音合成模型，适合实时场景",
            "sample_rate": 24000,
            "format": "mp3"
        },
        
        # 语音识别模型
        "asr": {
            "model": "speech-02",
            "description": "语音识别模型，支持中文",
            "language": "zh-CN"
        },
        
        # 声音克隆模型
        "voice_clone": {
            "model": "T2A-01",
            "description": "声音克隆模型，10秒样本即可克隆",
            "min_duration": 8,  # 最小样本时长（秒）
            "max_duration": 30  # 最大样本时长（秒）
        }
    },
    
    # 默认语音参数
    "default_voice_params": {
        "speed": 1.0,      # 语速：0.5-2.0
        "pitch": 0,        # 音调：-10 to 10
        "volume": 1.0,     # 音量：0.0-2.0
        "emotion": "neutral"  # 情感：neutral/warm/cheerful/gentle/nostalgic
    }
}

# ==================== DeepSeek 配置 ====================
DEEPSEEK_CONFIG = {
    # API Key - 从DeepSeek控制台获取
    "api_key": "your-deepseek-api-key-here",
    
    # API基础地址
    "base_url": "https://api.deepseek.com/v1",
    
    # 模型配置
    "models": {
        # 故事生成模型
        "story_generation": {
            "model": "deepseek-4.0-pro",
            "description": "故事生成主力模型，百万token上下文",
            "max_tokens": 8192,
            "temperature": 0.7
        },
        
        # 对话生成模型
        "dialogue_generation": {
            "model": "deepseek-4.0-pro",
            "description": "对话生成模型",
            "max_tokens": 4096,
            "temperature": 0.8
        }
    }
}

# ==================== 豆包/Seedance 视频生成配置 ====================
# 豆包Seedance 2.0 视频生成 API
SEEDANCE_CONFIG = {
    # API Key - 从豆包控制台获取（火山引擎）
    # 获取地址：https://console.volcengine.com/ark
    "api_key": "your-doubao-seedance-api-key-here",  # 格式：ark-xxx
    
    # API基础地址（注意：不是seedance.io，是火山引擎ark）
    "base_url": "https://ark.cn-beijing.volces.com/api/v3",
    
    # 模型配置
    "models": {
        # 视频生成模型 - Doubao Seedance 2.0
        "video_generation": {
            "model": "doubao-seedance-2-0-260128",
            "description": "豆包Seedance 2.0 图片生成视频模型",
            "max_duration": 16,  # 最大生成时长（秒），最大16秒
            "min_duration": 5,    # 最小生成时长（秒）
            "ratio_options": ["16:9", "9:16", "1:1"],  # 支持的画幅比例
            "default_ratio": "16:9",
            "watermark": False,   # 默认不加水印
            "generate_audio": True  # 是否生成音频
        }
    },
    
    # 视频生成参数默认值
    "default_params": {
        "ratio": "16:9",
        "duration": 10,
        "watermark": False,
        "generate_audio": True
    }
}

# ==================== 应用配置 ====================
APP_CONFIG = {
    # 应用名称
    "name": "家庭回忆应用",
    "version": "1.0.0",
    
    # 上传限制
    "upload": {
        "max_photos": 10,           # 最大照片数量
        "max_photo_size": 20 * 1024 * 1024,  # 单张照片最大20MB
        "allowed_formats": ["jpg", "jpeg", "png"],
        "max_voice_duration": 60,   # 语音说明最大60秒
        "max_voice_clone_sample": 30  # 声音克隆样本最大30秒
    },
    
    # 视频生成配置
    "video": {
        "default_duration": 180,    # 默认视频时长（秒）
        "scene_max_duration": 16,   # 单个场景最大时长（秒），受限于Seedance
        "scene_min_duration": 5,    # 单个场景最小时长（秒）
        "resolution": "1080p",
        "fps": 30
    },
    
    # 故事生成配置
    "story": {
        "default_style": "温馨感人",  # 默认叙事风格
        "supported_styles": ["温馨感人", "轻松欢快", "深沉怀旧"],
        "max_chapters": 5,          # 最大章节数
        "default_chapter_duration": 45  # 默认章节时长（秒）
    }
}

# ==================== 存储配置 ====================
STORAGE_CONFIG = {
    # 对象存储（阿里云OSS/腾讯云COS/火山引擎）
    "oss": {
        "provider": "volcengine",  # aliyun/tencent/volcengine
        "access_key_id": "your-access-key-id",
        "access_key_secret": "your-access-key-secret",
        "bucket_name": "your-bucket-name",
        "endpoint": "tos-cn-beijing.volces.com",
        "cdn_domain": "https://your-cdn-domain.com"
    },
    
    # 本地存储路径（开发环境）
    "local": {
        "upload_path": "./uploads",
        "temp_path": "./temp",
        "output_path": "./output"
    }
}

# ==================== 数据库配置 ====================
DATABASE_CONFIG = {
    # MySQL配置
    "mysql": {
        "host": "localhost",
        "port": 3306,
        "database": "family_memory",
        "username": "root",
        "password": "your-db-password",
        "charset": "utf8mb4"
    },
    
    # Redis配置
    "redis": {
        "host": "localhost",
        "port": 6379,
        "db": 0,
        "password": None
    }
}

# ==================== 日志配置 ====================
LOG_CONFIG = {
    "level": "INFO",  # DEBUG/INFO/WARNING/ERROR
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": "./logs/app.log",
    "max_size": 10 * 1024 * 1024,  # 10MB
    "backup_count": 5
}
