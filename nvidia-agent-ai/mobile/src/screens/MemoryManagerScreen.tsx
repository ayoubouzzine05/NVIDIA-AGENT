import React, { useCallback, useEffect, useState } from 'react';
import { Alert, FlatList, RefreshControl, StyleSheet, Text, TextInput, TouchableOpacity, View } from 'react-native';
import { AppIcon } from '../components/VectorIcons';
import { apiClient } from '../services/apiClient';
import { nvidiaTheme } from '../theme/nvidiaTheme';
import { MemoryItem } from '../types';

export const MemoryManagerScreen: React.FC = () => {
  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [newMemory, setNewMemory] = useState('');
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    setRefreshing(true);
    try {
      setMemories(await apiClient.listMemories());
    } catch {
      // ignore
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const addMemory = async () => {
    const txt = newMemory.trim();
    if (!txt) return;
    await apiClient.createMemory(txt, 'user', 4);
    setNewMemory('');
    load();
  };

  const remove = async (id: string) => {
    await apiClient.deleteMemory(id);
    load();
  };

  const clearAll = () => {
    Alert.alert('Clear All Memories', 'Delete all saved persistent memories?', [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Clear All',
        style: 'destructive',
        onPress: async () => {
          await apiClient.clearMemories();
          load();
        },
      },
    ]);
  };

  return (
    <View style={styles.container}>
      <View style={styles.addRow}>
        <TextInput
          style={styles.input}
          value={newMemory}
          onChangeText={setNewMemory}
          placeholder="Add a persistent fact or preference..."
          placeholderTextColor={nvidiaTheme.colors.textMuted}
        />
        <TouchableOpacity style={styles.addBtn} onPress={addMemory}>
          <AppIcon name="add" size={20} color="#0A0A0C" />
        </TouchableOpacity>
      </View>

      {memories.length > 0 && (
        <TouchableOpacity style={styles.clearBtn} onPress={clearAll}>
          <Text style={styles.clearText}>Clear All Memories ({memories.length})</Text>
        </TouchableOpacity>
      )}

      <FlatList
        data={memories}
        keyExtractor={(m) => m.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={load} tintColor={nvidiaTheme.colors.nvidiaGreen} />}
        ListEmptyComponent={<Text style={styles.empty}>No saved memories yet.</Text>}
        renderItem={({ item }) => (
          <View style={styles.card}>
            <View style={styles.row}>
              <AppIcon name="bookmark-outline" size={16} color={nvidiaTheme.colors.nvidiaGreen} />
              <Text style={styles.content}>{item.content}</Text>
              <TouchableOpacity onPress={() => remove(item.id)}>
                <AppIcon name="trash-outline" size={18} color={nvidiaTheme.colors.danger} />
              </TouchableOpacity>
            </View>
            <Text style={styles.meta}>
              {item.category} • importance {item.importance}/5
            </Text>
          </View>
        )}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: nvidiaTheme.colors.bgPrimary },
  addRow: { flexDirection: 'row', gap: 8, padding: 12 },
  input: {
    flex: 1,
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
    borderRadius: 10,
    color: nvidiaTheme.colors.textPrimary,
    paddingHorizontal: 12,
    paddingVertical: 9,
  },
  addBtn: {
    backgroundColor: nvidiaTheme.colors.nvidiaGreen,
    borderRadius: 10,
    paddingHorizontal: 14,
    justifyContent: 'center',
  },
  clearBtn: { alignSelf: 'flex-end', paddingHorizontal: 14, paddingBottom: 8 },
  clearText: { color: nvidiaTheme.colors.danger, fontSize: 12, fontWeight: '700' },
  list: { paddingHorizontal: 12, paddingBottom: 20, gap: 8 },
  empty: { color: nvidiaTheme.colors.textSecondary, textAlign: 'center', marginTop: 40 },
  card: {
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
    padding: 12,
    gap: 6,
  },
  row: { flexDirection: 'row', alignItems: 'flex-start', gap: 8 },
  content: { flex: 1, color: nvidiaTheme.colors.textPrimary, fontSize: 14 },
  meta: { color: nvidiaTheme.colors.textMuted, fontSize: 11 },
});
