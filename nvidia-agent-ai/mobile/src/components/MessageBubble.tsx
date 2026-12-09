import React from 'react';
import { Linking, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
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
    <View style={[styles.container, isUser ? styles.userContainer : styles.assistantContainer]}>
      <View style={styles.headerRow}>
        <View style={styles.badgeRow}>
          <AppIcon
            name={isUser ? 'person-circle-outline' : 'hardware-chip-outline'}
            size={15}
            color={isUser ? nvidiaTheme.colors.textSecondary : nvidiaTheme.colors.nvidiaGreen}
          />
          <Text style={[styles.roleLabel, !isUser && { color: nvidiaTheme.colors.nvidiaGreen }]}>
            {isUser ? 'You' : message.model_used || 'NVIDIA Agent AI'}
          </Text>
        </View>
        {!isUser && onSpeak && (
          <TouchableOpacity onPress={() => onSpeak(message.content)} style={styles.speakBtn}>
            <AppIcon name="volume-high-outline" size={16} color={nvidiaTheme.colors.nvidiaGreen} />
          </TouchableOpacity>
        )}
      </View>

      <Text style={styles.bodyText} selectable>
        {message.content}
      </Text>

      {!!message.sources?.length && (
        <View style={styles.sourcesBox}>
          <Text style={styles.sourcesTitle}>Verified Sources</Text>
          {message.sources.map((src, idx) => (
            <TouchableOpacity
              key={`${src.url}-${idx}`}
              onPress={() => Linking.openURL(src.url).catch(() => {})}
              style={styles.sourceLinkRow}
            >
              <AppIcon name="link-outline" size={13} color={nvidiaTheme.colors.info} />
              <Text style={styles.sourceText} numberOfLines={1}>
                {src.title || src.url}
              </Text>
            </TouchableOpacity>
          ))}
        </View>
      )}
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    borderRadius: nvidiaTheme.radius.md,
    padding: nvidiaTheme.spacing.md,
    marginVertical: 6,
    borderWidth: 1,
  },
  userContainer: {
    backgroundColor: nvidiaTheme.colors.bgElevated,
    borderColor: nvidiaTheme.colors.border,
    alignSelf: 'flex-end',
    maxWidth: '88%',
  },
  assistantContainer: {
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderColor: nvidiaTheme.colors.nvidiaGreenBorder,
    alignSelf: 'flex-start',
    width: '96%',
  },
  headerRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 6,
  },
  badgeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  roleLabel: {
    fontSize: 11,
    fontWeight: '700',
    color: nvidiaTheme.colors.textSecondary,
  },
  speakBtn: {
    padding: 4,
  },
  bodyText: {
    color: nvidiaTheme.colors.textPrimary,
    fontSize: 15,
    lineHeight: 22,
  },
  sourcesBox: {
    marginTop: 10,
    paddingTop: 8,
    borderTopWidth: 1,
    borderTopColor: nvidiaTheme.colors.border,
    gap: 4,
  },
  sourcesTitle: {
    color: nvidiaTheme.colors.textSecondary,
    fontSize: 11,
    fontWeight: '700',
    marginBottom: 2,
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
