import { useState, useEffect, useRef, useCallback } from 'react'
import { Play, Pause, Volume2, VolumeX, Download, Music, X, ZoomIn } from 'lucide-react'
import { StoryScene, Photo } from '../types'

interface PhotoSlideshowProps {
  scenes: StoryScene[]
  photos: Photo[]
  bgmUrl?: string
  onComplete?: () => void
}

export default function PhotoSlideshow({ scenes, photos, bgmUrl, onComplete }: PhotoSlideshowProps) {
  const [currentIndex, setCurrentIndex] = useState(0)
  const [isPlaying, setIsPlaying] = useState(false)
  const [isMuted, setIsMuted] = useState(false)
  const [progress, setProgress] = useState(0)
  const [showNarration, setShowNarration] = useState(true)
  const [photoAspect, setPhotoAspect] = useState<number>(16/9) // 默认16:9
  const [lightboxImage, setLightboxImage] = useState<string | null>(null)  // 大图查看器
  
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const containerRef = useRef<HTMLDivElement | null>(null)
  const progressInterval = useRef<NodeJS.Timeout | null>(null)

  const currentScene = scenes[currentIndex]
  const currentPhoto = photos.find(p => (p.photo_id || p.id) === currentScene?.photo_id)
  const totalDuration = scenes.reduce((sum, s) => sum + (s.duration || 8), 0)

  // 获取照片URL - 必须在useEffect之前定义
  const getPhotoUrl = useCallback((photo: Photo | undefined) => {
    if (!photo) return ''
    return photo.url || URL.createObjectURL(photo.file)
  }, [])

  // 获取分镜图URL
  const getStoryboardUrl = useCallback((scene: StoryScene) => {
    // 优先使用后端返回的路径
    if (scene.storyboard_image) {
      return scene.storyboard_image
    }
    if (scene.storyboard_local_path) {
      return `/uploads/${scene.storyboard_local_path.split('uploads/')[1] || scene.storyboard_local_path}`
    }
    return null
  }, [])

  // 获取当前场景显示的图片URL（优先分镜图）
  const getCurrentImageUrl = useCallback(() => {
    if (!currentScene) return null
    
    // 优先显示分镜图
    const storyboardUrl = getStoryboardUrl(currentScene)
    if (storyboardUrl) {
      return storyboardUrl
    }
    
    // 退而使用原图
    if (currentPhoto) {
      return getPhotoUrl(currentPhoto)
    }
    
    return null
  }, [currentScene, currentPhoto, getPhotoUrl, getStoryboardUrl])

  // 加载照片获取实际尺寸
  useEffect(() => {
    const imageUrl = getCurrentImageUrl()
    if (!imageUrl) return
    
    const img = new Image()
    img.onload = () => {
      const aspect = img.width / img.height
      setPhotoAspect(aspect)
    }
    img.src = imageUrl
  }, [getCurrentImageUrl])

  // 播放/暂停
  const togglePlay = useCallback(() => {
    setIsPlaying(prev => !prev)
  }, [])

  // 静音切换
  const toggleMute = useCallback(() => {
    setIsMuted(prev => !prev)
    if (audioRef.current) {
      audioRef.current.muted = !isMuted
    }
  }, [isMuted])

  // 跳转到指定场景
  const goToScene = useCallback((index: number) => {
    if (index >= 0 && index < scenes.length) {
      setCurrentIndex(index)
      setProgress(0)
    }
  }, [scenes.length])

  // 自动播放逻辑
  useEffect(() => {
    if (!isPlaying || !currentScene) return

    const sceneDuration = (currentScene.duration || 8) * 1000
    const startTime = Date.now()

    progressInterval.current = setInterval(() => {
      const elapsed = Date.now() - startTime
      const sceneProgress = Math.min(elapsed / sceneDuration, 1)
      setProgress(sceneProgress)

      if (elapsed >= sceneDuration) {
        // 场景结束，进入下一个
        if (currentIndex < scenes.length - 1) {
          setCurrentIndex(prev => prev + 1)
          setProgress(0)
        } else {
          // 全部结束
          setIsPlaying(false)
          onComplete?.()
        }
      }
    }, 50)

    return () => {
      if (progressInterval.current) {
        clearInterval(progressInterval.current)
      }
    }
  }, [isPlaying, currentIndex, currentScene, scenes.length, onComplete])

  // 背景音乐
  useEffect(() => {
    if (!bgmUrl || !audioRef.current) return
    
    if (isPlaying) {
      audioRef.current.play().catch(() => {
        // 自动播放被阻止
      })
    } else {
      audioRef.current.pause()
    }
  }, [isPlaying, bgmUrl])

  if (scenes.length === 0) {
    return (
      <div className="card p-8 text-center">
        <p className="text-warm-600">暂无场景数据</p>
      </div>
    )
  }

  const currentImageUrl = getCurrentImageUrl()

  return (
    <div className="space-y-4">
      {/* 大图查看器 */}
      {lightboxImage && (
        <div 
          className="fixed inset-0 z-50 bg-black/90 flex items-center justify-center p-4"
          onClick={() => setLightboxImage(null)}
        >
          <button
            onClick={() => setLightboxImage(null)}
            className="absolute top-4 right-4 p-2 text-white hover:text-gray-300 transition-colors"
          >
            <X className="w-8 h-8" />
          </button>
          <img 
            src={lightboxImage}
            alt="分镜图大图"
            className="max-w-full max-h-full object-contain rounded-lg"
            onClick={(e) => e.stopPropagation()}
          />
          <div className="absolute bottom-4 left-1/2 -translate-x-1/2 text-white/70 text-sm">
            点击任意区域关闭
          </div>
        </div>
      )}

      {/* 主播放器 */}
      <div 
        ref={containerRef}
        className="relative bg-black rounded-2xl overflow-hidden mx-auto"
        style={{ 
          maxWidth: '100%',
          maxHeight: '70vh',
          aspectRatio: `${photoAspect}`
        }}
      >
        {/* 照片 - Ken Burns 效果 */}
        {currentImageUrl && (
          <div 
            className="absolute inset-0 transition-transform duration-1000 ease-out"
            style={{
              transform: isPlaying 
                ? `scale(1.1) translate(${(progress - 0.5) * 5}%, ${(progress - 0.5) * 3}%)`
                : 'scale(1.05)',
              transitionDuration: isPlaying ? `${(currentScene?.duration || 8)}s` : '0.5s'
            }}
          >
            <img 
              src={currentImageUrl}
              alt=""
              className="w-full h-full object-contain"
            />
          </div>
        )}

        {/* 分镜图标识 */}
        {currentScene?.storyboard_image && (
          <div className="absolute top-4 right-4 px-2 py-1 bg-primary-500/80 text-white text-xs rounded-md flex items-center gap-1">
            <ZoomIn className="w-3 h-3" />
            分镜图
          </div>
        )}

        {/* 点击查看大图按钮 */}
        {currentImageUrl && (
          <button
            onClick={() => setLightboxImage(currentImageUrl)}
            className="absolute top-4 left-4 p-2 bg-black/50 text-white rounded-full hover:bg-black/70 transition-colors opacity-0 hover:opacity-100 group-hover:opacity-100"
            style={{ opacity: 0.7 }}
          >
            <ZoomIn className="w-5 h-5" />
          </button>
        )}

        {/* 渐变遮罩 */}
        <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-black/20" />

        {/* 旁白文字 */}
        {showNarration && currentScene?.voiceover && (
          <div className="absolute bottom-0 left-0 right-0 p-6 md:p-8">
            <p className="text-white text-lg md:text-xl leading-relaxed text-center drop-shadow-lg">
              "{currentScene.voiceover}"
            </p>
            {currentScene.emotion && (
              <p className="text-white/70 text-sm text-center mt-2">
                {currentScene.emotion}
              </p>
            )}
          </div>
        )}

        {/* 场景指示器 */}
        <div className="absolute top-4 left-4 right-4 flex gap-1">
          {scenes.map((_, idx) => (
            <div 
              key={idx}
              className="h-1 flex-1 rounded-full overflow-hidden bg-white/30"
            >
              <div 
                className="h-full bg-white transition-all duration-100"
                style={{ 
                  width: idx < currentIndex ? '100%' : 
                         idx === currentIndex ? `${progress * 100}%` : '0%'
                }}
              />
            </div>
          ))}
        </div>

        {/* 播放控制 */}
        <div className="absolute bottom-4 right-4 flex items-center gap-2">
          <button
            onClick={toggleMute}
            className="p-2 rounded-full bg-black/50 text-white hover:bg-black/70 transition-colors"
          >
            {isMuted ? <VolumeX className="w-5 h-5" /> : <Volume2 className="w-5 h-5" />}
          </button>
          <button
            onClick={togglePlay}
            className="p-3 rounded-full bg-primary-500 text-white hover:bg-primary-600 transition-colors"
          >
            {isPlaying ? <Pause className="w-6 h-6" /> : <Play className="w-6 h-6" />}
          </button>
        </div>

        {/* 背景音乐 */}
        {bgmUrl && (
          <audio 
            ref={audioRef}
            src={bgmUrl}
            loop
            muted={isMuted}
          />
        )}
      </div>

      {/* 控制栏 */}
      <div className="card p-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <span className="text-sm text-warm-600">
              {currentIndex + 1} / {scenes.length}
            </span>
            <span className="text-sm text-warm-400">
              {Math.floor(totalDuration / 60)}:{(totalDuration % 60).toString().padStart(2, '0')}
            </span>
          </div>
          
          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowNarration(!showNarration)}
              className={`px-3 py-1.5 rounded-lg text-sm transition-colors ${
                showNarration 
                  ? 'bg-primary-100 text-primary-700' 
                  : 'bg-warm-100 text-warm-600'
              }`}
            >
              旁白
            </button>
            <button
              onClick={() => {
                // 导出视频（使用 MediaRecorder 录制 Canvas）
                alert('视频导出功能开发中，请先使用录屏工具录制')
              }}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-warm-100 text-warm-700 rounded-lg text-sm hover:bg-warm-200 transition-colors"
            >
              <Download className="w-4 h-4" />
              导出
            </button>
          </div>
        </div>

        {/* 场景缩略图 */}
        <div className="flex gap-2 mt-4 overflow-x-auto pb-2">
          {scenes.map((scene, idx) => {
            const photo = photos.find(p => (p.photo_id || p.id) === scene.photo_id)
            const thumbnailUrl = getStoryboardUrl(scene) || (photo ? getPhotoUrl(photo) : null)
            
            return (
              <button
                key={scene.id}
                onClick={() => goToScene(idx)}
                className={`flex-shrink-0 relative w-20 h-14 rounded-lg overflow-hidden ${
                  idx === currentIndex ? 'ring-2 ring-primary-500' : 'opacity-60'
                }`}
              >
                {thumbnailUrl && (
                  <>
                    <img 
                      src={thumbnailUrl}
                      alt=""
                      className="w-full h-full object-cover"
                    />
                    {/* 分镜图标记 */}
                    {scene.storyboard_image && (
                      <div className="absolute top-0.5 left-0.5 px-1 py-0.5 bg-primary-500 text-white text-[8px] rounded">
                        分镜
                      </div>
                    )}
                  </>
                )}
                <span className="absolute bottom-0.5 right-0.5 text-[10px] text-white bg-black/50 px-1 rounded">
                  {scene.duration}s
                </span>
              </button>
            )
          })}
        </div>
      </div>
    </div>
  )
}
