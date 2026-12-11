import React, { useState } from 'react';
import { SafeAreaView, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { LinearGradient } from 'expo-linear-gradient';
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
      <LinearGradient
        colors={nvidiaTheme.gradients.header as [string, string]}
        start={{ x: 0, y: 0 }}
        end={{ x: 1, y: 0 }}
        style={styles.header}
      >
        <View style={styles.headerLogo}>
          <LinearGradient
            colors={nvidiaTheme.gradients.green as [string, string]}
            style={styles.headerLogoInner}
          >
            <AppIcon name="hardware-chip" size={16} color="#0A0C0F" />
          </LinearGradient>
        </View>
        <View style={{ flex: 1 }}>
          <Text style={styles.headerTitle}>
            NVIDIA <Text style={{ color: nvidiaTheme.colors.nvidiaGreen }}>AGENT AI</Text>
          </Text>
          <Text style={styles.headerSubtitle}>Multi-Agent • Darija • Voice</Text>
        </View>
        <View style={styles.statusPill}>
          <View style={styles.statusDot} />
          <Text style={styles.statusText}>LIVE</Text>
        </View>
      </LinearGradient>

      <View style={styles.body}>{renderContent()}</View>

      <View style={styles.tabBar}>
        {navItems.map((item) => {
          const active = tab === item.key;
          return (
            <TouchableOpacity
              key={item.key}
              style={styles.tabItem}
              onPress={() => setTab(item.key)}
              activeOpacity={0.75}
            >
              <View style={[styles.tabIconWrap, active && styles.tabIconWrapActive]}>
                <AppIcon
                  name={item.icon}
                  size={19}
                  color={active ? nvidiaTheme.colors.nvidiaGreen : nvidiaTheme.colors.textMuted}
                />
              </View>
              <Text style={[styles.tabLabel, active && styles.tabLabelActive]} numberOfLines={1}>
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
    gap: 10,
    paddingHorizontal: 14,
    paddingVertical: 11,
    borderBottomWidth: 1,
    borderBottomColor: nvidiaTheme.colors.borderSoft,
  },
  headerLogo: {
    width: 34,
    height: 34,
    borderRadius: 10,
    backgroundColor: nvidiaTheme.colors.nvidiaGreenSoft,
    alignItems: 'center',
    justifyContent: 'center',
  },
  headerLogoInner: {
    width: 26,
    height: 26,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
  },
  headerTitle: {
    color: nvidiaTheme.colors.textPrimary,
    fontSize: 15,
    fontWeight: '800',
    letterSpacing: 0.6,
  },
  headerSubtitle: {
    color: nvidiaTheme.colors.textMuted,
    fontSize: 10,
    fontWeight: '600',
    letterSpacing: 0.4,
    marginTop: 1,
  },
  statusPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingHorizontal: 9,
    paddingVertical: 4,
    borderRadius: 999,
    backgroundColor: nvidiaTheme.colors.successSoft,
    borderWidth: 1,
    borderColor: 'rgba(52, 211, 153, 0.35)',
  },
  statusDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: nvidiaTheme.colors.success,
  },
  statusText: {
    color: nvidiaTheme.colors.success,
    fontSize: 9.5,
    fontWeight: '800',
    letterSpacing: 0.6,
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
    borderTopColor: nvidiaTheme.colors.borderSoft,
    paddingVertical: 7,
    paddingHorizontal: 4,
  },
  tabItem: { flex: 1, alignItems: 'center', gap: 2 },
  tabIconWrap: {
    paddingHorizontal: 14,
    paddingVertical: 4,
    borderRadius: 999,
  },
  tabIconWrapActive: {
    backgroundColor: nvidiaTheme.colors.nvidiaGreenSoft,
  },
  tabLabel: { color: nvidiaTheme.colors.textMuted, fontSize: 10.5, fontWeight: '600' },
  tabLabelActive: { color: nvidiaTheme.colors.nvidiaGreen, fontWeight: '700' },
});
