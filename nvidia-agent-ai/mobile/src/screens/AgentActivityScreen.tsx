import React, { useCallback, useEffect, useState } from 'react';
import { RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { AppIcon } from '../components/VectorIcons';
import { useAppContext } from '../context/AppContext';
import { apiClient } from '../services/apiClient';
import { nvidiaTheme } from '../theme/nvidiaTheme';
import { AgentRunRecord, AgentStepRecord } from '../types';

export const AgentActivityScreen: React.FC = () => {
  const { latestAgentSteps } = useAppContext();
  const [runs, setRuns] = useState<AgentRunRecord[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadRuns = useCallback(async () => {
    setRefreshing(true);
    try {
      const data = await apiClient.getAgentActivity();
      setRuns(data);
    } catch {
      // Ignore offline error; latestAgentSteps remains visible
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadRuns();
  }, [loadRuns]);

  const renderStep = (step: AgentStepRecord) => {
    const color =
      step.status === 'completed'
        ? nvidiaTheme.colors.nvidiaGreen
        : step.status === 'failed'
        ? nvidiaTheme.colors.danger
        : step.status === 'awaiting_approval'
        ? nvidiaTheme.colors.warning
        : nvidiaTheme.colors.info;

    return (
      <View key={step.step_id} style={styles.stepCard}>
        <View style={styles.stepHeader}>
          <View style={styles.agentBadge}>
            <AppIcon name="git-network-outline" size={15} color={color} />
            <Text style={[styles.agentName, { color }]}>{step.agent_name} Agent</Text>
          </View>
          <Text style={styles.metaText}>
            {step.status.toUpperCase()} • {step.duration_ms}ms
          </Text>
        </View>
        <Text style={styles.taskText}>{step.task_description}</Text>
        {!!step.model_used && <Text style={styles.modelText}>Model: {step.model_used}</Text>}
        {!!step.output_summary && (
          <Text style={styles.summaryText} numberOfLines={4}>
            {step.output_summary}
          </Text>
        )}
        {!!step.verified_facts.length && (
          <Text style={styles.factText}>Verified: {step.verified_facts.join(' | ')}</Text>
        )}
        {!!step.assumptions.length && (
          <Text style={styles.warnText}>Notes: {step.assumptions.join(' | ')}</Text>
        )}
      </View>
    );
  };

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadRuns} tintColor={nvidiaTheme.colors.nvidiaGreen} />}
    >
      <Text style={styles.sectionTitle}>Latest Active Pipeline</Text>
      {latestAgentSteps.length === 0 ? (
        <Text style={styles.emptyText}>Send a message in Chat to inspect live multi-agent execution.</Text>
      ) : (
        latestAgentSteps.map(renderStep)
      )}

      <Text style={[styles.sectionTitle, { marginTop: 20 }]}>Recent Orchestration Runs</Text>
      {runs.map((run) => (
        <View key={run.id} style={styles.runCard}>
          <Text style={styles.runPrompt} numberOfLines={2}>
            {run.user_message}
          </Text>
          <Text style={styles.metaText}>
            Status: {run.status} • {run.steps.length} steps
          </Text>
        </View>
      ))}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: nvidiaTheme.colors.bgPrimary },
  content: { padding: 14, gap: 10 },
  sectionTitle: { color: nvidiaTheme.colors.nvidiaGreen, fontSize: 15, fontWeight: '800' },
  emptyText: { color: nvidiaTheme.colors.textSecondary, fontSize: 13 },
  stepCard: {
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
    padding: 12,
    gap: 5,
  },
  stepHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  agentBadge: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  agentName: { fontSize: 14, fontWeight: '700' },
  metaText: { color: nvidiaTheme.colors.textMuted, fontSize: 11 },
  taskText: { color: nvidiaTheme.colors.textPrimary, fontSize: 13, fontWeight: '600' },
  modelText: { color: nvidiaTheme.colors.info, fontSize: 11 },
  summaryText: { color: nvidiaTheme.colors.textSecondary, fontSize: 12, lineHeight: 18 },
  factText: { color: nvidiaTheme.colors.success, fontSize: 11 },
  warnText: { color: nvidiaTheme.colors.warning, fontSize: 11 },
  runCard: {
    backgroundColor: nvidiaTheme.colors.bgSecondary,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
    padding: 10,
    gap: 4,
  },
  runPrompt: { color: nvidiaTheme.colors.textPrimary, fontSize: 13, fontWeight: '600' },
});
