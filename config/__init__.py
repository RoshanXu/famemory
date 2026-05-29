# -*- coding: utf-8 -*-
"""
配置模块
========

使用方式：
    from config import MINIMAX_CONFIG, DEEPSEEK_CONFIG
    
    api_key = MINIMAX_CONFIG['api_key']
    model = MINIMAX_CONFIG['models']['tts']['model']
"""

try:
    from .config import (
        MINIMAX_CONFIG,
        DEEPSEEK_CONFIG,
        SEEDANCE_CONFIG,
        APP_CONFIG,
        STORAGE_CONFIG,
        DATABASE_CONFIG,
        LOG_CONFIG
    )
except ImportError:
    raise ImportError(
        "配置文件未找到！请按照以下步骤操作：\n"
        "1. 复制 config/config.template.py 为 config/config.py\n"
        "2. 在 config.py 中填入你的实际API Key\n"
        "3. 重新运行程序"
    )

__all__ = [
    'MINIMAX_CONFIG',
    'DEEPSEEK_CONFIG', 
    'SEEDANCE_CONFIG',
    'APP_CONFIG',
    'STORAGE_CONFIG',
    'DATABASE_CONFIG',
    'LOG_CONFIG'
]
