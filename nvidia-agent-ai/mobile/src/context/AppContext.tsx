import React, { createContext, useContext, useEffect, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { apiClient } from '../services/apiClient';
import {
  AgentStepRecord,
  ChatMessage,
  LanguageCode,
  PendingDeviceAction,
  UploadedFileItem,
} from '../types';

interface AppContextValue {
  backendUrl: string;
  appToken: string;
  language: LanguageCode;
  autoModelSelection: boolean;
  selectedModelId: string;
  voiceAutoPlay: boolean;
  memoryEnabled: boolean;
  webSearchEnabled: boolean;
  activeConversationId: string | null;
  messages: ChatMessage[];
  latestAgentSteps: AgentStepRecord[];
  attachedFiles: UploadedFileItem[];
  pendingActions: PendingDeviceAction[];
  setBackendConfig: (url: string, token: string) => Promise<void>;
  setLanguage: (lang: LanguageCode) => void;
  setAutoModelSelection: (v: boolean) => void;
  setSelectedModelId: (id: string) => void;
  setVoiceAutoPlay: (v: boolean) => void;
  setMemoryEnabled: (v: boolean) => void;
  setWebSearchEnabled: (v: boolean) => void;
  setActiveConversationId: (id: string | null) => void;
  setMessages: React.Dispatch<React.SetStateAction<ChatMessage[]>>;
  setLatestAgentSteps: React.Dispatch<React.SetStateAction<AgentStepRecord[]>>;
  setAttachedFiles: React.Dispatch<React.SetStateAction<UploadedFileItem[]>>;
  setPendingActions: React.Dispatch<React.SetStateAction<PendingDeviceAction[]>>;
  startNewChat: () => void;
}

// ============================================================================
// APP CONFIGURATION - pre-configured to work out of the box (no setup needed)
// ============================================================================
export const APP_CONFIG: { backendUrl: string; appToken: string } = {
  backendUrl: 'https://backend-sahbi1.vercel.app',
  appToken: 'change-me-local-dev-token',
};

const AppContext = createContext<AppContextValue | undefined>(undefined);

const STORAGE_KEY = '@nvidia_agent_ai_prefs_v1';

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [backendUrl, setBackendUrl] = useState(APP_CONFIG.backendUrl);
  const [appToken, setAppToken] = useState(APP_CONFIG.appToken);
  const [language, setLanguage] = useState<LanguageCode>('darija');
  const [autoModelSelection, setAutoModelSelection] = useState(true);
  const [selectedModelId, setSelectedModelId] = useState('meta/llama-3.1-70b-instruct');
  const [voiceAutoPlay, setVoiceAutoPlay] = useState(false);
  const [memoryEnabled, setMemoryEnabled] = useState(true);
  const [webSearchEnabled, setWebSearchEnabled] = useState(true);

  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [latestAgentSteps, setLatestAgentSteps] = useState<AgentStepRecord[]>([]);
  const [attachedFiles, setAttachedFiles] = useState<UploadedFileItem[]>([]);
  const [pendingActions, setPendingActions] = useState<PendingDeviceAction[]>([]);

  useEffect(() => {
    (async () => {
      try {
        const raw = await AsyncStorage.getItem(STORAGE_KEY);
        if (raw) {
          const parsed = JSON.parse(raw);
          // Backend config is pinned by the build unless the user explicitly
          // customized it via Settings (parsed.customBackend === true).
          if (parsed.customBackend) {
            if (parsed.backendUrl) setBackendUrl(parsed.backendUrl);
            if (parsed.appToken) setAppToken(parsed.appToken);
            apiClient.configure(parsed.backendUrl || APP_CONFIG.backendUrl, parsed.appToken || APP_CONFIG.appToken);
          } else {
            apiClient.configure(APP_CONFIG.backendUrl, APP_CONFIG.appToken);
          }
          if (parsed.language) setLanguage(parsed.language);
          if (typeof parsed.autoModelSelection === 'boolean') setAutoModelSelection(parsed.autoModelSelection);
          if (parsed.selectedModelId) setSelectedModelId(parsed.selectedModelId);
          if (typeof parsed.voiceAutoPlay === 'boolean') setVoiceAutoPlay(parsed.voiceAutoPlay);
          if (typeof parsed.memoryEnabled === 'boolean') setMemoryEnabled(parsed.memoryEnabled);
          if (typeof parsed.webSearchEnabled === 'boolean') setWebSearchEnabled(parsed.webSearchEnabled);
        } else {
          apiClient.configure(APP_CONFIG.backendUrl, APP_CONFIG.appToken);
        }
      } catch {
        apiClient.configure(APP_CONFIG.backendUrl, APP_CONFIG.appToken);
      }
    })();
  }, []);

  useEffect(() => {
    const customBackend =
      backendUrl !== APP_CONFIG.backendUrl || appToken !== APP_CONFIG.appToken;
    AsyncStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        customBackend,
        backendUrl,
        appToken,
        language,
        autoModelSelection,
        selectedModelId,
        voiceAutoPlay,
        memoryEnabled,
        webSearchEnabled,
      })
    ).catch(() => {});
  }, [backendUrl, appToken, language, autoModelSelection, selectedModelId, voiceAutoPlay, memoryEnabled, webSearchEnabled]);

  const setBackendConfig = async (url: string, token: string) => {
    setBackendUrl(url.trim());
    setAppToken(token.trim());
    apiClient.configure(url.trim(), token.trim());
  };

  const startNewChat = () => {
    setActiveConversationId(null);
    setMessages([]);
    setLatestAgentSteps([]);
    setAttachedFiles([]);
    setPendingActions([]);
  };

  return (
    <AppContext.Provider
      value={{
        backendUrl,
        appToken,
        language,
        autoModelSelection,
        selectedModelId,
        voiceAutoPlay,
        memoryEnabled,
        webSearchEnabled,
        activeConversationId,
        messages,
        latestAgentSteps,
        attachedFiles,
        pendingActions,
        setBackendConfig,
        setLanguage,
        setAutoModelSelection,
        setSelectedModelId,
        setVoiceAutoPlay,
        setMemoryEnabled,
        setWebSearchEnabled,
        setActiveConversationId,
        setMessages,
        setLatestAgentSteps,
        setAttachedFiles,
        setPendingActions,
        startNewChat,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export function useAppContext(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useAppContext must be used within AppProvider');
  return ctx;
}
