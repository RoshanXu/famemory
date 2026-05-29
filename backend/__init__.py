# -*- coding: utf-8 -*-
"""
后端模块
========

包含：
- clients/: AI服务客户端
- services/: 核心业务逻辑
- api/: API接口
"""

from . import clients
from . import services

__all__ = ['clients', 'services']
