# -*- coding: utf-8 -*-
"""
API客户端模块
=============

包含各AI服务的客户端封装
"""

# MiniMax语音客户端
from .minimax_client import (
    MiniMaxSpeechClient,
    VoiceManager,
    VoiceEmotion,
    VoiceProfile,
    ASRResult,
    TTSResult
)

# DeepSeek故事生成客户端
from .deepseek_client import (
    DeepSeekStoryClient,
    StoryEngine,
    NarrativeStyle,
    NarrativeStructure,
    Photo,
    Character,
    Chapter,
    Scene,
    StoryOutline,
    StoryScript
)

# 豆包Seedance视频客户端
from .seedance_client import (
    DoubaoSeedanceClient,
    StoryVideoGenerator,
    VideoRatio,
    ReferenceImage,
    ReferenceVideo,
    ReferenceAudio
)

__all__ = [
    # MiniMax
    'MiniMaxSpeechClient',
    'VoiceManager',
    'VoiceEmotion',
    'VoiceProfile',
    'ASRResult',
    'TTSResult',
    
    # DeepSeek
    'DeepSeekStoryClient',
    'StoryEngine',
    'NarrativeStyle',
    'NarrativeStructure',
    'Photo',
    'Character',
    'Chapter',
    'Scene',
    'StoryOutline',
    'StoryScript',
    
    # Seedance
    'DoubaoSeedanceClient',
    'StoryVideoGenerator',
    'VideoRatio',
    'ReferenceImage',
    'ReferenceVideo',
    'ReferenceAudio'
]
