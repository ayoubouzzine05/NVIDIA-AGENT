import React, { useState } from 'react';
import { SafeAreaView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { AppIcon } from './src/components/VectorIcons';
import { AppProvider, useAppContext } from './src/context/AppContext';
import { TRANSLATIONS } from './src/i18n/translations';
import { AgentActivityScreen } from './src/screens/AgentActivityScreen';
import { ChatScreen } from './src/screens/ChatScreen';
import { FileManagerScreen } from './src/screens/FileManagerScreen';
import { HistoryScreen } from './src/screens/HistoryScreen';
import { MemoryManagerScreen } from './src/screens/MemoryManagerScreen';
import { ModelSelectorScreen } from './src/screens/ModelSelectorScreen';
import { PermissionsScreen } from './src/screens/PermissionsScreen';
import { SettingsScreen } from './src/screens/SettingsScreen';
import { nvidiaTheme } from './src/theme/nvidiaTheme';

type MainTab = 'chat' | 'agents' | 'history' | 'files' | 'more';
type MoreSubScreen = 'settings' | 'models' | 'memory' | 'permissions';

const MainShell: React.FC = () => {
  const { language } = useAppContext();
  const [tab, setTab] = useState<MainTab>('chat');
  const [moreScreen, setMoreScreen] = useState<MoreSubScreen>('settings');
  const t = TRANSLATIONS[language];

  const renderContent = () => {
    switch (tab) {
      case 'chat':
        return <ChatScreen />;
      case 'agents':
        return <AgentActivityScreen />;
      case 'history':
        return <HistoryScreen onOpenChat={() => setTab('chat')} />;
      case 'files':
        return <FileManagerScreen onAttachToChat={() => setTab('chat')} />;
      case 'more':
        return (
          <View style={{ flex: 1 }}>
            <View style={styles.subNav}>
              {(
                [
                  ['settings', 'Settings'],
                  ['models', 'Models'],
                  ['memory', 'Memory'],
                  ['permissions', 'Android'],
                ] as Array<[MoreSubScreen, string]>
              ).map(([key, label]) => (
                <TouchableOpacity
                  key={key}
                  style={[styles.subNavBtn, moreScreen === key && styles.subNavBtnActive]}
                  onPress={() => setMoreScreen(key)}
                >
                  <Text style={[styles.subNavText, moreScreen === key && styles.subNavTextActive]}>
                    {label}
                  </Text>
                </TouchableOpacity>
              ))}
            </View>
            {moreScreen === 'settings' && <SettingsScreen />}
            {moreScreen === 'models' && <ModelSelectorScreen />}
            {moreScreen === 'memory' && <MemoryManagerScreen />}
            {moreScreen === 'permissions' && <PermissionsScreen />}
          </View>
        );
    }
  };

  const navItems: Array<{ key: MainTab; label: string; icon: any }> = [
    { key: 'chat', label: t.tabChat, icon: 'chatbubbles-outline' },
    { key: 'agents', label: t.tabAgents, icon: 'git-network-outline' },
    { key: 'history', label: t.tabHistory, icon: 'time-outline' },
    { key: 'files', label: t.tabFiles, icon: 'folder-open-outline' },
    { key: 'more', label: t.tabMore, icon: 'settings-outline' },
  ];

  return (
    <SafeAreaView style={styles.safeArea}>
      <StatusBar style="light" backgroundColor={nvidiaTheme.colors.bgPrimary} />
      <View style={styles.header}>
        <AppIcon name="hardware-chip" size={20} color={nvidiaTheme.colors.nvidiaGreen} />
        <Text style={styles.headerTitle}>NVIDIA AGENT AI</Text>
      </View>

      <View style={styles.body}>{renderContent()}</View>

      <View style={styles.tabBar}>
        {navItems.map((item) => {
          const active = tab === item.key;
          return (
            <TouchableOpacity key={item.key} style={styles.tabItem} onPress={() => setTab(item.key)}>
              <AppIcon
                name={item.icon}
                size={20}
                color={active ? nvidiaTheme.colors.nvidiaGreen : nvidiaTheme.colors.textMuted}
              />
              <Text style={[styles.tabLabel, active && { color: nvidiaTheme.colors.nvidiaGreen }]}>
                {item.label}
              </Text>
            </TouchableOpacity>
          );
        })}
      </View>
    </SafeAreaView>
  );
};

export default function App() {
  return (
    <AppProvider>
      <MainShell />
    </AppProvider>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: nvidiaTheme.colors.bgPrimary },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    paddingHorizontal: 14,
    paddingVertical: 10,
    backgroundColor: nvidiaTheme.colors.bgSecondary,
    borderBottomWidth: 1,
    borderBottomColor: nvidiaTheme.colors.border,
  },
  headerTitle: {
    color: nvidiaTheme.colors.textPrimary,
    fontSize: 15,
    fontWeight: '800',
    letterSpacing: 0.8,
  },
  body: { flex: 1 },
  subNav: {
    flexDirection: 'row',
    padding: 8,
    gap: 6,
    backgroundColor: nvidiaTheme.colors.bgSecondary,
    borderBottomWidth: 1,
    borderBottomColor: nvidiaTheme.colors.border,
  },
  subNavBtn: {
    flex: 1,
    paddingVertical: 7,
    borderRadius: 8,
    alignItems: 'center',
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
  },
  subNavBtnActive: {
    backgroundColor: nvidiaTheme.colors.nvidiaGreenSoft,
    borderColor: nvidiaTheme.colors.nvidiaGreen,
  },
  subNavText: { color: nvidiaTheme.colors.textSecondary, fontSize: 12, fontWeight: '600' },
  subNavTextActive: { color: nvidiaTheme.colors.nvidiaGreen },
  tabBar: {
    flexDirection: 'row',
    backgroundColor: nvidiaTheme.colors.bgSecondary,
    borderTopWidth: 1,
    borderTopColor: nvidiaTheme.colors.border,
    paddingVertical: 8,
  },
  tabItem: { flex: 1, alignItems: 'center', gap: 3 },
  tabLabel: { color: nvidiaTheme.colors.textMuted, fontSize: 11, fontWeight: '600' },
});
