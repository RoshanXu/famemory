import { useState } from 'react'
import { Sparkles, RefreshCw, GripVertical, Play, Clock, Music, Type, Wand2, ChevronDown, ChevronUp } from 'lucide-react'
import { Photo, Character, StoryScene } from '../types'

interface StoryEditorProps {
  photos: Photo[]
  characters: Character[]
  scenes: StoryScene[]
  onScenesChange: (scenes: StoryScene[]) => void
  onGenerateStory: (userRequirements?: string) => Promise<void>
  isGenerating: boolean
}

export default function StoryEditor({ 
  photos, 
  characters, 
  scenes, 
  onScenesChange,
  onGenerateStory,
  isGenerating
}: StoryEditorProps) {
  const [editingScene, setEditingScene] = useState<string | null>(null)
  const [storyStyle, setStoryStyle] = useState('warm_family')
  const [targetDuration, setTargetDuration] = useState(60)
  const [userRequirements, setUserRequirements] = useState('')
  const [showSettings, setShowSettings] = useState(false) // 故事设定折叠状态

  const storyStyles = [
    { id: 'warm_family', name: '温馨家庭', description: '温暖、感人的家庭故事风格' },
    { id: 'nostalgic', name: '怀旧回忆', description: '复古、怀旧的叙事风格' },
    { id: 'celebration', name: '欢乐庆祝', description: '欢快、喜庆的庆典风格' },
    { id: 'growth', name: '成长记录', description: '记录成长历程的励志风格' },
    { id: 'tribute', name: '致敬感恩', description: '深情、感恩的致敬风格' }
  ]

  const emotions = [
    '温馨', '感动', '欢乐', '怀念', '感恩', '骄傲', '幸福', '平静'
  ]

  const bgmStyles = [
    '轻柔钢琴', '温暖吉他', '弦乐四重奏', '怀旧民谣', '轻快流行', '深情大提琴'
  ]

  const updateScene = (sceneId: string, updates: Partial<StoryScene>) => {
    const updatedScenes = scenes.map(s => 
      s.id === sceneId ? { ...s, ...updates } : s
    )
    onScenesChange(updatedScenes)
  }

  const moveScene = (index: number, direction: 'up' | 'down') => {
    if (direction === 'up' && index === 0) return
    if (direction === 'down' && index === scenes.length - 1) return
    
    const newScenes = [...scenes]
    const targetIndex = direction === 'up' ? index - 1 : index + 1
    
    // Swap
    ;[newScenes[index], newScenes[targetIndex]] = [newScenes[targetIndex], newScenes[index]]
    
    // Update order
    newScenes.forEach((scene, idx) => {
      scene.order = idx
    })
    
    onScenesChange(newScenes)
  }

  const totalDuration = scenes.reduce((sum, s) => sum + s.duration, 0)

  const handleRegenerate = () => {
    setShowSettings(true) // 展开故事设定
    // 滚动到设定区域
    setTimeout(() => {
      document.getElementById('story-settings')?.scrollIntoView({ behavior: 'smooth' })
    }, 100)
  }

  const handleGenerate = async () => {
    await onGenerateStory(userRequirements)
    setShowSettings(false) // 生成完成后折叠设定
  }

  return (
    <div className="space-y-6">
      {/* 故事设定面板 - 可折叠 */}
      <div id="story-settings" className={`card overflow-hidden transition-all ${showSettings ? '' : 'border-l-4 border-l-primary-500'}`}>
        {/* 头部 - 始终显示 */}
        <button
          onClick={() => setShowSettings(!showSettings)}
          className="w-full p-4 flex items-center justify-between hover:bg-warm-50 transition-colors"
        >
          <div className="flex items-center space-x-3">
            <Wand2 className="w-5 h-5 text-primary-500" />
            <div className="text-left">
              <h3 className="font-semibold text-warm-800">故事设定</h3>
              <p className="text-sm text-warm-500">
                {showSettings ? '点击折叠' : (scenes.length > 0 ? '点击展开修改设定后重新生成' : '点击展开设置')}
              </p>
            </div>
          </div>
          {showSettings ? (
            <ChevronUp className="w-5 h-5 text-warm-400" />
          ) : (
            <ChevronDown className="w-5 h-5 text-warm-400" />
          )}
        </button>

        {/* 展开的内容 */}
        {showSettings && (
          <div className="p-4 pt-0 border-t border-warm-100">
            <div className="space-y-6 mt-4">
              {/* Story Style */}
              <div>
                <label className="block text-sm font-medium text-warm-700 mb-3">
                  选择故事风格
                </label>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                  {storyStyles.map((style) => (
                    <button
                      key={style.id}
                      onClick={() => setStoryStyle(style.id)}
                      className={`p-4 rounded-xl border-2 text-left transition-all ${
                        storyStyle === style.id
                          ? 'border-primary-500 bg-primary-50'
                          : 'border-warm-200 hover:border-warm-300'
                      }`}
                    >
                      <div className="font-medium text-warm-800 mb-1">{style.name}</div>
                      <div className="text-sm text-warm-500">{style.description}</div>
                    </button>
                  ))}
                </div>
              </div>

              {/* Target Duration */}
              <div>
                <label className="block text-sm font-medium text-warm-700 mb-3">
                  目标视频时长
                </label>
                <div className="flex items-center space-x-4">
                  <input
                    type="range"
                    min="30"
                    max="180"
                    step="15"
                    value={targetDuration}
                    onChange={(e) => setTargetDuration(Number(e.target.value))}
                    className="flex-1 h-2 bg-warm-200 rounded-lg appearance-none cursor-pointer accent-primary-500"
                  />
                  <span className="text-warm-800 font-medium w-20 text-right">
                    {targetDuration} 秒
                  </span>
                </div>
                <div className="flex justify-between text-xs text-warm-400 mt-1">
                  <span>30秒</span>
                  <span>3分钟</span>
                </div>
              </div>

              {/* User Requirements */}
              <div>
                <label className="block text-sm font-medium text-warm-700 mb-2">
                  生成要求（可选）
                </label>
                <textarea
                  value={userRequirements}
                  onChange={(e) => setUserRequirements(e.target.value)}
                  placeholder="告诉AI你对故事的期望，例如：重点突出父女之间的感情、用第一人称叙述、结尾要温馨感人..."
                  rows={3}
                  className="textarea-field text-sm"
                />
              </div>
            </div>
          </div>
        )}
      </div>

      {/* 生成按钮 - 始终显示在折叠面板外面 */}
      <div className="flex flex-col items-center space-y-3">
        {photos.length === 0 && (
          <p className="text-sm text-amber-600 bg-amber-50 px-4 py-2 rounded-lg">
            ⚠️ 请先在第一步上传至少一张照片，才能生成故事脚本
          </p>
        )}
        <button
          onClick={handleGenerate}
          disabled={isGenerating || photos.length === 0}
          className="btn-primary flex items-center space-x-2 disabled:opacity-50 text-lg px-8 py-4"
        >
          {isGenerating ? (
            <>
              <RefreshCw className="w-5 h-5 animate-spin" />
              <span>AI 正在创作故事...</span>
            </>
          ) : (
            <>
              <Sparkles className="w-5 h-5" />
              <span>{scenes.length > 0 ? '重新生成故事' : '生成故事脚本'}</span>
            </>
          )}
        </button>
      </div>

      {/* 生成的场景列表 - 有场景时显示 */}
      {scenes.length > 0 && (
        <>
          {/* Summary */}
          <div className="card p-4 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-6">
                <div className="flex items-center space-x-2">
                  <Clock className="w-5 h-5 text-warm-400" />
                  <span className="text-warm-700">
                    总时长: <span className="font-semibold">{Math.floor(totalDuration / 60)}:{(totalDuration % 60).toString().padStart(2, '0')}</span>
                  </span>
                </div>
                <div className="flex items-center space-x-2">
                  <Type className="w-5 h-5 text-warm-400" />
                  <span className="text-warm-700">
                    场景数: <span className="font-semibold">{scenes.length}</span>
                  </span>
                </div>
              </div>
              <button
                onClick={handleRegenerate}
                disabled={isGenerating}
                className="flex items-center space-x-2 text-primary-600 hover:text-primary-700 transition-colors"
              >
                <RefreshCw className={`w-4 h-4 ${isGenerating ? 'animate-spin' : ''}`} />
                <span>重新生成</span>
              </button>
            </div>
          </div>

          {/* Scene List */}
          <div className="space-y-4">
            {scenes.map((scene, index) => {
              const photo = photos.find((p, i) => (p.id || `photo-${i}`) === scene.photo_id)
              const isEditing = editingScene === scene.id

              return (
                <div 
                  key={scene.id} 
                  className={`card overflow-hidden transition-all ${isEditing ? 'ring-2 ring-primary-500' : ''}`}
                >
                  {/* Scene Header */}
                  <div className="flex items-center p-4 border-b border-warm-100">
                    <div className="flex items-center space-x-3 flex-1">
                      <div className="flex items-center space-x-1">
                        <button
                          onClick={() => moveScene(index, 'up')}
                          disabled={index === 0}
                          className="p-1 hover:bg-warm-100 rounded disabled:opacity-30"
                        >
                          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 15l7-7 7 7" />
                          </svg>
                        </button>
                        <button
                          onClick={() => moveScene(index, 'down')}
                          disabled={index === scenes.length - 1}
                          className="p-1 hover:bg-warm-100 rounded disabled:opacity-30"
                        >
                          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                          </svg>
                        </button>
                      </div>
                      <span className="w-8 h-8 bg-primary-100 text-primary-600 rounded-full flex items-center justify-center text-sm font-semibold">
                        {index + 1}
                      </span>
                      <div className="flex items-center space-x-2 text-sm text-warm-500">
                        <Clock className="w-4 h-4" />
                        <span>{scene.duration}秒</span>
                      </div>
                    </div>
                    <button
                      onClick={() => setEditingScene(isEditing ? null : scene.id)}
                      className="text-sm text-primary-600 hover:text-primary-700"
                    >
                      {isEditing ? '完成' : '编辑'}
                    </button>
                  </div>

                  {/* Scene Content */}
                  <div className="p-4">
                    <div className="flex gap-4">
                      {/* Photo Thumbnail */}
                      {photo && (
                        <div className="w-32 h-24 rounded-lg overflow-hidden flex-shrink-0">
                          <img
                            src={photo.url}
                            alt=""
                            className="w-full h-full object-cover"
                          />
                        </div>
                      )}

                      {/* Scene Details */}
                      <div className="flex-1 space-y-3">
                        {isEditing ? (
                          <>
                            <div>
                              <label className="text-xs font-medium text-warm-500 mb-1 block">画面描述</label>
                              <textarea
                                value={scene.shot_description}
                                onChange={(e) => updateScene(scene.id, { shot_description: e.target.value })}
                                rows={2}
                                className="textarea-field text-sm"
                              />
                            </div>
                            <div>
                              <label className="text-xs font-medium text-warm-500 mb-1 block">旁白文案</label>
                              <textarea
                                value={scene.voiceover}
                                onChange={(e) => updateScene(scene.id, { voiceover: e.target.value })}
                                rows={2}
                                className="textarea-field text-sm"
                              />
                            </div>
                            <div className="flex gap-4">
                              <div className="flex-1">
                                <label className="text-xs font-medium text-warm-500 mb-1 block">情感基调</label>
                                <select
                                  value={scene.emotion}
                                  onChange={(e) => updateScene(scene.id, { emotion: e.target.value })}
                                  className="input-field text-sm"
                                >
                                  {emotions.map(e => (
                                    <option key={e} value={e}>{e}</option>
                                  ))}
                                </select>
                              </div>
                              <div className="flex-1">
                                <label className="text-xs font-medium text-warm-500 mb-1 block">背景音乐</label>
                                <select
                                  value={scene.bgm}
                                  onChange={(e) => updateScene(scene.id, { bgm: e.target.value })}
                                  className="input-field text-sm"
                                >
                                  {bgmStyles.map(b => (
                                    <option key={b} value={b}>{b}</option>
                                  ))}
                                </select>
                              </div>
                              <div className="w-24">
                                <label className="text-xs font-medium text-warm-500 mb-1 block">时长(秒)</label>
                                <input
                                  type="number"
                                  min="3"
                                  max="15"
                                  value={scene.duration}
                                  onChange={(e) => updateScene(scene.id, { duration: Number(e.target.value) })}
                                  className="input-field text-sm"
                                />
                              </div>
                            </div>
                          </>
                        ) : (
                          <>
                            <div>
                              <span className="text-xs font-medium text-warm-500">画面描述</span>
                              <p className="text-warm-800 text-sm mt-1">{scene.shot_description}</p>
                            </div>
                            <div>
                              <span className="text-xs font-medium text-warm-500">旁白</span>
                              <p className="text-warm-800 text-sm mt-1 italic">"{scene.voiceover}"</p>
                            </div>
                            <div className="flex items-center gap-4 text-sm">
                              <span className="flex items-center gap-1 text-warm-600">
                                <span className="w-2 h-2 rounded-full bg-primary-400" />
                                {scene.emotion}
                              </span>
                              <span className="flex items-center gap-1 text-warm-600">
                                <Music className="w-3 h-3" />
                                {scene.bgm}
                              </span>
                            </div>
                          </>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        </>
      )}

    </div>
  )
}
