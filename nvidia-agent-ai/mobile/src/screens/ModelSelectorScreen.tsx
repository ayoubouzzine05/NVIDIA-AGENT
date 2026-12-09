import React, { useCallback, useEffect, useState } from 'react';
import { FlatList, RefreshControl, StyleSheet, Switch, Text, TouchableOpacity, View } from 'react-native';
import { AppIcon } from '../components/VectorIcons';
import { useAppContext } from '../context/AppContext';
import { apiClient } from '../services/apiClient';
import { nvidiaTheme } from '../theme/nvidiaTheme';
import { ModelInfo } from '../types';

export const ModelSelectorScreen: React.FC = () => {
  const { autoModelSelection, setAutoModelSelection, selectedModelId, setSelectedModelId } = useAppContext();
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadModels = useCallback(async (force = false) => {
    setRefreshing(true);
    try {
      setModels(await apiClient.listModels(force));
    } catch {
      // keep existing
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadModels(false);
  }, [loadModels]);

  return (
    <View style={styles.container}>
      <View style={styles.autoCard}>
        <View style={styles.autoTextCol}>
          <Text style={styles.autoTitle}>Automatic Task-Based Routing</Text>
          <Text style={styles.autoSub}>
            Selects coding, vision, fast, or reasoning NVIDIA NIM models automatically with fallback.
          </Text>
        </View>
        <Switch
          value={autoModelSelection}
          onValueChange={(v) => {
            setAutoModelSelection(v);
            apiClient.updateSettings({ auto_model_selection: v }).catch(() => {});
          }}
          trackColor={{ true: nvidiaTheme.colors.nvidiaGreen, false: '#374151' }}
        />
      </View>

      <FlatList
        data={models}
        keyExtractor={(m) => m.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => loadModels(true)} tintColor={nvidiaTheme.colors.nvidiaGreen} />}
        renderItem={({ item }) => {
          const selected = item.id === selectedModelId;
          return (
            <TouchableOpacity
              style={[styles.modelCard, selected && styles.modelCardActive]}
              onPress={() => {
                setSelectedModelId(item.id);
                setAutoModelSelection(false);
                apiClient.updateSettings({ default_model: item.id, auto_model_selection: false }).catch(() => {});
              }}
            >
              <View style={styles.row}>
                <AppIcon
                  name={selected ? 'checkmark-circle' : 'cube-outline'}
                  size={20}
                  color={selected ? nvidiaTheme.colors.nvidiaGreen : nvidiaTheme.colors.textSecondary}
                />
                <View style={{ flex: 1 }}>
                  <Text style={styles.modelName}>{item.name}</Text>
                  <Text style={styles.modelId}>{item.id}</Text>
                </View>
                {item.is_discovered && <Text style={styles.liveBadge}>LIVE</Text>}
              </View>
              <View style={styles.capsRow}>
                {item.capabilities.map((cap) => (
                  <View key={cap} style={styles.capChip}>
                    <Text style={styles.capText}>{cap}</Text>
                  </View>
                ))}
              </View>
            </TouchableOpacity>
          );
        }}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: nvidiaTheme.colors.bgPrimary },
  autoCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    margin: 12,
    padding: 14,
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.nvidiaGreenBorder,
  },
  autoTextCol: { flex: 1, gap: 3 },
  autoTitle: { color: nvidiaTheme.colors.textPrimary, fontWeight: '700', fontSize: 14 },
  autoSub: { color: nvidiaTheme.colors.textSecondary, fontSize: 12 },
  list: { paddingHorizontal: 12, paddingBottom: 20, gap: 10 },
  modelCard: {
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
    padding: 12,
    gap: 8,
  },
  modelCardActive: { borderColor: nvidiaTheme.colors.nvidiaGreen },
  row: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  modelName: { color: nvidiaTheme.colors.textPrimary, fontWeight: '700', fontSize: 14 },
  modelId: { color: nvidiaTheme.colors.textMuted, fontSize: 11 },
  liveBadge: {
    color: '#0A0A0C',
    backgroundColor: nvidiaTheme.colors.nvidiaGreen,
    fontSize: 10,
    fontWeight: '800',
    paddingHorizontal: 6,
    paddingVertical: 2,
    borderRadius: 6,
  },
  capsRow: { flexDirection: 'row', flexWrap: 'wrap', gap: 6 },
  capChip: {
    backgroundColor: nvidiaTheme.colors.bgElevated,
    borderRadius: 6,
    paddingHorizontal: 8,
    paddingVertical: 3,
  },
  capText: { color: nvidiaTheme.colors.textSecondary, fontSize: 11 },
});
