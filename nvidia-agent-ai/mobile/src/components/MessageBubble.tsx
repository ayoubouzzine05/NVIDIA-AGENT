import React from 'react';
import { Linking, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { nvidiaTheme } from '../theme/nvidiaTheme';
import { ChatMessage } from '../types';
import { AppIcon } from './VectorIcons';

interface Props {
  message: ChatMessage;
  onSpeak?: (text: string) => void;
}

export const MessageBubble: React.FC<Props> = ({ message, onSpeak }) => {
  const isUser = message.role === 'user';

  return (
    <View style={[styles.row, isUser ? styles.rowUser : styles.rowAssistant]}>
      {!isUser && (
        <LinearGradient colors={nvidiaTheme.gradients.green as [string, string]} style={styles.avatar}>
          <AppIcon name="hardware-chip" size={16} color="#0A0C0F" />
        </LinearGradient>
      )}

      <View style={styles.bubbleWrap}>
        {isUser ? (
          <LinearGradient
            colors={nvidiaTheme.gradients.userBubble as [string, string]}
            start={{ x: 0, y: 0 }}
            end={{ x: 1, y: 1 }}
            style={[styles.bubble, styles.userBubble]}
          >
            <Text style={styles.userText} selectable>
              {message.content}
            </Text>
          </LinearGradient>
        ) : (
          <View style={[styles.bubble, styles.assistantBubble]}>
            <View style={styles.badgeRow}>
              <View style={styles.dot} />
              <Text style={styles.roleLabel} numberOfLines={1}>
                {message.model_used || 'NVIDIA Agent AI'}
              </Text>
              {onSpeak && (
                <TouchableOpacity
                  onPress={() => onSpeak(message.content)}
                  style={styles.speakBtn}
                  hitSlop={{ top: 8, bottom: 8, left: 8, right: 8 }}
                >
                  <AppIcon name="volume-high-outline" size={15} color={nvidiaTheme.colors.nvidiaGreen} />
                </TouchableOpacity>
              )}
            </View>

            <Text style={styles.assistantText} selectable>
              {message.content}
            </Text>

            {!!message.sources?.length && (
              <View style={styles.sourcesBox}>
                <View style={styles.sourcesHeader}>
                  <AppIcon name="shield-checkmark-outline" size={12} color={nvidiaTheme.colors.success} />
                  <Text style={styles.sourcesTitle}>Verified Sources</Text>
                </View>
                {message.sources.map((src, idx) => (
                  <TouchableOpacity
                    key={`${src.url}-${idx}`}
                    onPress={() => Linking.openURL(src.url).catch(() => {})}
                    style={styles.sourceLinkRow}
                  >
                    <AppIcon name="link-outline" size={12} color={nvidiaTheme.colors.info} />
                    <Text style={styles.sourceText} numberOfLines={1}>
                      {src.title || src.url}
                    </Text>
                  </TouchableOpacity>
                ))}
              </View>
            )}
          </View>
        )}
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  row: {
    flexDirection: 'row',
    marginVertical: 7,
    alignItems: 'flex-end',
  },
  rowUser: {
    justifyContent: 'flex-end',
  },
  rowAssistant: {
    justifyContent: 'flex-start',
  },
  avatar: {
    width: 30,
    height: 30,
    borderRadius: 15,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 8,
    marginBottom: 2,
  },
  bubbleWrap: {
    maxWidth: '86%',
  },
  bubble: {
    borderRadius: nvidiaTheme.radius.lg,
    paddingHorizontal: 14,
    paddingVertical: 11,
  },
  userBubble: {
    borderTopRightRadius: 6,
    ...nvidiaTheme.shadow.green,
  },
  assistantBubble: {
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.borderSoft,
    borderTopLeftRadius: 6,
    ...nvidiaTheme.shadow.card,
  },
  userText: {
    color: '#FFFFFF',
    fontSize: 15,
    lineHeight: 21,
  },
  assistantText: {
    color: nvidiaTheme.colors.textPrimary,
    fontSize: 15,
    lineHeight: 22,
  },
  badgeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginBottom: 6,
  },
  dot: {
    width: 6,
    height: 6,
    borderRadius: 3,
    backgroundColor: nvidiaTheme.colors.nvidiaGreen,
  },
  roleLabel: {
    flex: 1,
    fontSize: 10.5,
    fontWeight: '700',
    letterSpacing: 0.3,
    color: nvidiaTheme.colors.nvidiaGreen,
  },
  speakBtn: {
    padding: 2,
  },
  sourcesBox: {
    marginTop: 10,
    paddingTop: 9,
    borderTopWidth: 1,
    borderTopColor: nvidiaTheme.colors.borderSoft,
    gap: 6,
  },
  sourcesHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
  },
  sourcesTitle: {
    color: nvidiaTheme.colors.success,
    fontSize: 10.5,
    fontWeight: '700',
    letterSpacing: 0.3,
  },
  sourceLinkRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  sourceText: {
    color: nvidiaTheme.colors.info,
    fontSize: 12,
    flex: 1,
  },
});
