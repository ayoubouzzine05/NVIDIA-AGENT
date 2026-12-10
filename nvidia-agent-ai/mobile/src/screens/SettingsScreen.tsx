import React, { useEffect, useState } from 'react';
import { Alert, ScrollView, StyleSheet, Switch, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { AppIcon } from '../components/VectorIcons';
import { useAppContext } from '../context/AppContext';
import { apiClient } from '../services/apiClient';
import { nvidiaTheme } from '../theme/nvidiaTheme';
import { BackendSettings } from '../types';

export const SettingsScreen: React.FC = () => {
  const {
    backendUrl,
    appToken,
    setBackendConfig,
    voiceAutoPlay,
    setVoiceAutoPlay,
    memoryEnabled,
    setMemoryEnabled,
    webSearchEnabled,
    setWebSearchEnabled,
  } = useAppContext();

  const [urlInput, setUrlInput] = useState(backendUrl);
  const [tokenInput, setTokenInput] = useState(appToken);
  const [nvidiaBaseUrl, setNvidiaBaseUrl] = useState('https://integrate.api.nvidia.com/v1');
  const [backendInfo, setBackendInfo] = useState<BackendSettings | null>(null);

  const loadBackendSettings = async () => {
    try {
      const s = await apiClient.getSettings();
      setBackendInfo(s);
      setNvidiaBaseUrl(s.nvidia_base_url);
      setMemoryEnabled(s.memory_enabled);
      setWebSearchEnabled(s.web_search_enabled);
    } catch {
      setBackendInfo(null);
    }
  };

  useEffect(() => {
    loadBackendSettings();
  }, []);

  const saveConnection = async () => {
    await setBackendConfig(urlInput, tokenInput);
    try {
      const h = await apiClient.health();
      await apiClient.updateSettings({
        nvidia_base_url: nvidiaBaseUrl,
        memory_enabled: memoryEnabled,
        web_search_enabled: webSearchEnabled,
      });
      await loadBackendSettings();
      Alert.alert(
        'Connected',
        `Backend OK. NVIDIA NIM configured: ${h.nvidia_configured ? 'Yes' : 'No (set NVIDIA_API_KEY in backend .env)'}`
      );
    } catch (err: any) {
      Alert.alert('Connection Failed', err?.message || 'Could not reach backend.');
    }
  };

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.card}>
        <View style={styles.headerRow}>
          <AppIcon name="server-outline" size={18} color={nvidiaTheme.colors.nvidiaGreen} />
          <Text style={styles.cardTitle}>Backend & Security</Text>
        </View>
        <Text style={styles.label}>Backend URL (cloud: https://backend-sahbi1.vercel.app)</Text>
        <TextInput
          style={styles.input}
          value={urlInput}
          onChangeText={setUrlInput}
          autoCapitalize="none"
          placeholderTextColor={nvidiaTheme.colors.textMuted}
        />
        <Text style={styles.label}>App Auth Token (APP_API_TOKEN)</Text>
        <TextInput
          style={styles.input}
          value={tokenInput}
          onChangeText={setTokenInput}
          secureTextEntry
          autoCapitalize="none"
          placeholderTextColor={nvidiaTheme.colors.textMuted}
        />
        <Text style={styles.label}>NVIDIA NIM Base URL</Text>
        <TextInput
          style={styles.input}
          value={nvidiaBaseUrl}
          onChangeText={setNvidiaBaseUrl}
          autoCapitalize="none"
          placeholderTextColor={nvidiaTheme.colors.textMuted}
        />
        <TouchableOpacity style={styles.saveBtn} onPress={saveConnection}>
          <Text style={styles.saveBtnText}>Save & Test Connection</Text>
        </TouchableOpacity>
        {backendInfo && (
          <Text style={styles.statusNote}>
            NVIDIA Key: {backendInfo.nvidia_configured ? `Configured (${backendInfo.nvidia_key_preview})` : 'Not configured on backend'} • DB: {backendInfo.database_engine}
          </Text>
        )}
      </View>

      <View style={styles.card}>
        <View style={styles.headerRow}>
          <AppIcon name="options-outline" size={18} color={nvidiaTheme.colors.nvidiaGreen} />
          <Text style={styles.cardTitle}>Assistant Capabilities</Text>
        </View>

        <View style={styles.switchRow}>
          <Text style={styles.switchLabel}>Auto-speak AI replies (TTS)</Text>
          <Switch
            value={voiceAutoPlay}
            onValueChange={setVoiceAutoPlay}
            trackColor={{ true: nvidiaTheme.colors.nvidiaGreen, false: '#374151' }}
          />
        </View>
        <View style={styles.switchRow}>
          <Text style={styles.switchLabel}>Persistent Memory (SQLite)</Text>
          <Switch
            value={memoryEnabled}
            onValueChange={async (v) => {
              setMemoryEnabled(v);
              await apiClient.updateSettings({ memory_enabled: v }).catch(() => {});
            }}
            trackColor={{ true: nvidiaTheme.colors.nvidiaGreen, false: '#374151' }}
          />
        </View>
        <View style={styles.switchRow}>
          <Text style={styles.switchLabel}>Free Web Search (Research Agent)</Text>
          <Switch
            value={webSearchEnabled}
            onValueChange={async (v) => {
              setWebSearchEnabled(v);
              await apiClient.updateSettings({ web_search_enabled: v }).catch(() => {});
            }}
            trackColor={{ true: nvidiaTheme.colors.nvidiaGreen, false: '#374151' }}
          />
        </View>
      </View>
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: nvidiaTheme.colors.bgPrimary },
  content: { padding: 14, gap: 14 },
  card: {
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
    padding: 14,
    gap: 8,
  },
  headerRow: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 4 },
  cardTitle: { color: nvidiaTheme.colors.nvidiaGreen, fontSize: 15, fontWeight: '700' },
  label: { color: nvidiaTheme.colors.textSecondary, fontSize: 12 },
  input: {
    backgroundColor: nvidiaTheme.colors.bgSecondary,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
    borderRadius: 8,
    color: nvidiaTheme.colors.textPrimary,
    paddingHorizontal: 10,
    paddingVertical: 8,
    fontSize: 13,
  },
  saveBtn: {
    backgroundColor: nvidiaTheme.colors.nvidiaGreen,
    borderRadius: 10,
    paddingVertical: 11,
    alignItems: 'center',
    marginTop: 6,
  },
  saveBtnText: { color: '#0A0A0C', fontWeight: '800', fontSize: 14 },
  statusNote: { color: nvidiaTheme.colors.info, fontSize: 12, marginTop: 4 },
  switchRow: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 4 },
  switchLabel: { color: nvidiaTheme.colors.textPrimary, fontSize: 14 },
});
