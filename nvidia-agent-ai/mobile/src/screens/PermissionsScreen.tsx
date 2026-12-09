import React, { useEffect, useState } from 'react';
import { Alert, ScrollView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import * as Calendar from 'expo-calendar';
import { AppIcon } from '../components/VectorIcons';
import { executeApprovedAndroidAction } from '../services/androidDevice';
import { getMicrophonePermissionStatus, requestMicrophonePermission, VOICE_ENGINE_NOTES } from '../services/voiceService';
import { nvidiaTheme } from '../theme/nvidiaTheme';

export const PermissionsScreen: React.FC = () => {
  const [micStatus, setMicStatus] = useState('unknown');
  const [calStatus, setCalStatus] = useState('unknown');

  const refreshStatuses = async () => {
    setMicStatus(await getMicrophonePermissionStatus());
    const cal = await Calendar.getCalendarPermissionsAsync();
    setCalStatus(cal.status);
  };

  useEffect(() => {
    refreshStatuses();
  }, []);

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <View style={styles.card}>
        <Text style={styles.title}>Android Runtime Permissions</Text>
        <View style={styles.permRow}>
          <AppIcon name="mic-outline" size={18} color={nvidiaTheme.colors.nvidiaGreen} />
          <Text style={styles.permLabel}>Microphone: {micStatus}</Text>
          <TouchableOpacity
            style={styles.btn}
            onPress={async () => {
              await requestMicrophonePermission();
              refreshStatuses();
            }}
          >
            <Text style={styles.btnText}>Request</Text>
          </TouchableOpacity>
        </View>

        <View style={styles.permRow}>
          <AppIcon name="calendar-outline" size={18} color={nvidiaTheme.colors.nvidiaGreen} />
          <Text style={styles.permLabel}>Calendar / Reminders: {calStatus}</Text>
          <TouchableOpacity
            style={styles.btn}
            onPress={async () => {
              await Calendar.requestCalendarPermissionsAsync();
              refreshStatuses();
            }}
          >
            <Text style={styles.btnText}>Request</Text>
          </TouchableOpacity>
        </View>
      </View>

      <View style={styles.card}>
        <Text style={styles.title}>Authorized Android Integrations</Text>
        <Text style={styles.note}>
          All external actions require explicit user confirmation and follow Android security boundaries.
        </Text>

        <TouchableOpacity
          style={styles.testActionBtn}
          onPress={() =>
            Alert.alert('Confirm Action', 'Open NVIDIA NIM portal in browser?', [
              { text: 'Cancel', style: 'cancel' },
              {
                text: 'Open',
                onPress: () =>
                  executeApprovedAndroidAction({
                    action_id: 'test_url',
                    action_type: 'open_url',
                    title: 'Open NVIDIA Build',
                    description: 'Open build.nvidia.com',
                    payload: { url: 'https://build.nvidia.com' },
                    requires_confirmation: true,
                  }),
              },
            ])
          }
        >
          <AppIcon name="globe-outline" size={18} color={nvidiaTheme.colors.nvidiaGreen} />
          <Text style={styles.testActionText}>Test Open Website (build.nvidia.com)</Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={styles.testActionBtn}
          onPress={() =>
            executeApprovedAndroidAction({
              action_id: 'test_share',
              action_type: 'share_text',
              title: 'Share',
              description: 'Share via Android sheet',
              payload: { text: 'NVIDIA Agent AI - Multi-Agent Android Assistant' },
              requires_confirmation: true,
            })
          }
        >
          <AppIcon name="share-social-outline" size={18} color={nvidiaTheme.colors.nvidiaGreen} />
          <Text style={styles.testActionText}>Test Android Share Sheet</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.card}>
        <Text style={styles.title}>Voice & Capability Transparency</Text>
        <Text style={styles.note}>{VOICE_ENGINE_NOTES}</Text>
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
    gap: 10,
  },
  title: { color: nvidiaTheme.colors.nvidiaGreen, fontSize: 15, fontWeight: '700' },
  permRow: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  permLabel: { flex: 1, color: nvidiaTheme.colors.textPrimary, fontSize: 13 },
  btn: {
    backgroundColor: nvidiaTheme.colors.nvidiaGreen,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 8,
  },
  btnText: { color: '#0A0A0C', fontWeight: '700', fontSize: 12 },
  note: { color: nvidiaTheme.colors.textSecondary, fontSize: 12, lineHeight: 18 },
  testActionBtn: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    backgroundColor: nvidiaTheme.colors.bgSecondary,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
    borderRadius: 10,
    padding: 12,
  },
  testActionText: { color: nvidiaTheme.colors.textPrimary, fontSize: 13, fontWeight: '600' },
});
