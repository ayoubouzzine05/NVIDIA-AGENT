import React, { useCallback, useEffect, useState } from 'react';
import { Alert, FlatList, RefreshControl, StyleSheet, Text, TouchableOpacity, View } from 'react-native';
import * as DocumentPicker from 'expo-document-picker';
import * as ImagePicker from 'expo-image-picker';
import { AppIcon } from '../components/VectorIcons';
import { useAppContext } from '../context/AppContext';
import { apiClient } from '../services/apiClient';
import { nvidiaTheme } from '../theme/nvidiaTheme';
import { UploadedFileItem } from '../types';

export const FileManagerScreen: React.FC<{ onAttachToChat: () => void }> = ({ onAttachToChat }) => {
  const { setAttachedFiles } = useAppContext();
  const [files, setFiles] = useState<UploadedFileItem[]>([]);
  const [refreshing, setRefreshing] = useState(false);

  const loadFiles = useCallback(async () => {
    setRefreshing(true);
    try {
      setFiles(await apiClient.listFiles());
    } catch {
      // ignore
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadFiles();
  }, [loadFiles]);

  const uploadDoc = async () => {
    try {
      const pick = await DocumentPicker.getDocumentAsync({ copyToCacheDirectory: true });
      if (pick.canceled || !pick.assets?.[0]) return;
      const a = pick.assets[0];
      await apiClient.uploadFile(a.uri, a.name, a.mimeType || 'application/octet-stream');
      loadFiles();
    } catch (err: any) {
      Alert.alert('Upload Failed', err?.message || 'Error uploading document.');
    }
  };

  const uploadImage = async () => {
    try {
      const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
      if (!perm.granted) {
        Alert.alert('Permission Required', 'Photo library permission is needed to select images.');
        return;
      }
      const res = await ImagePicker.launchImageLibraryAsync({ quality: 0.85 });
      if (res.canceled || !res.assets?.[0]) return;
      const a = res.assets[0];
      await apiClient.uploadFile(a.uri, a.fileName || 'image.jpg', a.mimeType || 'image/jpeg');
      loadFiles();
    } catch (err: any) {
      Alert.alert('Image Upload Failed', err?.message || 'Error uploading image.');
    }
  };

  const removeFile = (id: string) => {
    Alert.alert('Delete File', 'Delete this uploaded file from backend storage?', [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: async () => {
          await apiClient.deleteFile(id);
          loadFiles();
        },
      },
    ]);
  };

  return (
    <View style={styles.container}>
      <View style={styles.actionsRow}>
        <TouchableOpacity style={styles.primaryBtn} onPress={uploadDoc}>
          <AppIcon name="document-attach-outline" size={18} color="#0A0A0C" />
          <Text style={styles.primaryBtnText}>PDF / DOCX / XLSX / CSV</Text>
        </TouchableOpacity>
        <TouchableOpacity style={styles.secondaryBtn} onPress={uploadImage}>
          <AppIcon name="image-outline" size={18} color={nvidiaTheme.colors.nvidiaGreen} />
          <Text style={styles.secondaryBtnText}>Image</Text>
        </TouchableOpacity>
      </View>

      <FlatList
        data={files}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={loadFiles} tintColor={nvidiaTheme.colors.nvidiaGreen} />}
        ListEmptyComponent={<Text style={styles.empty}>No files uploaded yet.</Text>}
        renderItem={({ item }) => (
          <View style={styles.card}>
            <View style={styles.cardHeader}>
              <AppIcon
                name={item.is_image ? 'image-outline' : 'document-text-outline'}
                size={18}
                color={nvidiaTheme.colors.nvidiaGreen}
              />
              <Text style={styles.fileName} numberOfLines={1}>
                {item.original_name}
              </Text>
              <TouchableOpacity
                onPress={() => {
                  setAttachedFiles((prev) => [...prev.filter((f) => f.id !== item.id), item]);
                  onAttachToChat();
                }}
              >
                <AppIcon name="chatbox-ellipses-outline" size={18} color={nvidiaTheme.colors.info} />
              </TouchableOpacity>
              <TouchableOpacity onPress={() => removeFile(item.id)}>
                <AppIcon name="trash-outline" size={18} color={nvidiaTheme.colors.danger} />
              </TouchableOpacity>
            </View>
            <Text style={styles.meta}>
              {Math.max(1, Math.round(item.size_bytes / 1024))} KB • {item.mime_type}
            </Text>
            <Text style={styles.preview} numberOfLines={3}>
              {item.extracted_preview}
            </Text>
          </View>
        )}
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: nvidiaTheme.colors.bgPrimary },
  actionsRow: { flexDirection: 'row', gap: 10, padding: 12 },
  primaryBtn: {
    flex: 2,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    backgroundColor: nvidiaTheme.colors.nvidiaGreen,
    paddingVertical: 11,
    borderRadius: 10,
  },
  primaryBtnText: { color: '#0A0A0C', fontWeight: '700', fontSize: 13 },
  secondaryBtn: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.nvidiaGreenBorder,
    paddingVertical: 11,
    borderRadius: 10,
  },
  secondaryBtnText: { color: nvidiaTheme.colors.nvidiaGreen, fontWeight: '700', fontSize: 13 },
  list: { paddingHorizontal: 12, paddingBottom: 20, gap: 10 },
  empty: { color: nvidiaTheme.colors.textSecondary, textAlign: 'center', marginTop: 40 },
  card: {
    backgroundColor: nvidiaTheme.colors.bgCard,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: nvidiaTheme.colors.border,
    padding: 12,
    gap: 6,
  },
  cardHeader: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  fileName: { flex: 1, color: nvidiaTheme.colors.textPrimary, fontWeight: '700', fontSize: 14 },
  meta: { color: nvidiaTheme.colors.textMuted, fontSize: 11 },
  preview: { color: nvidiaTheme.colors.textSecondary, fontSize: 12, lineHeight: 17 },
});
