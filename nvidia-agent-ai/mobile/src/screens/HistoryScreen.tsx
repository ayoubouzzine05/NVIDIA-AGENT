import React, { useCallback, useEffect, useState } from 'react';
import { Alert, FlatList, RefreshControl, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { AppIcon } from '../components/VectorIcons';
import { useAppContext } from '../context/AppContext';
import { apiClient } from '../services/apiClient';
import { nvidiaTheme } from '../theme/nvidiaTheme';
import { ConversationSummary } from '../types';

export const HistoryScreen: React.FC<{ onOpenChat: () => void }> = ({ onOpenChat }) => {
  const { setActiveConversationId, setMessages } = useAppContext();
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    setRefreshing(true);
    try {
      const list = await apiClient.listConversations();
      setConversations(list);
    } catch {
      // keep existing
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const openConversation = async (id: string) => {
    try {
      const data = await apiClient.getConversation(id);
      setActiveConversationId(id);
      setMessages(data.messages);
      onOpenChat();
    } catch (err: any) {
      Alert.alert('Error', err?.message || 'Failed to load conversation.');
    }
  };

  const removeConversation = (id: string) => {
    Alert.alert('Delete Conversation', 'Are you sure you want to delete this conversation?', [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: async () => {
          await apiClient.deleteConversation(id);
          load();
        },
      },
    ]);
  };

  return (
    <FlatList
      style={styles.container}
      contentContainerStyle={styles.list}
      data={conversations}
      keyExtractor={(item) => item.id}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={load} tintColor={nvidiaTheme.colors.nvidiaGreen} />}
      ListEmptyComponent={<Text style={styles.empty}>No conversations saved yet.</Text>}
      renderItem={({ item }) => (
        <TouchableOpacity style={styles.card} onPress={() => openConversation(item.id)}>
          <View style={styles.row}>
            <AppIcon name="chatbubble-ellipses-outline" size={18} color={nvidiaTheme.colors.nvidiaGreen} />
            <Text style={styles.title} numberOfLines={1}>
              {item.title}
            </Text>
            <TouchableOpacity onPress={() => removeConversation(item.id)}>
              <AppIcon name="trash-outline" size={18} color={nvidiaTheme.colors.danger} />
            </TouchableOpacity>
          </View>
          <Text style={styles.meta}>
            {item.language.toUpperCase()} • {item.message_count} messages • {item.updated_at.slice(0, 10)}
          </Text>
        </TouchableOpacity>
      )}
    />
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: nvidiaTheme.colors.bgPrimary },
  list: { padding: 14, gap: 10 },
  empty: { color: nvidiaTheme.colors.textSecondary, textAlign: 'center', marginTop: 40 },
  card: {
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
    padding: 14,
    gap: 6,
  },
  row: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  title: { flex: 1, color: nvidiaTheme.colors.textPrimary, fontSize: 15, fontWeight: '700' },
  meta: { color: nvidiaTheme.colors.textMuted, fontSize: 12 },
});
