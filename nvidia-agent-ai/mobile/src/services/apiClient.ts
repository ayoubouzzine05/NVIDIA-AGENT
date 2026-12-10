import {
  AgentRunRecord,
  BackendSettings,
  ChatMessage,
  ChatResponse,
  ConversationSummary,
  LanguageCode,
  MemoryItem,
  ModelInfo,
  UploadedFileItem,
} from '../types';

export class ApiClient {
  private baseUrl: string;
  private token: string;

  constructor(baseUrl = 'https://backend-sahbi1.vercel.app', token = 'change-me-local-dev-token') {
    this.baseUrl = baseUrl.replace(/\/+$/, '');
    this.token = token;
  }

  public configure(baseUrl: string, token: string): void {
    this.baseUrl = baseUrl.replace(/\/+$/, '');
    this.token = token;
  }

  private headers(extra: Record<string, string> = {}): Record<string, string> {
    return {
      Authorization: `Bearer ${this.token}`,
      ...extra,
    };
  }

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const res = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers: {
        ...this.headers(),
        ...(init.headers as Record<string, string> | undefined),
      },
    });
    if (!res.ok) {
      const txt = await res.text();
      throw new Error(`HTTP ${res.status}: ${txt.slice(0, 200)}`);
    }
    return (await res.json()) as T;
  }

  public async health(): Promise<{ status: string; nvidia_configured: boolean; nvidia_base_url: string }> {
    const res = await fetch(`${this.baseUrl}/health`);
    if (!res.ok) throw new Error(`Backend unreachable (HTTP ${res.status})`);
    return res.json();
  }

  public async sendChat(payload: {
    message: string;
    conversation_id?: string | null;
    language: LanguageCode;
    model_id?: string | null;
    auto_model_selection: boolean;
    file_ids: string[];
    use_web_search: boolean;
    use_memory: boolean;
  }): Promise<ChatResponse> {
    return this.request<ChatResponse>('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  }

  public async listModels(refresh = false): Promise<ModelInfo[]> {
    return this.request<ModelInfo[]>(`/api/models?refresh=${refresh ? 'true' : 'false'}`);
  }

  public async listConversations(): Promise<ConversationSummary[]> {
    return this.request<ConversationSummary[]>('/api/conversations');
  }

  public async getConversation(id: string): Promise<{ conversation_id: string; messages: ChatMessage[] }> {
    return this.request(`/api/conversations/${encodeURIComponent(id)}`);
  }

  public async deleteConversation(id: string): Promise<void> {
    await this.request(`/api/conversations/${encodeURIComponent(id)}`, { method: 'DELETE' });
  }

  public async getAgentActivity(): Promise<AgentRunRecord[]> {
    return this.request<AgentRunRecord[]>('/api/agents/activity');
  }

  public async listFiles(): Promise<UploadedFileItem[]> {
    return this.request<UploadedFileItem[]>('/api/files');
  }

  public async uploadFile(uri: string, name: string, mimeType: string): Promise<UploadedFileItem> {
    const formData = new FormData();
    formData.append('file', {
      uri,
      name,
      type: mimeType || 'application/octet-stream',
    } as any);

    const res = await fetch(`${this.baseUrl}/api/files/upload`, {
      method: 'POST',
      headers: this.headers(),
      body: formData,
    });
    if (!res.ok) {
      const txt = await res.text();
      throw new Error(`Upload failed (${res.status}): ${txt}`);
    }
    return res.json();
  }

  public async deleteFile(fileId: string): Promise<void> {
    await this.request(`/api/files/${encodeURIComponent(fileId)}`, { method: 'DELETE' });
  }

  public async listMemories(): Promise<MemoryItem[]> {
    return this.request<MemoryItem[]>('/api/memories');
  }

  public async createMemory(content: string, category = 'general', importance = 3): Promise<MemoryItem> {
    return this.request<MemoryItem>('/api/memories', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content, category, importance }),
    });
  }

  public async deleteMemory(id: string): Promise<void> {
    await this.request(`/api/memories/${encodeURIComponent(id)}`, { method: 'DELETE' });
  }

  public async clearMemories(): Promise<void> {
    await this.request('/api/memories', { method: 'DELETE' });
  }

  public async getSettings(): Promise<BackendSettings> {
    return this.request<BackendSettings>('/api/settings');
  }

  public async updateSettings(payload: Partial<BackendSettings>): Promise<BackendSettings> {
    return this.request<BackendSettings>('/api/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  }
}

export const apiClient = new ApiClient();
