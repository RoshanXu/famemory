# -*- coding: utf-8 -*-
"""
任务日志系统
============
记录每个项目的完整流程，包括：
1. 照片上传
2. 豆包图片理解（输入/输出）
3. 人物识别（输入/输出）
4. DeepSeek故事生成（输入/输出）
5. 视频生成（输入/输出）

存储位置：uploads/{project_id}/task_log.json
"""

import json
import os
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field


@dataclass
class LLMCallRecord:
    """大模型调用记录"""
    step: str                           # 步骤名称
    model: str                          # 使用的模型
    timestamp: str                      # 时间戳
    input_content: Dict[str, Any]       # 输入内容
    output_content: Dict[str, Any]      # 输出内容
    duration_ms: Optional[int] = None   # 耗时（毫秒）
    error: Optional[str] = None         # 错误信息
    
    def to_dict(self) -> Dict:
        return {
            "step": self.step,
            "model": self.model,
            "timestamp": self.timestamp,
            "input_content": self.input_content,
            "output_content": self.output_content,
            "duration_ms": self.duration_ms,
            "error": self.error
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "LLMCallRecord":
        return cls(
            step=data["step"],
            model=data["model"],
            timestamp=data["timestamp"],
            input_content=data["input_content"],
            output_content=data["output_content"],
            duration_ms=data.get("duration_ms"),
            error=data.get("error")
        )


@dataclass
class ProjectTaskLog:
    """项目任务日志"""
    project_id: str                     # 项目ID
    created_at: str                     # 创建时间
    updated_at: str                     # 更新时间
    status: str                         # 状态
    steps: List[LLMCallRecord] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        return {
            "project_id": self.project_id,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "status": self.status,
            "steps": [s.to_dict() for s in self.steps]
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "ProjectTaskLog":
        return cls(
            project_id=data["project_id"],
            created_at=data["created_at"],
            updated_at=data["updated_at"],
            status=data["status"],
            steps=[LLMCallRecord.from_dict(s) for s in data.get("steps", [])]
        )


class TaskLogger:
    """任务日志管理器"""
    
    def __init__(self, log_dir: str = None):
        # 默认存储到 uploads 文件夹下
        if log_dir is None:
            # 获取项目根目录
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            log_dir = os.path.join(base_dir, "uploads")
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
    
    def _get_log_path(self, project_id: str) -> str:
        """获取项目日志文件路径"""
        project_dir = os.path.join(self.log_dir, project_id)
        os.makedirs(project_dir, exist_ok=True)
        return os.path.join(project_dir, "task_log.json")
    
    def get_or_create_log(self, project_id: str) -> ProjectTaskLog:
        """获取或创建项目日志"""
        log_path = self._get_log_path(project_id)
        if os.path.exists(log_path):
            with open(log_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return ProjectTaskLog.from_dict(data)
        
        now = datetime.now().isoformat()
        log = ProjectTaskLog(
            project_id=project_id,
            created_at=now,
            updated_at=now,
            status="pending",
            steps=[]
        )
        self._save_log(log)
        return log
    
    def _save_log(self, log: ProjectTaskLog):
        """保存日志"""
        log_path = self._get_log_path(log.project_id)
        with open(log_path, "w", encoding="utf-8") as f:
            json.dump(log.to_dict(), f, ensure_ascii=False, indent=2)
    
    def log_step(
        self,
        project_id: str,
        step: str,
        model: str,
        input_content: Dict[str, Any],
        output_content: Dict[str, Any],
        duration_ms: Optional[int] = None,
        error: Optional[str] = None
    ):
        """记录步骤"""
        log = self.get_or_create_log(project_id)
        
        record = LLMCallRecord(
            step=step,
            model=model,
            timestamp=datetime.now().isoformat(),
            input_content=input_content,
            output_content=output_content,
            duration_ms=duration_ms,
            error=error
        )
        log.steps.append(record)
        log.updated_at = datetime.now().isoformat()
        log.status = "completed" if not error else "failed"
        self._save_log(log)
        
        # 同时打印到控制台
        print(f"\n{'='*60}")
        print(f"【任务日志】{step}")
        print(f"{'='*60}")
        print(f"模型: {model}")
        print(f"时间: {record.timestamp}")
        if error:
            print(f"错误: {error}")
        print(f"{'='*60}\n")
    
    def get_log(self, project_id: str) -> Optional[ProjectTaskLog]:
        """获取项目日志"""
        log_path = self._get_log_path(project_id)
        if not os.path.exists(log_path):
            return None
        with open(log_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return ProjectTaskLog.from_dict(data)
    
    def clear_log(self, project_id: str):
        """清空项目日志"""
        log_path = self._get_log_path(project_id)
        if os.path.exists(log_path):
            os.remove(log_path)


# 全局任务日志管理器实例
task_logger = TaskLogger()
