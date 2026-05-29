import { useState } from 'react'
import { 
  Play, 
  Download, 
  Film,
  CheckCircle,
  Loader2,
  RefreshCw,
  Settings,
  Video,
  AlertCircle,
  Clock,
  Music,
  Image as ImageIcon,
  ChevronDown,
  ChevronUp,
  Image
} from 'lucide-react'
import { Project, StoryScene, Photo } from '../types'
import PhotoSlideshow from './PhotoSlideshow'

interface VideoPreviewProps {
  project: Project | null
  scenes: StoryScene[]
  photos: Photo[]
  onGenerateVideo: () => Promise<void>
  videoStatus?: 'idle' | 'generating' | 'completed' | 'failed'
  videoProgress?: number
  videoUrl?: string | null
  videoError?: string | null
  pollCount?: number
  sceneStatuses?: Record<string, { status: string; video_url?: string; error?: string }>
  onResetVideo?: () => void
}

export default function VideoPreview({ 
  project, 
  scenes, 
  photos,
  onGenerateVideo,
  videoStatus: externalStatus,
  videoProgress: externalProgress,
  videoUrl: externalVideoUrl,
  videoError: externalError,
  pollCount: externalPollCount = 0,
  sceneStatuses: externalSceneStatuses = {},
  onResetVideo
}: VideoPreviewProps) {
  const [localStatus, setLocalStatus] = useState<'idle' | 'generating' | 'completed' | 'failed' | 'slideshow'>('idle')
  const [showSettings, setShowSettings] = useState(false)
  const [expandedScenes, setExpandedScenes] = useState<Set<string>>(new Set())
  const [resolution, setResolution] = useState<'720p' | '1080p' | '4K'>('1080p')

  // localStatus 优先（slideshow 模式由用户主动触发）
  const status = localStatus !== 'idle' ? localStatus : (externalStatus || 'idle')
  const progress = externalProgress ?? 0
  const videoUrl = externalVideoUrl !== undefined ? externalVideoUrl : null
  const error = externalError
  const pollCount = externalPollCount ?? 0
  const sceneStatuses = externalSceneStatuses ?? {}

  const handleGenerate = async () => {
    setLocalStatus('generating')
    await onGenerateVideo()
  }

  const handleReset = () => {
    setLocalStatus('idle')
    if (onResetVideo) onResetVideo()
  }

  const toggleScene = (sceneId: string) => {
    const next = new Set(expandedScenes)
    if (next.has(sceneId)) {
      next.delete(sceneId)
    } else {
      next.add(sceneId)
    }
    setExpandedScenes(next)
  }

  // 根据场景的 photo_id 找到对应照片
  const getPhoto = (photoId: string) => {
    return photos.find((p, i) => (p.photo_id || p.id || `photo-${i}`) === photoId)
  }

  // 获取照片URL，优先使用CG风格图片
  const getPhotoUrl = (photoId: string) => {
    const photo = getPhoto(photoId)
    if (!photo) return ''
    return photo.cg_style_url || photo.url || (photo.file ? URL.createObjectURL(photo.file) : '')
  }

  // 按照片分组场景
  const scenesByPhoto: Record<string, StoryScene[]> = {}
  for (const scene of scenes) {
    const pid = scene.photo_id || 'unknown'
    if (!scenesByPhoto[pid]) scenesByPhoto[pid] = []
    scenesByPhoto[pid].push(scene)
  }

  const totalDuration = scenes.reduce((sum, s) => sum + (s.duration || 8), 0)

  // 照片动画模式
  if (status === 'slideshow') {
    return (
      <div className="space-y-6">
        <div className="card p-4 bg-primary-50 border-primary-200">
          <div className="flex items-center gap-3">
            <Image className="w-5 h-5 text-primary-600" />
            <span className="text-sm text-primary-800">
              正在使用「照片动画」模式：Ken Burns 效果 + 旁白 + 背景音乐
            </span>
          </div>
        </div>
        <PhotoSlideshow 
          scenes={scenes} 
          photos={photos}
          bgmUrl="/bgm/warm-memory.mp3"
        />
      </div>
    )
  }

  // 生成中状态：显示整体进度 + 每个场景的进度
  if (status === 'generating') {
    return (
      <div className="space-y-6">
        {/* 整体进度 */}
        <div className="card p-8 text-center">
          <div className="w-20 h-20 bg-primary-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <Loader2 className="w-10 h-10 text-primary-500 animate-spin" />
          </div>
          <h3 className="text-xl font-semibold text-warm-800 mb-2">正在生成视频</h3>
          <p className="text-warm-600 mb-2">AI 正在为每个场景生成短视频...</p>
          <p className="text-sm text-warm-400 mb-6">轮询次数: {pollCount}</p>
          <div className="max-w-md mx-auto">
            <div className="flex justify-between text-sm text-warm-600 mb-2">
              <span>总进度</span>
              <span>{Math.round(progress * 100)}%</span>
            </div>
            <div className="h-3 bg-warm-200 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-primary-500 to-primary-600 rounded-full transition-all duration-500"
                style={{ width: `${progress * 100}%` }}
              />
            </div>
          </div>
        </div>

        {/* 场景列表 - 生成中 */}
        <div className="space-y-3">
          {scenes.map((scene, index) => {
            const photo = getPhoto(scene.photo_id)
            const sceneId = scene.id || `scene-${index}`
            const sceneStatus = sceneStatuses[sceneId] || {}
            const isDone = sceneStatus.status === 'completed' || (progress * scenes.length - index) >= 1
            const isFailed = sceneStatus.status === 'failed'
            const isActive = !isDone && !isFailed && (index === Math.floor(progress * scenes.length) || (progress * scenes.length - index) > 0 && (progress * scenes.length - index) < 1)

            return (
              <div key={scene.id} className={`card p-4 flex items-center gap-4 ${isActive ? 'ring-2 ring-primary-500' : ''}`}>
                {photo && (
                  <div className="w-16 h-12 rounded-lg overflow-hidden flex-shrink-0">
                    <img src={getPhotoUrl(scene.photo_id)} alt="" className="w-full h-full object-cover" />
                  </div>
                )}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium text-warm-800">场景 {index + 1}</span>
                    <span className="text-xs text-warm-400">{scene.duration}秒</span>
                  </div>
                  <p className="text-xs text-warm-500 truncate">{scene.voiceover}</p>
                </div>
                <div className="flex-shrink-0">
                  {isDone ? (
                    <CheckCircle className="w-5 h-5 text-green-500" />
                  ) : isFailed ? (
                    <AlertCircle className="w-5 h-5 text-red-500" />
                  ) : isActive ? (
                    <Loader2 className="w-5 h-5 text-primary-500 animate-spin" />
                  ) : (
                    <div className="w-5 h-5 rounded-full border-2 border-warm-200" />
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    )
  }

  // 生成完成
  if (status === 'completed' && videoUrl) {
    return (
      <div className="space-y-6">
        <div className="card overflow-hidden">
          <div className="relative bg-black aspect-video">
            <video src={videoUrl} controls className="absolute inset-0 w-full h-full" />
          </div>
        </div>
        <div className="flex justify-center space-x-4">
          <button onClick={() => { const a = document.createElement('a'); a.href = videoUrl; a.download = `${project?.title || 'video'}.mp4`; a.click(); }} className="btn-primary flex items-center space-x-2">
            <Download className="w-5 h-5" /><span>下载视频</span>
          </button>
          <button onClick={handleReset} className="btn-secondary flex items-center space-x-2">
            <RefreshCw className="w-5 h-5" /><span>重新生成</span>
          </button>
        </div>
      </div>
    )
  }

  // 生成失败
  if (status === 'failed') {
    // 检查是否是真实人物导致的失败
    const isRealPersonError = error?.includes('真实人物') || error?.includes('敏感内容')
    
    if (isRealPersonError) {
      // 提供照片动画替代方案
      return (
        <div className="space-y-6">
          <div className="card p-6 bg-amber-50 border-amber-200">
            <div className="flex items-start gap-4">
              <div className="w-12 h-12 bg-amber-100 rounded-full flex items-center justify-center flex-shrink-0">
                <Image className="w-6 h-6 text-amber-600" />
              </div>
              <div>
                <h3 className="font-semibold text-amber-800 mb-1">AI视频生成受限</h3>
                <p className="text-amber-700 text-sm mb-2">
                  由于AI安全策略，包含真实人物的照片无法直接生成视频。
                </p>
                <p className="text-amber-600 text-sm">
                  我们为您准备了「照片动画」方案：使用 Ken Burns 效果（缓慢平移缩放）+ 旁白 + 背景音乐，效果同样温馨动人。
                </p>
              </div>
            </div>
          </div>
          
          <PhotoSlideshow 
            scenes={scenes} 
            photos={photos}
            bgmUrl="/bgm/warm-memory.mp3" // 默认背景音乐
          />
        </div>
      )
    }
    
    return (
      <div className="card p-12 text-center">
        <div className="w-20 h-20 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
          <AlertCircle className="w-10 h-10 text-red-500" />
        </div>
        <h3 className="text-xl font-semibold text-warm-800 mb-2">视频生成失败</h3>
        <p className="text-warm-600 mb-2">{error || '未获取到视频URL'}</p>
        <p className="text-sm text-warm-500 mb-6">请检查网络连接后重试</p>
        <button onClick={handleReset} className="btn-primary">重试</button>
      </div>
    )
  }

  // 空闲状态 - 展示照片卡片 + 对应的视频脚本
  return (
    <div className="space-y-6">
      {/* 视频设置（折叠） */}
      <div className="card overflow-hidden">
        <button
          onClick={() => setShowSettings(!showSettings)}
          className="w-full p-4 flex items-center justify-between hover:bg-warm-50 transition-colors"
        >
          <div className="flex items-center space-x-3">
            <Settings className="w-5 h-5 text-primary-500" />
            <div className="text-left">
              <h3 className="font-semibold text-warm-800">视频设置</h3>
              <p className="text-sm text-warm-500">分辨率、画面比例等</p>
            </div>
          </div>
          {showSettings ? <ChevronUp className="w-5 h-5 text-warm-400" /> : <ChevronDown className="w-5 h-5 text-warm-400" />}
        </button>
        {showSettings && (
          <div className="p-4 pt-0 border-t border-warm-100">
            <div className="grid grid-cols-3 gap-3 mt-4">
              {(['720p', '1080p', '4K'] as const).map(r => (
                <button 
                  key={r} 
                  onClick={() => setResolution(r)}
                  className={`p-3 rounded-xl border-2 text-center transition-colors ${
                    resolution === r 
                      ? 'border-primary-500 bg-primary-50' 
                      : 'border-warm-200 hover:border-warm-300'
                  }`}
                >
                  <div className={`font-medium text-sm ${resolution === r ? 'text-warm-800' : 'text-warm-600'}`}>{r}</div>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* 场景列表 - 照片卡片 + 对应脚本 */}
      <div className="space-y-4">
        {scenes.map((scene, index) => {
          const photo = getPhoto(scene.photo_id)
          const isExpanded = expandedScenes.has(scene.id)

          return (
            <div key={scene.id} className="card overflow-hidden">
              <div className="flex items-center p-4 gap-4">
                {/* 照片缩略图 - 优先显示CG风格图片 */}
                {photo && (
                  <div className="relative w-24 h-16 rounded-lg overflow-hidden flex-shrink-0">
                    <img src={getPhotoUrl(scene.photo_id)} alt="" className="w-full h-full object-cover" />
                    {photo.cg_style_url && (
                      <div className="absolute bottom-0 left-0 right-0 bg-primary-500/80 text-white text-[10px] text-center py-0.5">
                        CG风格
                      </div>
                    )}
                  </div>
                )}
                {/* 场景信息 */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="w-7 h-7 bg-primary-100 text-primary-600 rounded-full flex items-center justify-center text-xs font-semibold">
                      {index + 1}
                    </span>
                    <span className="text-sm font-medium text-warm-800">
                      {scene.shot_description?.slice(0, 30) || '场景'}...
                    </span>
                    <span className="flex items-center gap-1 text-xs text-warm-400">
                      <Clock className="w-3 h-3" />{scene.duration}秒
                    </span>
                  </div>
                  <p className="text-sm text-warm-600 italic truncate">"{scene.voiceover}"</p>
                </div>
                {/* 展开/折叠 */}
                <button
                  onClick={() => toggleScene(scene.id)}
                  className="text-warm-400 hover:text-warm-600 transition-colors flex-shrink-0"
                >
                  {isExpanded ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
                </button>
              </div>

              {/* 展开详情 */}
              {isExpanded && (
                <div className="px-4 pb-4 border-t border-warm-100 pt-3">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <span className="text-xs font-medium text-warm-500 block mb-1">画面描述</span>
                      <p className="text-sm text-warm-800">{scene.shot_description}</p>
                    </div>
                    <div>
                      <span className="text-xs font-medium text-warm-500 block mb-1">旁白文案</span>
                      <p className="text-sm text-warm-800 italic">"{scene.voiceover}"</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-4 mt-3 text-sm">
                    <span className="flex items-center gap-1 text-warm-600">
                      <span className="w-2 h-2 rounded-full bg-primary-400" />{scene.emotion}
                    </span>
                    <span className="flex items-center gap-1 text-warm-600">
                      <Music className="w-3 h-3" />{scene.bgm}
                    </span>
                    <span className="flex items-center gap-1 text-warm-600">
                      <ImageIcon className="w-3 h-3" />{scene.photo_id}
                    </span>
                  </div>
                </div>
              )}
            </div>
          )
        })}
      </div>

      {/* 汇总信息 + 生成按钮 */}
      <div className="card p-4">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center space-x-6 text-sm text-warm-600">
            <span className="flex items-center gap-1"><Video className="w-4 h-4" />场景数: <strong className="text-warm-800">{scenes.length}</strong></span>
            <span className="flex items-center gap-1"><Clock className="w-4 h-4" />总时长: <strong className="text-warm-800">{Math.floor(totalDuration / 60)}:{(totalDuration % 60).toString().padStart(2, '0')}</strong></span>
          </div>
        </div>
        
        {/* 两种生成方式 */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* AI视频生成 */}
          <button
            onClick={handleGenerate}
            disabled={scenes.length === 0}
            className="btn-primary flex flex-col items-center justify-center space-y-2 disabled:opacity-50 p-6"
          >
            <Film className="w-8 h-8" />
            <span className="font-semibold">AI 视频生成</span>
            <span className="text-xs opacity-80">智能动画，效果最佳</span>
            <span className="text-[10px] bg-white/20 px-2 py-0.5 rounded">真实人物可能受限</span>
          </button>
          
          {/* 照片动画 */}
          <button
            onClick={() => setLocalStatus('slideshow')}
            disabled={scenes.length === 0}
            className="btn-secondary flex flex-col items-center justify-center space-y-2 disabled:opacity-50 p-6"
          >
            <Image className="w-8 h-8" />
            <span className="font-semibold">照片动画</span>
            <span className="text-xs opacity-80">Ken Burns 效果 + 音乐</span>
            <span className="text-[10px] bg-primary-100 text-primary-700 px-2 py-0.5 rounded">支持所有照片</span>
          </button>
        </div>
      </div>
    </div>
  )
}
