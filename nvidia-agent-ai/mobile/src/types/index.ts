export type LanguageCode = 'darija' | 'ar' | 'fr' | 'en';

export interface AgentStepRecord {
  step_id: string;
  agent_name: 'Planner' | 'Research' | 'Coding' | 'Tools' | 'Supervisor';
  task_description: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'skipped' | 'awaiting_approval';
  model_used?: string | null;
  output_summary: string;
  verified_facts: string[];
  assumptions: string[];
  sources: Array<{ title: string; url: string }>;
  duration_ms: number;
  error?: string | null;
}

export interface PendingDeviceAction {
  action_id: string;
  action_type: 'open_url' | 'open_app' | 'share_text' | 'create_reminder' | 'delete_file';
  title: string;
  description: string;
  payload: Record<string, any>;
  requires_confirmation: boolean;
}

export interface ChatResponse {
  conversation_id: string;
  message_id: string;
  reply: string;
  language: LanguageCode;
  model_used: string;
  fallback_used: boolean;
  agent_steps: AgentStepRecord[];
  sources: Array<{ title: string; url: string }>;
  memories_saved: string[];
  pending_actions: PendingDeviceAction[];
  warnings: string[];
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  model_used?: string;
  agent_steps?: AgentStepRecord[];
  sources?: Array<{ title: string; url: string }>;
  created_at: string;
}

export interface ConversationSummary {
  id: string;
  title: string;
  language: LanguageCode;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface UploadedFileItem {
  id: string;
  original_name: string;
  mime_type: string;
  size_bytes: number;
  is_image: boolean;
  extracted_preview: string;
  created_at: string;
}

export interface MemoryItem {
  id: string;
  content: string;
  category: string;
  importance: number;
  created_at: string;
}

export interface ModelInfo {
  id: string;
  name: string;
  provider: string;
  capabilities: string[];
  recommended_for: string[];
  supports_tools: boolean;
  supports_vision: boolean;
  supports_streaming: boolean;
  is_discovered: boolean;
}

export interface BackendSettings {
  nvidia_configured: boolean;
  nvidia_key_preview: string;
  nvidia_base_url: string;
  default_model: string;
  auto_model_selection: boolean;
  default_language: LanguageCode;
  memory_enabled: boolean;
  web_search_enabled: boolean;
  web_search_provider: string;
  database_engine: string;
}

export interface AgentRunRecord {
  id: string;
  conversation_id: string;
  user_message: string;
  steps: AgentStepRecord[];
  status: string;
  created_at: string;
}
