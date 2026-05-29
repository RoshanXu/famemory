# FaMemory - 家庭回忆视频生成器

基于AI的家庭回忆视频自动生成应用，支持照片上传、人物识别、故事生成、CG风格转换和视频生成。

## 功能特性

- 📸 照片上传与管理
- 👤 AI人物识别与关系分析
- 📝 智能故事脚本生成
- 🎨 CG动画风格图片转换
- 🎬 分镜图生成
- 🎥 AI视频生成（Seedance）
- 🎵 背景音乐合成

## 技术栈

- **前端**: React + TypeScript + Tailwind CSS + Vite
- **后端**: FastAPI + Python
- **AI模型**: 
  - DeepSeek (故事生成)
  - 豆包Seedream (图片生成)
  - 豆包Seedance (视频生成)

## 快速开始

### 安装依赖

```bash
# 后端
cd backend
pip install -r requirements.txt

# 前端
cd frontend
npm install
```

### 配置环境变量

复制 `config/config.template.py` 为 `config/config.py`，填入你的API密钥。

### 启动服务

```bash
# 启动后端
cd backend
python -m uvicorn main:app --reload

# 启动前端
cd frontend
npm run dev
```

访问 http://localhost:5175

## 项目结构

```
famemory/
├── backend/          # FastAPI后端
│   ├── api/          # API路由
│   ├── clients/      # AI服务客户端
│   ├── services/     # 业务逻辑
│   └── main.py       # 主入口
├── frontend/         # React前端
│   ├── src/
│   │   ├── components/
│   │   └── pages/
│   └── package.json
├── config/           # 配置文件
├── uploads/          # 用户上传文件
└── data/             # 数据存储
```

## License

MIT
