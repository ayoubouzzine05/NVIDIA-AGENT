import React from 'react';
import { Modal, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import { nvidiaTheme } from '../theme/nvidiaTheme';
import { PendingDeviceAction } from '../types';
import { AppIcon } from './VectorIcons';

interface Props {
  action: PendingDeviceAction | null;
  title: string;
  approveLabel: string;
  cancelLabel: string;
  onApprove: (action: PendingDeviceAction) => void;
  onCancel: (action: PendingDeviceAction) => void;
}

export const ConfirmationModal: React.FC<Props> = ({
  action,
  title,
  approveLabel,
  cancelLabel,
  onApprove,
  onCancel,
}) => {
  if (!action) return null;

  return (
    <Modal visible transparent animationType="fade">
      <View style={styles.overlay}>
        <View style={styles.card}>
          <View style={styles.titleRow}>
            <AppIcon name="shield-checkmark-outline" size={22} color={nvidiaTheme.colors.nvidiaGreen} />
            <Text style={styles.title}>{title}</Text>
          </View>
          <Text style={styles.actionTitle}>{action.title}</Text>
          <Text style={styles.description}>{action.description}</Text>

          <View style={styles.btnRow}>
            <TouchableOpacity style={styles.cancelBtn} onPress={() => onCancel(action)}>
              <Text style={styles.cancelText}>{cancelLabel}</Text>
            </TouchableOpacity>
            <TouchableOpacity style={styles.approveBtn} onPress={() => onApprove(action)}>
              <Text style={styles.approveText}>{approveLabel}</Text>
            </TouchableOpacity>
          </View>
        </View>
      </View>
    </Modal>
  );
};

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.75)',
    justifyContent: 'center',
    padding: 20,
  },
  card: {
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderRadius: nvidiaTheme.radius.lg,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.nvidiaGreenBorder,
    padding: 20,
    gap: 10,
  },
  titleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  title: {
    color: nvidiaTheme.colors.nvidiaGreen,
    fontSize: 16,
    fontWeight: '700',
  },
  actionTitle: {
    color: nvidiaTheme.colors.textPrimary,
    fontSize: 15,
    fontWeight: '600',
  },
  description: {
    color: nvidiaTheme.colors.textSecondary,
    fontSize: 13,
    lineHeight: 19,
  },
  btnRow: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: 10,
    marginTop: 8,
  },
  cancelBtn: {
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: nvidiaTheme.radius.sm,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
  },
  cancelText: {
    color: nvidiaTheme.colors.textSecondary,
    fontWeight: '600',
  },
  approveBtn: {
    paddingVertical: 10,
    paddingHorizontal: 18,
    borderRadius: nvidiaTheme.radius.sm,
    backgroundColor: nvidiaTheme.colors.nvidiaGreen,
  },
  approveText: {
    color: '#0A0A0C',
    fontWeight: '700',
  },
});
