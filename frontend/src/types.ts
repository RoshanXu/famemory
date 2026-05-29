export interface Photo {
  id?: string;
  photo_id?: string;  // 后端返回的照片ID
  file: File;
  url: string;
  description: string;
  story_text: string;
  captured_date?: string;
  uploaded_at?: string;
  cg_style_url?: string;  // CG风格图片URL
}

export interface CharacterBranch {
  id: string;
  label: string; // 如：童年、青年、老年
  photo_ids: string[];
  description: string;
}

export interface Character {
  id: string;
  name: string;
  description: string;
  relationship: string;
  photo_ids: string[];
  voice_sample?: File;
  voice_id?: string;
  avatar?: string;
  branches?: CharacterBranch[]; // 同一人物的不同年龄段分支
}

export interface StoryScene {
  id: string;
  order: number;
  photo_id: string;
  shot_description: string;
  voiceover: string;
  emotion: string;
  bgm: string;
  duration: number;
  storyboard_image?: string;  // 分镜图URL
  storyboard_local_path?: string;  // 分镜图本地路径
}

export interface Project {
  id: string;
  title: string;
  description: string;
  status: 'draft' | 'processing' | 'completed';
  created_at: string;
  updated_at: string;
}

export interface VideoGenerationTask {
  task_id: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;
  video_url?: string;
  error_message?: string;
}
