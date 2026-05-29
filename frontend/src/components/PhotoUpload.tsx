import { useState, useRef, useCallback } from 'react'
import { Upload, X, Mic, Calendar, FileText, Image as ImageIcon, Loader2 } from 'lucide-react'
import { Photo, Project } from '../types'

const API_BASE = 'http://localhost:8000'

interface PhotoUploadProps {
  photos: Photo[]
  onPhotosChange: (photos: Photo[]) => void
  onUpload: (photos: Photo[]) => Promise<void>
  project: Project | null
  onCreateProject: (title: string, description: string) => Promise<Project | null>
}

export default function PhotoUpload({ 
  photos, 
  onPhotosChange, 
  onUpload,
  project,
  onCreateProject 
}: PhotoUploadProps) {
  const [isDragging, setIsDragging] = useState(false)
  const [projectTitle, setProjectTitle] = useState('')
  const [projectDesc, setProjectDesc] = useState('')
  const [isUploading, setIsUploading] = useState(false)
  const [uploadingCount, setUploadingCount] = useState(0)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }, [])

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
  }, [])

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
    
    const files = Array.from(e.dataTransfer.files).filter(file => 
      file.type.startsWith('image/')
    )
    
    if (files.length > 0) {
      handleFiles(files)
    }
  }, [project, projectTitle, projectDesc])

  const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []).filter(file => 
      file.type.startsWith('image/')
    )
    
    if (files.length > 0) {
      handleFiles(files)
    }
    // 重置 input 以便可以再次选择相同文件
    e.target.value = ''
  }, [project, projectTitle, projectDesc])

  const handleFiles = async (files: File[]) => {
    // 检查数量限制
    const remainingSlots = 10 - photos.length
    if (remainingSlots <= 0) {
      alert('最多只能上传 10 张照片')
      return
    }
    
    const filesToUpload = files.slice(0, remainingSlots)
    
    // 创建本地预览
    const newPhotos: Photo[] = filesToUpload.map(file => ({
      file,
      url: URL.createObjectURL(file),
      description: '',
      story_text: '',
      captured_date: new Date().toISOString().split('T')[0]
    }))
    
    // 先更新本地状态显示预览
    onPhotosChange([...photos, ...newPhotos])
    
    // 自动上传到后端
    setIsUploading(true)
    setUploadingCount(newPhotos.length)
    
    try {
      await onUpload(newPhotos)
    } catch (error) {
      console.error('上传失败:', error)
    } finally {
      setIsUploading(false)
      setUploadingCount(0)
    }
  }

  const removePhoto = (index: number) => {
    const newPhotos = [...photos]
    URL.revokeObjectURL(newPhotos[index].url)
    newPhotos.splice(index, 1)
    onPhotosChange(newPhotos)
  }

  const updatePhoto = (index: number, updates: Partial<Photo>) => {
    const newPhotos = [...photos]
    newPhotos[index] = { ...newPhotos[index], ...updates }
    onPhotosChange(newPhotos)
    
    // 同步保存到后端
    const photo = newPhotos[index]
    // 使用 photo_id 或 id，后端接口使用 photo_id
    const photoId = (photo as any).photo_id || photo.id
    if (photoId && project) {
      const desc = updates.description !== undefined ? updates.description : photo.description
      const story = updates.story_text !== undefined ? updates.story_text : photo.story_text
      console.log(`[DEBUG] 保存照片 ${photoId}: description=${desc}, story_text=${story}`)
      fetch(`${API_BASE}/api/v1/projects/${project.id}/photos/${photoId}?description=${encodeURIComponent(desc || '')}&story_text=${encodeURIComponent(story || '')}`, {
        method: 'PUT'
      }).then(res => {
        if (!res.ok) {
          console.error(`保存照片描述失败: ${res.status}`)
        } else {
          console.log(`保存照片描述成功: ${photoId}`)
        }
      }).catch(err => console.error('保存照片描述失败:', err))
    } else {
      console.log(`[DEBUG] 跳过保存: photoId=${photoId}, project=${project ? '有' : '无'}`)
    }
  }

  return (
    <div className="space-y-6">
      {/* Project Info - 只在第一次创建时显示 */}
      {!project && (
        <div className="card p-6">
          <h3 className="text-lg font-semibold text-warm-800 mb-4">
            项目信息
          </h3>
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-warm-700 mb-2">
                项目标题
              </label>
              <input
                type="text"
                value={projectTitle}
                onChange={(e) => setProjectTitle(e.target.value)}
                placeholder="给你的回忆视频起个名字..."
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-warm-700 mb-2">
                项目描述（可选）
              </label>
              <textarea
                value={projectDesc}
                onChange={(e) => setProjectDesc(e.target.value)}
                placeholder="简单描述一下这个项目..."
                rows={2}
                className="textarea-field"
              />
            </div>
          </div>
        </div>
      )}

      {/* Upload Status */}
      {isUploading && (
        <div className="card p-4 bg-primary-50 border-primary-200">
          <div className="flex items-center space-x-3">
            <Loader2 className="w-5 h-5 text-primary-500 animate-spin" />
            <span className="text-primary-700">
              正在上传 {uploadingCount} 张照片...
            </span>
          </div>
        </div>
      )}

      {/* Upload Zone */}
      {photos.length < 10 && (
        <div
          onClick={() => !isUploading && fileInputRef.current?.click()}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={`upload-zone h-48 ${isDragging ? 'dragover' : ''} ${isUploading ? 'opacity-50 cursor-not-allowed' : ''}`}
        >
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept="image/*"
            onChange={handleFileSelect}
            className="hidden"
            disabled={isUploading}
          />
          <div className="text-center">
            <div className="w-14 h-14 bg-primary-100 rounded-full flex items-center justify-center mx-auto mb-3">
              <Upload className="w-7 h-7 text-primary-500" />
            </div>
            <p className="text-lg font-medium text-warm-800 mb-1">
              点击或拖拽上传照片
            </p>
            <p className="text-sm text-warm-500">
              支持 JPG、PNG 格式，上传后自动保存
            </p>
            <p className="text-xs text-warm-400 mt-2">
              已上传 {photos.length}/10 张
            </p>
          </div>
        </div>
      )}

      {/* Photo Grid */}
      {photos.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {photos.map((photo, index) => (
            <div key={photo.url + index} className="card overflow-hidden">
              {/* Photo Preview */}
              <div className="relative aspect-video bg-warm-100">
                <img
                  src={photo.url}
                  alt={`照片 ${index + 1}`}
                  className="w-full h-full object-cover"
                />
                <button
                  onClick={() => removePhoto(index)}
                  className="absolute top-2 right-2 w-8 h-8 bg-white/90 rounded-full flex items-center justify-center shadow-lg hover:bg-red-50 hover:text-red-500 transition-colors"
                >
                  <X className="w-4 h-4" />
                </button>
                <div className="absolute top-2 left-2 px-3 py-1 bg-black/50 rounded-full text-white text-sm font-medium">
                  {index + 1}
                </div>
              </div>

              {/* Photo Info */}
              <div className="p-4 space-y-4">
                {/* Date */}
                <div className="flex items-center space-x-3">
                  <Calendar className="w-4 h-4 text-warm-400" />
                  <input
                    type="date"
                    value={photo.captured_date}
                    onChange={(e) => updatePhoto(index, { captured_date: e.target.value })}
                    className="flex-1 text-sm border-0 border-b border-warm-200 focus:border-primary-500 focus:ring-0 bg-transparent"
                  />
                </div>

                {/* Description */}
                <div>
                  <label className="flex items-center space-x-2 text-sm font-medium text-warm-700 mb-2">
                    <ImageIcon className="w-4 h-4" />
                    <span>照片描述</span>
                  </label>
                  <input
                    type="text"
                    value={photo.description}
                    onChange={(e) => updatePhoto(index, { description: e.target.value })}
                    placeholder="这张照片拍摄于哪里？有什么特别的场景？"
                    className="input-field text-sm"
                  />
                </div>

                {/* Story Text */}
                <div>
                  <label className="flex items-center space-x-2 text-sm font-medium text-warm-700 mb-2">
                    <FileText className="w-4 h-4" />
                    <span>背后的故事</span>
                  </label>
                  <textarea
                    value={photo.story_text}
                    onChange={(e) => updatePhoto(index, { story_text: e.target.value })}
                    placeholder="分享这张照片背后的故事和回忆..."
                    rows={3}
                    className="textarea-field text-sm"
                  />
                </div>

                {/* Voice Input Button */}
                <button className="flex items-center space-x-2 text-sm text-primary-600 hover:text-primary-700 transition-colors">
                  <Mic className="w-4 h-4" />
                  <span>语音输入故事</span>
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Full indicator */}
      {photos.length >= 10 && (
        <div className="text-center py-4 text-warm-500">
          已达到最大照片数量（10张）
        </div>
      )}
    </div>
  )
}
