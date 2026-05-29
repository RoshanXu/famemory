import { useState } from 'react'
import { 
  Heart, 
  Image, 
  Video, 
  Sparkles, 
  ChevronRight, 
  ChevronLeft,
  User,
} from 'lucide-react'
import PhotoUpload from './components/PhotoUpload'
import StoryEditor from './components/StoryEditor'
import CharacterManager from './components/CharacterManager'
import VideoPreview from './components/VideoPreview'
import { ToastProvider, useToast } from './components/Toast'
import { Project, Photo, Character, StoryScene } from './types'

const API_BASE = 'http://localhost:8000'

function AppContent() {
  const { showToast } = useToast()
  const [currentStep, setCurrentStep] = useState(1)
  const [project, setProject] = useState<Project | null>(null)
  const [photos, setPhotos] = useState<Photo[]>([])
  const [characters, setCharacters] = useState<Character[]>([])
  const [storyScenes, setStoryScenes] = useState<StoryScene[]>([])
  const [isGenerating, setIsGenerating] = useState(false)
  const [isAutoDetecting, setIsAutoDetecting] = useState(false)
  
  // 视频生成相关状态
  const [videoTaskId, setVideoTaskId] = useState<string | null>(null)
  const [videoStatus, setVideoStatus] = useState<'idle' | 'generating' | 'completed' | 'failed'>('idle')
  const [videoProgress, setVideoProgress] = useState(0)
  const [videoUrl, setVideoUrl] = useState<string | null>(null)
  const [videoError, setVideoError] = useState<string | null>(null)
  const [pollCount, setPollCount] = useState(0)  // 轮询次数
  const [sceneStatuses, setSceneStatuses] = useState<Record<string, { status: string; video_url?: string; error?: string }>>({})  // 各场景状态

  const steps = [
    { id: 1, title: '上传照片', icon: Image },
    { id: 2, title: '人物设定', icon: User },
    { id: 3, title: '故事编辑', icon: Sparkles },
    { id: 4, title: '生成视频', icon: Video },
  ]

  // 确保项目存在，没有则自动创建
  const ensureProject = async (title?: string, description?: string): Promise<Project | null> => {
    if (project) return project

    try {
      const response = await fetch(`${API_BASE}/api/v1/projects`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          title: title || '未命名项目', 
          description: description || '',
          style: '温馨感人'
        })
      })
      const result = await response.json()
      
      if (result.code && result.code !== 0) {
        showToast('error', `创建项目失败: ${result.message}`)
        return null
      }
      
      const newProject: Project = {
        id: result.data.project_id,
        title: result.data.title,
        description: description || '',
        status: 'draft',
        created_at: result.data.created_at,
        updated_at: result.data.created_at
      }
      setProject(newProject)
      return newProject
    } catch (error) {
      console.error('创建项目失败:', error)
      showToast('error', '创建项目失败，请检查后端服务是否启动')
      return null
    }
  }

  const handleCreateProject = async (title: string, description: string) => {
    return await ensureProject(title, description)
  }

  const handlePhotosUpload = async (newPhotos: Photo[]) => {
    const proj = await ensureProject('未命名项目', '')
    if (!proj) return
    
    try {
      for (const photo of newPhotos) {
        const formData = new FormData()
        formData.append('file', photo.file)
        formData.append('description', photo.description || '')
        formData.append('story_text', photo.story_text || '')
        
        const response = await fetch(`${API_BASE}/api/v1/projects/${proj.id}/photos`, {
          method: 'POST',
          body: formData
        })
        const result = await response.json()
        if (result.code && result.code !== 0) {
          console.error('上传照片失败:', result.message)
        } else if (result.data) {
          // 更新照片对象，添加后端返回的 photo_id
          photo.photo_id = result.data.photo_id
          photo.url = result.data.url || photo.url
          console.log(`[DEBUG] 照片上传成功: photo_id=${result.data.photo_id}`)
        }
      }
      // 更新 photos 状态，确保 photo_id 被保存
      setPhotos([...newPhotos])
      showToast('success', `成功上传 ${newPhotos.length} 张照片`)
    } catch (error) {
      console.error('上传照片失败:', error)
      showToast('error', '上传照片失败')
    }
  }

  const handleGenerateStory = async (userRequirements?: string) => {
    const proj = await ensureProject()
    if (!proj) return

    if (photos.length === 0) {
      showToast('error', '请先上传至少一张照片')
      return
    }

    setIsGenerating(true)
    showToast('info', 'AI 正在创作故事，请稍候...')

    try {
      const response = await fetch(`${API_BASE}/api/v1/projects/${proj.id}/generate-story`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          style: 'warm_family',
          duration: 60,
          user_requirements: userRequirements || ''
        })
      })
      const result = await response.json()

      if (result.code && result.code !== 0) {
        showToast('error', `生成故事失败: ${result.message}`)
        return
      }

      // 适配后端返回的数据结构: { data: { scenes: [...] } }
      const scenes = result.data?.scenes || []
      if (scenes.length > 0) {
        const mappedScenes: StoryScene[] = scenes.map((s: any, index: number) => ({
          id: s.scene_id || `scene-${index}`,
          order: index,
          photo_id: s.photo_id || '',
          shot_description: s.shot_description || '',
          voiceover: s.voiceover || '',
          emotion: s.emotion || '温馨',
          bgm: s.bgm || '轻柔钢琴',
          duration: s.duration || 10
        }))
        setStoryScenes(mappedScenes)
        showToast('success', `故事生成成功！共 ${mappedScenes.length} 个场景`)
      } else {
        showToast('error', '故事生成结果为空，请检查照片描述是否完整')
      }
    } catch (error) {
      console.error('生成故事失败:', error)
      showToast('error', '生成故事失败，请检查网络连接')
    } finally {
      setIsGenerating(false)
    }
  }

  const handleGenerateVideo = async () => {
    const proj = await ensureProject()
    if (!proj) return
    
    if (storyScenes.length === 0) {
      showToast('error', '请先生成故事脚本')
      return
    }

    setVideoStatus('generating')
    setVideoProgress(0)
    setVideoError(null)
    showToast('info', '视频生成中，这可能需要几分钟...')

    try {
      const response = await fetch(`${API_BASE}/api/v1/projects/${proj.id}/generate-video`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          resolution: '1080p',
          aspect_ratio: '16:9'
        })
      })
      const result = await response.json()
      
      if (result.code && result.code !== 0) {
        showToast('error', `视频生成失败: ${result.message}`)
        setVideoStatus('failed')
        return
      }
      
      const taskId = result.data?.task_id
      if (!taskId) {
        showToast('error', '无法获取任务ID')
        setVideoStatus('failed')
        return
      }
      
      setVideoTaskId(taskId)
      showToast('success', '视频生成任务已提交，开始轮询状态...')
      
      // 轮询任务状态
      let currentPollCount = 0
      const pollInterval = setInterval(async () => {
        try {
          currentPollCount += 1
          setPollCount(currentPollCount)
          console.log(`[DEBUG] 轮询 #${currentPollCount} - taskId: ${taskId}`)
          const statusResponse = await fetch(`${API_BASE}/api/v1/tasks/${taskId}`)
          const statusResult = await statusResponse.json()
          console.log(`[DEBUG] 轮询 #${currentPollCount} 结果:`, statusResult)
          
          if (statusResult.code && statusResult.code !== 0) {
            clearInterval(pollInterval)
            setVideoStatus('failed')
            setVideoError(statusResult.message)
            return
          }
          
          const taskData = statusResult.data || {}
          const status = taskData.status
          const progress = taskData.progress || 0
          const sceneResults = taskData.scene_results || {}
          
          // 更新场景状态
          if (Object.keys(sceneResults).length > 0) {
            setSceneStatuses(sceneResults)
          }
          
          // progress 可能是 0-1 或 0-100，统一转为 0-1
          const normalizedProgress = progress > 1 ? progress / 100 : progress
          setVideoProgress(normalizedProgress)
          
          if (status === 'completed') {
            clearInterval(pollInterval)
            const videoUrl = taskData.video_url || taskData.video_urls?.[0]
            if (videoUrl) {
              setVideoUrl(videoUrl)
              setVideoStatus('completed')
              showToast('success', '视频生成完成！')
            } else {
              setVideoStatus('failed')
              setVideoError('未获取到视频URL')
            }
          } else if (status === 'failed') {
            clearInterval(pollInterval)
            setVideoStatus('failed')
            setVideoError(taskData.error_message || '生成失败')
            showToast('error', `视频生成失败: ${taskData.error_message}`)
          }
        } catch (error) {
          console.error('轮询任务状态失败:', error)
        }
      }, 5000) // 每5秒轮询一次
      
    } catch (error) {
      console.error('生成视频失败:', error)
      showToast('error', '生成视频失败，请检查网络连接')
      setVideoStatus('failed')
    }
  }

  const handleDetectCharacters = async () => {
    const proj = await ensureProject()
    if (!proj || photos.length === 0) return

    setIsAutoDetecting(true)
    showToast('info', '正在识别照片中的人物...')

    try {
      const response = await fetch(`${API_BASE}/api/v1/projects/${proj.id}/detect-characters`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      })
      const result = await response.json()

      if (result.code && result.code !== 0) {
        showToast('error', `人物识别失败: ${result.message}`)
        return
      }

      const detected = result.data?.characters || []
      const cgResults = result.data?.cg_results || []
      
      // 更新照片的CG风格图片URL
      if (cgResults.length > 0) {
        setPhotos(prevPhotos => prevPhotos.map(photo => {
          const cgInfo = cgResults.find((c: any) => c.photo_id === photo.photo_id)
          if (cgInfo?.cg_url) {
            return { ...photo, cg_style_url: cgInfo.cg_url }
          }
          return photo
        }))
        showToast('success', `已生成 ${cgResults.filter((c: any) => c.cg_url).length} 张CG风格图片`)
      }
      
      if (detected.length > 0) {
        // 自动确认所有识别到的人物
        const newCharacters: Character[] = detected.map((d: any) => ({
          id: Date.now().toString() + Math.random().toString(36).slice(2, 6),
          name: d.name,
          relationship: d.suggested_relationship || '其他',
          photo_ids: d.appearances || []
        }))
        setCharacters(newCharacters)
        showToast('success', `识别到 ${detected.length} 个人物`)
      } else {
        showToast('info', '未识别到人物，可手动添加')
      }
    } catch (error) {
      console.error('人物识别失败:', error)
      showToast('error', '人物识别失败')
    } finally {
      setIsAutoDetecting(false)
    }
  }

  const nextStep = async () => {
    if (currentStep >= steps.length) return
    
    // 从照片上传进入人物设定时，自动识别人物
    if (currentStep === 1 && photos.length > 0) {
      setCurrentStep(2)
      await handleDetectCharacters()
    }
    // 从人物设定进入故事编辑时，自动生成故事
    else if (currentStep === 2 && photos.length > 0) {
      setCurrentStep(3)
      await handleGenerateStory()
    } else {
      setCurrentStep(currentStep + 1)
    }
  }

  const prevStep = () => {
    if (currentStep > 1) {
      setCurrentStep(currentStep - 1)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-warm-50 via-white to-primary-50/30">
      {/* Header */}
      <header className="sticky top-0 z-50 glass-effect border-b border-warm-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center space-x-3">
              <div className="w-10 h-10 bg-gradient-to-br from-primary-500 to-primary-600 rounded-xl flex items-center justify-center shadow-lg shadow-primary-500/25">
                <Heart className="w-5 h-5 text-white" />
              </div>
              <span className="text-xl font-bold text-warm-800">
                FaMemory
              </span>
            </div>
            <nav className="hidden md:flex items-center space-x-8">
              <a href="#" className="text-warm-600 hover:text-primary-600 transition-colors">我的项目</a>
              <a href="#" className="text-warm-600 hover:text-primary-600 transition-colors">模板库</a>
              <a href="#" className="text-warm-600 hover:text-primary-600 transition-colors">帮助</a>
            </nav>
          </div>
        </div>
      </header>

      {/* Progress Steps */}
      <div className="bg-white border-b border-warm-200">
        <div className="max-w-4xl mx-auto px-4 py-6">
          <div className="flex items-center justify-between">
            {steps.map((step, index) => {
              const Icon = step.icon
              return (
                <div key={step.id} className="flex items-center">
                  <button
                    onClick={() => setCurrentStep(step.id)}
                    className="flex flex-col items-center group"
                  >
                    <div className={`step-indicator ${
                      currentStep === step.id ? 'active' :
                      currentStep > step.id ? 'completed' : 'pending'
                    }`}>
                      <Icon className="w-5 h-5" />
                    </div>
                    <span className={`mt-2 text-sm font-medium ${
                      currentStep === step.id ? 'text-primary-600' :
                      currentStep > step.id ? 'text-warm-700' : 'text-warm-400'
                    }`}>
                      {step.title}
                    </span>
                  </button>
                  {index < steps.length - 1 && (
                    <div className={`w-24 h-0.5 mx-4 ${
                      currentStep > step.id ? 'bg-primary-500' : 'bg-warm-200'
                    }`} />
                  )}
                </div>
              )
            })}
          </div>
        </div>
      </div>

      {/* Main Content */}
      <main className="max-w-6xl mx-auto px-4 py-8 pb-24">
        {/* Step 1: Photo Upload */}
        {currentStep === 1 && (
          <div className="animate-fade-in">
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-warm-800 mb-3">
                上传珍贵的家庭照片
              </h1>
              <p className="text-warm-600 max-w-2xl mx-auto">
                选择 1-10 张照片，每张照片都可以配上文字或语音描述。
                我们的 AI 会将这些珍贵的回忆编织成一个温暖的故事。
              </p>
            </div>
            <PhotoUpload 
              photos={photos}
              onPhotosChange={setPhotos}
              onUpload={handlePhotosUpload}
              project={project}
              onCreateProject={handleCreateProject}
            />
          </div>
        )}

        {/* Step 2: Character Management */}
        {currentStep === 2 && (
          <div className="animate-fade-in">
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-warm-800 mb-3">
                设定故事中的人物
              </h1>
              <p className="text-warm-600 max-w-2xl mx-auto">
                识别照片中的人物，为他们添加名字和关系。
                你还可以上传亲人的声音样本，让TA来为故事配音。
              </p>
            </div>
            <CharacterManager 
              photos={photos}
              characters={characters}
              onCharactersChange={setCharacters}
              projectId={project?.id}
              isAutoDetecting={isAutoDetecting}
            />
          </div>
        )}

        {/* Step 3: Story Editor */}
        {currentStep === 3 && (
          <div className="animate-fade-in">
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-warm-800 mb-3">
                编辑你的故事
              </h1>
              <p className="text-warm-600 max-w-2xl mx-auto">
                AI 已根据你的照片和描述生成了一个故事大纲。
                你可以调整场景顺序、修改旁白文案，让故事更符合你的心意。
              </p>
            </div>
            <StoryEditor 
              photos={photos}
              characters={characters}
              scenes={storyScenes}
              onScenesChange={setStoryScenes}
              onGenerateStory={handleGenerateStory}
              isGenerating={isGenerating}
            />
          </div>
        )}

        {/* Step 4: Video Preview */}
        {currentStep === 4 && (
          <div className="animate-fade-in">
            <div className="text-center mb-8">
              <h1 className="text-3xl font-bold text-warm-800 mb-3">
                生成并预览视频
              </h1>
              <p className="text-warm-600 max-w-2xl mx-auto">
                一切准备就绪！点击生成按钮，AI 将为你创作一个独特的回忆视频。
                生成完成后，你可以下载或分享给家人朋友。
              </p>
            </div>
            <VideoPreview 
              project={project}
              scenes={storyScenes}
              photos={photos}
              onGenerateVideo={handleGenerateVideo}
              videoStatus={videoStatus}
              videoProgress={videoProgress}
              videoUrl={videoUrl}
              videoError={videoError}
              pollCount={pollCount}
              sceneStatuses={sceneStatuses}
              onResetVideo={() => {
                setVideoStatus('idle')
                setVideoProgress(0)
                setVideoUrl(null)
                setVideoError(null)
                setPollCount(0)
                setSceneStatuses({})
              }}
            />
          </div>
        )}
      </main>

      {/* Navigation Buttons */}
      <div className="fixed bottom-0 left-0 right-0 bg-white border-t border-warm-200 py-4 z-40">
        <div className="max-w-6xl mx-auto px-4 flex justify-between">
          <button
            onClick={prevStep}
            disabled={currentStep === 1}
            className="btn-secondary flex items-center space-x-2 disabled:opacity-50"
          >
            <ChevronLeft className="w-5 h-5" />
            <span>上一步</span>
          </button>
          <button
            onClick={nextStep}
            disabled={currentStep === steps.length}
            className="btn-primary flex items-center space-x-2 disabled:opacity-50"
          >
            <span>{currentStep === steps.length ? '完成' : '下一步'}</span>
            <ChevronRight className="w-5 h-5" />
          </button>
        </div>
      </div>
    </div>
  )
}

function App() {
  return (
    <ToastProvider>
      <AppContent />
    </ToastProvider>
  )
}

export default App
