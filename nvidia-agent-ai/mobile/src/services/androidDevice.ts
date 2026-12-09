import { Linking, Platform, Share } from 'react-native';
import * as Calendar from 'expo-calendar';
import * as IntentLauncher from 'expo-intent-launcher';
import { PendingDeviceAction } from '../types';

export async function executeApprovedAndroidAction(
  action: PendingDeviceAction
): Promise<{ success: boolean; message: string }> {
  if (!action) {
    return { success: false, message: 'No action provided.' };
  }

  try {
    switch (action.action_type) {
      case 'open_url': {
        const url = String(action.payload.url || '');
        if (!url.startsWith('http://') && !url.startsWith('https://')) {
          return { success: false, message: 'Invalid URL scheme.' };
        }
        const canOpen = await Linking.canOpenURL(url);
        if (!canOpen) {
          return { success: false, message: `Cannot open URL: ${url}` };
        }
        await Linking.openURL(url);
        return { success: true, message: `Opened ${url}` };
      }

      case 'share_text': {
        const text = String(action.payload.text || '');
        await Share.share({ message: text });
        return { success: true, message: 'Opened Android share sheet.' };
      }

      case 'open_app': {
        const pkg = String(action.payload.package_name || '').trim();
        if (Platform.OS === 'android' && pkg) {
          await IntentLauncher.startActivityAsync('android.intent.action.MAIN', {
            packageName: pkg,
          });
          return { success: true, message: `Launched ${action.payload.app_name || pkg}` };
        }
        return {
          success: false,
          message:
            'Opening third-party apps requires an explicit Android package name (e.g. com.whatsapp) installed on the device.',
        };
      }

      case 'create_reminder': {
        const { status } = await Calendar.requestCalendarPermissionsAsync();
        if (status !== 'granted') {
          return { success: false, message: 'Calendar permission denied by user.' };
        }
        const calendars = await Calendar.getCalendarsAsync(Calendar.EntityTypes.EVENT);
        const writable = calendars.find((c) => c.allowsModifications) || calendars[0];
        if (!writable) {
          return { success: false, message: 'No writable calendar found on device.' };
        }
        const start = new Date(Date.now() + 3600 * 1000);
        const end = new Date(start.getTime() + 1800 * 1000);
        await Calendar.createEventAsync(writable.id, {
          title: String(action.payload.title || 'NVIDIA Agent AI Reminder'),
          notes: String(action.payload.notes || ''),
          startDate: start,
          endDate: end,
        });
        return { success: true, message: 'Reminder event created in device calendar.' };
      }

      default:
        return { success: false, message: `Unsupported action type: ${action.action_type}` };
    }
  } catch (err: any) {
    return { success: false, message: err?.message || 'Android action failed.' };
  }
}
