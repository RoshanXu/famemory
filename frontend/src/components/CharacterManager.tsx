import { useState } from 'react'
import { User, Mic, Plus, X, Users, Volume2, Loader2, RefreshCw, Wand2, Pencil, Check, ChevronDown, ChevronUp } from 'lucide-react'
import { Photo, Character, CharacterBranch } from '../types'
import { useToast } from './Toast'

interface CharacterManagerProps {
  photos: Photo[]
  characters: Character[]
  onCharactersChange: (characters: Character[]) => void
  projectId?: string
  isAutoDetecting?: boolean
}

// 后端返回的识别结果结构
interface DetectedBranch {
  label: string
  photo_ids: string[]
  features: string
}

interface DetectedCharacter {
  name: string
  gender?: string
  suggested_relationship: string
  branches: DetectedBranch[]
}

export default function CharacterManager({ 
  photos, 
  characters, 
  onCharactersChange,
  projectId,
  isAutoDetecting = false
}: CharacterManagerProps) {
  const { showToast } = useToast()
  const [showAddModal, setShowAddModal] = useState(false)
  const [isDetecting, setIsDetecting] = useState(false)
  const [detectedCharacters, setDetectedCharacters] = useState<DetectedCharacter[]>([])
  const [photoDescriptions, setPhotoDescriptions] = useState<{photo_id: string, description: string, auto_generated: boolean}[]>([])
  const [newCharacter, setNewCharacter] = useState<Partial<Character>>({
    name: '',
    description: '',
    relationship: '',
    photo_ids: [],
    branches: []
  })
  const [recordingCharacter, setRecordingCharacter] = useState<string | null>(null)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editName, setEditName] = useState('')
  const [editDesc, setEditDesc] = useState('')
  const [expandedChars, setExpandedChars] = useState<Set<string>>(new Set())

  // 自动识别人物
  const handleDetectCharacters = async () => {
    if (!projectId) {
      showToast('error', '请先创建项目')
      return
    }
    if (photos.length === 0) {
      showToast('error', '请先上传照片')
      return
    }

    setIsDetecting(true)
    showToast('info', '正在分析照片内容...')

    try {
      const response = await fetch(`http://localhost:8000/api/v1/projects/${projectId}/detect-characters`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
      })
      const result = await response.json()

      if (result.code && result.code !== 0) {
        showToast('error', `识别失败: ${result.message}`)
        return
      }

      const detected = result.data?.characters || []
      const descriptions = result.data?.photo_descriptions || []
      
      setPhotoDescriptions(descriptions)
      setDetectedCharacters(detected)
      
      if (detected.length > 0) {
        showToast('success', `识别到 ${detected.length} 个人物`)
      } else {
        showToast('info', '未识别到人物，可手动添加')
      }
    } catch (error) {
      console.error('人物识别失败:', error)
      showToast('error', '人物识别失败')
    } finally {
      setIsDetecting(false)
    }
  }

  // 确认识别的人物（包含年龄段分支）- 调用后端API保存
  const confirmDetectedCharacter = async (detected: DetectedCharacter) => {
    const branches: CharacterBranch[] = (detected.branches || []).map((b, idx) => ({
      id: `${Date.now()}_branch_${idx}`,
      label: b.label,
      photo_ids: b.photo_ids || [],
      description: b.features || ''
    }))

    const photoIds = branches.flatMap(b => b.photo_ids)

    const character: Character = {
      id: Date.now().toString(),
      name: detected.name,
      description: [detected.gender, detected.suggested_relationship].filter(Boolean).join('，'),
      relationship: detected.suggested_relationship || '其他',
      photo_ids: photoIds,
      branches: branches,
      avatar: photos.find(p => branches[0]?.photo_ids.includes(p.id || ''))?.url
    }

    // 调用后端API保存人物
    if (projectId) {
      try {
        const response = await fetch(`http://localhost:8000/api/v1/projects/${projectId}/characters`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            name: character.name,
            description: character.description,
            relationships: [character.relationship],
            consistent_traits: character.description ? [character.description] : [],
            photo_ids: character.photo_ids,
            branches: character.branches
          })
        })
        const result = await response.json()
        if (result.code && result.code !== 0) {
          showToast('error', `保存人物失败: ${result.message}`)
          return
        }
      } catch (error) {
        console.error('保存人物失败:', error)
        showToast('error', '保存人物失败')
        return
      }
    }
    
    onCharactersChange([...characters, character])
    setDetectedCharacters(detectedCharacters.filter(c => c.name !== detected.name))
    showToast('success', `已添加人物: ${detected.name}`)
  }

  const ignoreDetectedCharacter = (name: string) => {
    setDetectedCharacters(detectedCharacters.filter(c => c.name !== name))
  }

  const addCharacter = () => {
    if (!newCharacter.name) return
    
    const character: Character = {
      id: Date.now().toString(),
      name: newCharacter.name,
      description: newCharacter.description || '',
      relationship: newCharacter.relationship || '其他',
      photo_ids: newCharacter.photo_ids || [],
      branches: newCharacter.branches || []
    }
    
    onCharactersChange([...characters, character])
    setNewCharacter({ name: '', description: '', relationship: '', photo_ids: [], branches: [] })
    setShowAddModal(false)
    showToast('success', `已添加人物: ${newCharacter.name}`)
  }

  const removeCharacter = (id: string) => {
    onCharactersChange(characters.filter(c => c.id !== id))
  }

  const startEdit = (character: Character) => {
    setEditingId(character.id)
    setEditName(character.name)
    setEditDesc(character.description || '')
  }

  const saveEdit = (id: string) => {
    const updated = characters.map(c =>
      c.id === id ? { ...c, name: editName, description: editDesc } : c
    )
    onCharactersChange(updated)
    setEditingId(null)
    showToast('success', '人物信息已更新')
  }

  const toggleExpand = (charId: string) => {
    const newSet = new Set(expandedChars)
    if (newSet.has(charId)) {
      newSet.delete(charId)
    } else {
      newSet.add(charId)
    }
    setExpandedChars(newSet)
  }

  const startVoiceRecording = (characterId: string) => {
    setRecordingCharacter(characterId)
  }

  const relationships = [
    '父亲', '母亲', '爷爷', '奶奶', '外公', '外婆',
    '丈夫', '妻子', '儿子', '女儿', '哥哥', '姐姐',
    '弟弟', '妹妹', '朋友', '其他'
  ]

  return (
    <div className="space-y-6">
      {/* Auto Detect Section */}
      <div className="card p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-warm-800 flex items-center">
            <Wand2 className="w-5 h-5 mr-2 text-primary-500" />
            自动识别人物
          </h3>
          <button
            onClick={handleDetectCharacters}
            disabled={isDetecting || isAutoDetecting || photos.length === 0}
            className="btn-primary flex items-center space-x-2 disabled:opacity-50 text-sm py-2"
          >
            {isDetecting || isAutoDetecting ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>识别中...</span>
              </>
            ) : characters.length > 0 ? (
              <>
                <RefreshCw className="w-4 h-4" />
                <span>重新识别</span>
              </>
            ) : (
              <>
                <Wand2 className="w-4 h-4" />
                <span>开始识别</span>
              </>
            )}
          </button>
        </div>
        
        {photos.length === 0 && (
          <p className="text-sm text-warm-500">
            请先在第一步上传照片，才能识别照片中的人物
          </p>
        )}

        {/* Photo Descriptions */}
        {photoDescriptions.length > 0 && (
          <div className="mb-4 p-4 bg-warm-50 rounded-lg">
            <p className="text-sm font-medium text-warm-700 mb-2">照片内容识别：</p>
            <div className="space-y-1">
              {photoDescriptions.map((pd) => (
                <p key={pd.photo_id} className="text-sm text-warm-600">
                  <span className="font-medium">{pd.photo_id}:</span> {pd.description}
                  {pd.auto_generated && <span className="text-xs text-primary-500 ml-1">(AI生成)</span>}
                </p>
              ))}
            </div>
          </div>
        )}

        {/* Detected Characters - 待确认 */}
        {detectedCharacters.length > 0 && (
          <div className="mt-4 space-y-3">
            <p className="text-sm text-warm-600">识别到以下人物，请确认：</p>
            {detectedCharacters.map((detected, index) => (
              <div key={index} className="p-4 bg-primary-50 rounded-lg">
                <div className="flex items-start justify-between mb-2">
                  <div>
                    <span className="font-semibold text-warm-800 text-base">{detected.name}</span>
                    <span className="text-sm text-primary-600 ml-2">
                      {detected.suggested_relationship}
                    </span>
                    {detected.gender && (
                      <span className="text-sm text-warm-500 ml-2">({detected.gender})</span>
                    )}
                  </div>
                  <div className="flex space-x-2">
                    <button
                      onClick={() => confirmDetectedCharacter(detected)}
                      className="px-3 py-1 bg-primary-500 text-white text-sm rounded-lg hover:bg-primary-600"
                    >
                      确认
                    </button>
                    <button
                      onClick={() => ignoreDetectedCharacter(detected.name)}
                      className="px-3 py-1 bg-warm-200 text-warm-600 text-sm rounded-lg hover:bg-warm-300"
                    >
                      忽略
                    </button>
                  </div>
                </div>
                {/* 显示年龄段分支 */}
                {detected.branches && detected.branches.length > 0 && (
                  <div className="mt-2 space-y-1">
                    {detected.branches.map((branch, bidx) => (
                      <div key={bidx} className="text-sm text-warm-600 pl-3 border-l-2 border-primary-300">
                        <span className="font-medium">{branch.label}:</span> {branch.features}
                        <span className="text-xs text-warm-400 ml-2">({branch.photo_ids?.length || 0}张照片)</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Character List */}
      {characters.length === 0 && detectedCharacters.length === 0 && (
        <div className="card p-12 text-center">
          <div className="w-20 h-20 bg-warm-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <Users className="w-10 h-10 text-warm-400" />
          </div>
          <h3 className="text-lg font-medium text-warm-800 mb-2">
            还没有添加人物
          </h3>
          <p className="text-warm-500 mb-6">
            点击上方"开始识别"自动分析照片中的人物，或手动添加
          </p>
          <button
            onClick={() => setShowAddModal(true)}
            className="btn-primary inline-flex items-center space-x-2"
          >
            <Plus className="w-5 h-5" />
            <span>手动添加人物</span>
          </button>
        </div>
      )}

      {(characters.length > 0 || detectedCharacters.length > 0) && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {characters.map((character) => {
              const isEditing = editingId === character.id
              const isExpanded = expandedChars.has(character.id)
              const hasBranches = character.branches && character.branches.length > 0
              
              return (
                <div key={character.id} className="card p-6">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center space-x-3 flex-1">
                      {/* 头像 */}
                      <div className="w-12 h-12 rounded-full flex-shrink-0 overflow-hidden bg-primary-100">
                        {character.avatar ? (
                          <img src={character.avatar} alt={character.name} className="w-full h-full object-cover" />
                        ) : (
                          <User className="w-6 h-6 text-primary-500 m-3" />
                        )}
                      </div>
                      
                      {isEditing ? (
                        <div className="flex-1 space-y-2">
                          <input
                            type="text"
                            value={editName}
                            onChange={(e) => setEditName(e.target.value)}
                            className="input-field text-sm py-1"
                            placeholder="人物名称"
                          />
                          <input
                            type="text"
                            value={editDesc}
                            onChange={(e) => setEditDesc(e.target.value)}
                            className="input-field text-sm py-1"
                            placeholder="人物描述"
                          />
                        </div>
                      ) : (
                        <div className="flex-1 min-w-0">
                          <h4 className="font-semibold text-warm-800">{character.name}</h4>
                          <span className="text-sm text-warm-500">{character.relationship}</span>
                          {character.description && (
                            <p className="text-sm text-warm-600 mt-1 truncate">{character.description}</p>
                          )}
                        </div>
                      )}
                    </div>
                    <div className="flex items-center space-x-1 ml-2">
                      {isEditing ? (
                        <button
                          onClick={() => saveEdit(character.id)}
                          className="p-1.5 text-green-600 hover:bg-green-50 rounded-lg transition-colors"
                        >
                          <Check className="w-4 h-4" />
                        </button>
                      ) : (
                        <button
                          onClick={() => startEdit(character)}
                          className="p-1.5 text-warm-400 hover:text-primary-600 hover:bg-primary-50 rounded-lg transition-colors"
                        >
                          <Pencil className="w-4 h-4" />
                        </button>
                      )}
                      <button
                        onClick={() => removeCharacter(character.id)}
                        className="p-1.5 text-warm-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    </div>
                  </div>

                  {/* 年龄段分支 */}
                  {hasBranches && (
                    <div className="mb-4">
                      <button
                        onClick={() => toggleExpand(character.id)}
                        className="flex items-center space-x-1 text-sm text-primary-600 hover:text-primary-700"
                      >
                        {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                        <span>年龄段变化 ({character.branches!.length})</span>
                      </button>
                      
                      {isExpanded && (
                        <div className="mt-2 space-y-2">
                          {character.branches!.map((branch) => (
                            <div key={branch.id} className="p-2 bg-warm-50 rounded-lg">
                              <div className="flex items-center space-x-2">
                                <span className="text-sm font-medium text-warm-700">{branch.label}</span>
                                <span className="text-xs text-warm-500">({branch.photo_ids.length}张照片)</span>
                              </div>
                              {branch.description && (
                                <p className="text-xs text-warm-600 mt-1">{branch.description}</p>
                              )}
                              {/* 分支关联的照片缩略图 */}
                              <div className="flex space-x-1 mt-2">
                                {branch.photo_ids.slice(0, 3).map((pid, idx) => {
                                  const photo = photos.find((p, i) => (p.id || `photo-${i}`) === pid)
                                  return photo ? (
                                    <div key={idx} className="w-8 h-8 rounded overflow-hidden">
                                      <img src={photo.url} alt="" className="w-full h-full object-cover" />
                                    </div>
                                  ) : null
                                })}
                                {branch.photo_ids.length > 3 && (
                                  <div className="w-8 h-8 bg-warm-200 rounded flex items-center justify-center text-xs text-warm-500">
                                    +{branch.photo_ids.length - 3}
                                  </div>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Voice Cloning Status */}
                  <div className="space-y-3">
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-warm-600">声音克隆</span>
                      {character.voice_id ? (
                        <span className="flex items-center text-green-600">
                          <Volume2 className="w-4 h-4 mr-1" />
                          已设置
                        </span>
                      ) : (
                        <span className="text-warm-400">未设置</span>
                      )}
                    </div>
                    
                    <button
                      onClick={() => startVoiceRecording(character.id)}
                      className="w-full flex items-center justify-center space-x-2 px-4 py-2 border border-warm-300 rounded-lg hover:bg-warm-50 transition-colors text-sm"
                    >
                      <Mic className="w-4 h-4" />
                      <span>{character.voice_id ? '重新录制' : '录制声音样本'}</span>
                    </button>
                  </div>
                </div>
              )
            })}
          </div>

          <div className="flex justify-center">
            <button
              onClick={() => setShowAddModal(true)}
              className="btn-secondary flex items-center space-x-2"
            >
              <Plus className="w-5 h-5" />
              <span>手动添加人物</span>
            </button>
          </div>
        </>
      )}

      {/* Add Character Modal */}
      {showAddModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-warm-200">
              <div className="flex items-center justify-between">
                <h3 className="text-xl font-semibold text-warm-800">添加人物</h3>
                <button
                  onClick={() => setShowAddModal(false)}
                  className="text-warm-400 hover:text-warm-600"
                >
                  <X className="w-6 h-6" />
                </button>
              </div>
            </div>

            <div className="p-6 space-y-6">
              <div>
                <label className="block text-sm font-medium text-warm-700 mb-2">姓名</label>
                <input
                  type="text"
                  value={newCharacter.name}
                  onChange={(e) => setNewCharacter({ ...newCharacter, name: e.target.value })}
                  placeholder="输入人物姓名"
                  className="input-field"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-warm-700 mb-2">描述</label>
                <input
                  type="text"
                  value={newCharacter.description || ''}
                  onChange={(e) => setNewCharacter({ ...newCharacter, description: e.target.value })}
                  placeholder="人物外貌、性格等描述"
                  className="input-field"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-warm-700 mb-2">与你的关系</label>
                <div className="flex flex-wrap gap-2">
                  {relationships.map((rel) => (
                    <button
                      key={rel}
                      onClick={() => setNewCharacter({ ...newCharacter, relationship: rel })}
                      className={`px-4 py-2 rounded-full text-sm transition-colors ${
                        newCharacter.relationship === rel
                          ? 'bg-primary-500 text-white'
                          : 'bg-warm-100 text-warm-700 hover:bg-warm-200'
                      }`}
                    >
                      {rel}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            <div className="p-6 border-t border-warm-200 flex justify-end space-x-3">
              <button onClick={() => setShowAddModal(false)} className="btn-secondary">取消</button>
              <button
                onClick={addCharacter}
                disabled={!newCharacter.name}
                className="btn-primary disabled:opacity-50"
              >
                添加
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Voice Recording Modal */}
      {recordingCharacter && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 text-center">
            <div className="w-20 h-20 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4 animate-pulse">
              <Mic className="w-10 h-10 text-red-500" />
            </div>
            <h3 className="text-xl font-semibold text-warm-800 mb-2">录制声音样本</h3>
            <p className="text-warm-600 mb-6">请朗读下面的文字，录制 10-30 秒的声音样本</p>
            <div className="bg-warm-50 rounded-lg p-4 mb-6">
              <p className="text-warm-800">"时光飞逝，岁月如歌。那些美好的回忆，永远珍藏在心底。"</p>
            </div>
            <div className="flex justify-center space-x-3">
              <button onClick={() => setRecordingCharacter(null)} className="btn-secondary">取消</button>
              <button
                onClick={() => {
                  const updatedCharacters = characters.map(c => 
                    c.id === recordingCharacter ? { ...c, voice_id: `voice-${Date.now()}` } : c
                  )
                  onCharactersChange(updatedCharacters)
                  setRecordingCharacter(null)
                  showToast('success', '声音样本已保存')
                }}
                className="btn-primary"
              >
                完成录制
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
