import React, { useState } from 'react';
import {
  ActivityIndicator,
  Alert,
  FlatList,
  KeyboardAvoidingView,
  Platform,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import * as DocumentPicker from 'expo-document-picker';
import { ConfirmationModal } from '../components/ConfirmationModal';
import { MessageBubble } from '../components/MessageBubble';
import { AppIcon } from '../components/VectorIcons';
import { useAppContext } from '../context/AppContext';
import { TRANSLATIONS } from '../i18n/translations';
import { executeApprovedAndroidAction } from '../services/androidDevice';
import { apiClient } from '../services/apiClient';
import { requestMicrophonePermission, speakText, stopSpeech } from '../services/voiceService';
import { nvidiaTheme } from '../theme/nvidiaTheme';
import { ChatMessage, LanguageCode, PendingDeviceAction } from '../types';

const LANGS: Array<{ code: LanguageCode; label: string }> = [
  { code: 'darija', label: 'الدارجة' },
  { code: 'ar', label: 'العربية' },
  { code: 'fr', label: 'FR' },
  { code: 'en', label: 'EN' },
];

export const ChatScreen: React.FC = () => {
  const {
    language,
    setLanguage,
    activeConversationId,
    setActiveConversationId,
    messages,
    setMessages,
    setLatestAgentSteps,
    attachedFiles,
    setAttachedFiles,
    autoModelSelection,
    selectedModelId,
    memoryEnabled,
    webSearchEnabled,
    voiceAutoPlay,
    pendingActions,
    setPendingActions,
    startNewChat,
  } = useAppContext();

  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [speaking, setSpeaking] = useState(false);

  const t = TRANSLATIONS[language];

  const handleSend = async () => {
    const text = input.trim();
    if (!text || sending) return;

    const userMsg: ChatMessage = {
      id: `local_${Date.now()}`,
      role: 'user',
      content: text,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setSending(true);

    try {
      const res = await apiClient.sendChat({
        message: text,
        conversation_id: activeConversationId,
        language,
        model_id: autoModelSelection ? null : selectedModelId,
        auto_model_selection: autoModelSelection,
        file_ids: attachedFiles.map((f) => f.id),
        use_web_search: webSearchEnabled,
        use_memory: memoryEnabled,
      });

      setActiveConversationId(res.conversation_id);
      setLatestAgentSteps(res.agent_steps);
      setAttachedFiles([]);

      const assistantMsg: ChatMessage = {
        id: res.message_id,
        role: 'assistant',
        content: res.reply,
        model_used: res.model_used,
        agent_steps: res.agent_steps,
        sources: res.sources,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMsg]);

      if (res.pending_actions.length > 0) {
        setPendingActions(res.pending_actions);
      }
      if (voiceAutoPlay) {
        setSpeaking(true);
        speakText(res.reply, language, () => setSpeaking(false), () => setSpeaking(false));
      }
    } catch (err: any) {
      Alert.alert('Connection Error', err?.message || 'Failed to reach backend.');
    } finally {
      setSending(false);
    }
  };

  const handleAttach = async () => {
    try {
      const pick = await DocumentPicker.getDocumentAsync({ copyToCacheDirectory: true });
      if (pick.canceled || !pick.assets?.[0]) return;
      const asset = pick.assets[0];
      const uploaded = await apiClient.uploadFile(
        asset.uri,
        asset.name,
        asset.mimeType || 'application/octet-stream'
      );
      setAttachedFiles((prev) => [...prev, uploaded]);
    } catch (err: any) {
      Alert.alert('Upload Error', err?.message || 'Could not upload file.');
    }
  };

  const handleMicPress = async () => {
    const granted = await requestMicrophonePermission();
    if (!granted) {
      Alert.alert('Microphone Permission', 'Please allow microphone access in Android permissions.');
      return;
    }
    Alert.alert(
      'Voice Input Ready',
      'Microphone permission granted. Use your Android keyboard voice button for Darija/AR/FR/EN dictation, or tap the speaker icon on any reply for TTS.'
    );
  };

  const activeAction: PendingDeviceAction | null = pendingActions[0] || null;

  const handleApproveAction = async (act: PendingDeviceAction) => {
    setPendingActions((prev) => prev.slice(1));
    const result = await executeApprovedAndroidAction(act);
    Alert.alert(result.success ? 'Action Completed' : 'Action Notice', result.message);
  };

  const handleCancelAction = () => {
    setPendingActions((prev) => prev.slice(1));
  };

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
      keyboardVerticalOffset={80}
    >
      <View style={styles.topBar}>
        <View style={styles.langRow}>
          {LANGS.map((l) => (
            <TouchableOpacity
              key={l.code}
              style={[styles.langPill, language === l.code && styles.langPillActive]}
              onPress={() => setLanguage(l.code)}
            >
              <Text style={[styles.langText, language === l.code && styles.langTextActive]}>
                {l.label}
              </Text>
            </TouchableOpacity>
          ))}
        </View>
        <View style={styles.topActions}>
          {speaking && (
            <TouchableOpacity
              style={styles.stopVoiceBtn}
              onPress={() => {
                stopSpeech();
                setSpeaking(false);
              }}
            >
              <AppIcon name="stop-circle-outline" size={16} color={nvidiaTheme.colors.danger} />
              <Text style={styles.stopVoiceText}>{t.stopSpeech}</Text>
            </TouchableOpacity>
          )}
          <TouchableOpacity style={styles.newChatBtn} onPress={startNewChat}>
            <AppIcon name="add-circle-outline" size={18} color={nvidiaTheme.colors.nvidiaGreen} />
          </TouchableOpacity>
        </View>
      </View>

      <FlatList
        data={messages}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.listContent}
        renderItem={({ item }) => (
          <MessageBubble
            message={item}
            onSpeak={(txt) => {
              setSpeaking(true);
              speakText(txt, language, () => setSpeaking(false), () => setSpeaking(false));
            }}
          />
        )}
        ListEmptyComponent={
          <View style={styles.emptyBox}>
            <LinearGradient
              colors={nvidiaTheme.gradients.greenSoft as [string, string]}
              style={styles.heroGlow}
            >
              <LinearGradient
                colors={nvidiaTheme.gradients.green as [string, string]}
                style={styles.heroIcon}
              >
                <AppIcon name="hardware-chip" size={38} color="#0A0C0F" />
              </LinearGradient>
            </LinearGradient>
            <Text style={styles.emptyTitle}>NVIDIA Agent AI</Text>
            <Text style={styles.emptySub}>
              Planner • Research • Coding • Tools • Supervisor
            </Text>

            <View style={styles.suggestionsWrap}>
              <Text style={styles.suggestionsLabel}>جرّب واحد من هادو</Text>
              {[
                { icon: 'bulb-outline', text: '3tini 3 afkar 3la projet Android f 2026' },
                { icon: 'code-slash-outline', text: 'Kteb lia fonction Python kat7seb l-fibonacci' },
                { icon: 'globe-outline', text: 'Chno l-jdid f AI had l-jum3a?' },
              ].map((sug) => (
                <TouchableOpacity
                  key={sug.text}
                  style={styles.suggestionCard}
                  onPress={() => setInput(sug.text)}
                  activeOpacity={0.7}
                >
                  <View style={styles.suggestionIcon}>
                    <AppIcon name={sug.icon as any} size={15} color={nvidiaTheme.colors.nvidiaGreen} />
                  </View>
                  <Text style={styles.suggestionText}>{sug.text}</Text>
                  <AppIcon name="arrow-forward" size={13} color={nvidiaTheme.colors.textMuted} />
                </TouchableOpacity>
              ))}
            </View>
          </View>
        }
      />

      {!!attachedFiles.length && (
        <View style={styles.attachedRow}>
          {attachedFiles.map((f) => (
            <View key={f.id} style={styles.fileChip}>
              <AppIcon name="document-text-outline" size={14} color={nvidiaTheme.colors.nvidiaGreen} />
              <Text style={styles.fileChipText} numberOfLines={1}>
                {f.original_name}
              </Text>
            </View>
          ))}
        </View>
      )}

      {sending && (
        <View style={styles.statusRow}>
          <ActivityIndicator size="small" color={nvidiaTheme.colors.nvidiaGreen} />
          <Text style={styles.statusText}>{t.thinking}</Text>
        </View>
      )}

      <View style={styles.inputBar}>
        <TouchableOpacity style={styles.iconBtn} onPress={handleAttach}>
          <AppIcon name="attach-outline" size={22} color={nvidiaTheme.colors.textSecondary} />
        </TouchableOpacity>
        <TouchableOpacity style={styles.iconBtn} onPress={handleMicPress}>
          <AppIcon name="mic-outline" size={22} color={nvidiaTheme.colors.textSecondary} />
        </TouchableOpacity>
        <TextInput
          style={styles.input}
          value={input}
          onChangeText={setInput}
          placeholder={t.chatPlaceholder}
          placeholderTextColor={nvidiaTheme.colors.textMuted}
          multiline
        />
        <TouchableOpacity
          onPress={handleSend}
          disabled={!input.trim() || sending}
          activeOpacity={0.8}
        >
          <LinearGradient
            colors={
              input.trim() && !sending
                ? (nvidiaTheme.gradients.green as [string, string])
                : ['#2A2F38', '#22262D']
            }
            style={styles.sendBtn}
          >
            <AppIcon
              name="send"
              size={17}
              color={input.trim() && !sending ? '#0A0C0F' : nvidiaTheme.colors.textMuted}
            />
          </LinearGradient>
        </TouchableOpacity>
      </View>

      <ConfirmationModal
        action={activeAction}
        title={t.confirmActionTitle}
        approveLabel={t.approve}
        cancelLabel={t.cancel}
        onApprove={handleApproveAction}
        onCancel={handleCancelAction}
      />
    </KeyboardAvoidingView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: nvidiaTheme.colors.bgPrimary },
  topBar: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: nvidiaTheme.colors.border,
    backgroundColor: nvidiaTheme.colors.bgSecondary,
  },
  langRow: { flexDirection: 'row', gap: 6 },
  langPill: {
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: 999,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
  },
  langPillActive: {
    backgroundColor: nvidiaTheme.colors.nvidiaGreenSoft,
    borderColor: nvidiaTheme.colors.nvidiaGreen,
  },
  langText: { color: nvidiaTheme.colors.textSecondary, fontSize: 12, fontWeight: '600' },
  langTextActive: { color: nvidiaTheme.colors.nvidiaGreen },
  topActions: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  stopVoiceBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.danger,
  },
  stopVoiceText: { color: nvidiaTheme.colors.danger, fontSize: 11, fontWeight: '700' },
  newChatBtn: { padding: 4 },
  listContent: { padding: 12, flexGrow: 1 },
  emptyBox: {
    flex: 1,
    alignItems: 'center',
    paddingTop: 44,
    paddingHorizontal: 20,
    gap: 6,
  },
  heroGlow: {
    width: 132,
    height: 132,
    borderRadius: 66,
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: 6,
  },
  heroIcon: {
    width: 86,
    height: 86,
    borderRadius: 26,
    alignItems: 'center',
    justifyContent: 'center',
    ...nvidiaTheme.shadow.green,
  },
  suggestionsWrap: {
    marginTop: 26,
    width: '100%',
    gap: 9,
  },
  suggestionsLabel: {
    color: nvidiaTheme.colors.textMuted,
    fontSize: 11.5,
    fontWeight: '700',
    letterSpacing: 0.3,
    marginBottom: 2,
    textAlign: 'center',
  },
  suggestionCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.borderSoft,
    borderRadius: nvidiaTheme.radius.md,
    paddingHorizontal: 12,
    paddingVertical: 12,
  },
  suggestionIcon: {
    width: 28,
    height: 28,
    borderRadius: 9,
    backgroundColor: nvidiaTheme.colors.nvidiaGreenSoft,
    alignItems: 'center',
    justifyContent: 'center',
  },
  suggestionText: {
    flex: 1,
    color: nvidiaTheme.colors.textSecondary,
    fontSize: 12.5,
    lineHeight: 17,
    fontWeight: '500',
  },
  emptyTitle: { color: nvidiaTheme.colors.textPrimary, fontSize: 20, fontWeight: '800' },
  emptySub: { color: nvidiaTheme.colors.textSecondary, fontSize: 12 },
  attachedRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6, paddingHorizontal: 12, paddingBottom: 6 },
  fileChip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderColor: nvidiaTheme.colors.nvidiaGreenBorder,
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 8,
    paddingVertical: 4,
    maxWidth: 180,
  },
  fileChipText: { color: nvidiaTheme.colors.textPrimary, fontSize: 12 },
  statusRow: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingHorizontal: 14, paddingBottom: 6 },
  statusText: { color: nvidiaTheme.colors.nvidiaGreen, fontSize: 12, fontWeight: '600' },
  inputBar: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    gap: 6,
    padding: 10,
    borderTopWidth: 1,
    borderTopColor: nvidiaTheme.colors.border,
    backgroundColor: nvidiaTheme.colors.bgSecondary,
  },
  iconBtn: { padding: 8 },
  input: {
    flex: 1,
    maxHeight: 110,
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
    color: nvidiaTheme.colors.textPrimary,
    paddingHorizontal: 12,
    paddingVertical: 8,
    fontSize: 14,
  },
  sendBtn: {
    width: 40,
    height: 40,
    borderRadius: 20,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
