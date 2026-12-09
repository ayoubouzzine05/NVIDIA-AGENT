import * as Speech from 'expo-speech';
import { Audio } from 'expo-av';
import { LanguageCode } from '../types';

const LOCALE_MAP: Record<LanguageCode, string> = {
  darija: 'ar-MA',
  ar: 'ar-SA',
  fr: 'fr-FR',
  en: 'en-US',
};

export async function requestMicrophonePermission(): Promise<boolean> {
  const { status } = await Audio.requestPermissionsAsync();
  return status === 'granted';
}

export async function getMicrophonePermissionStatus(): Promise<string> {
  const { status } = await Audio.getPermissionsAsync();
  return status;
}

export function speakText(
  text: string,
  language: LanguageCode,
  onDone?: () => void,
  onError?: () => void
): void {
  Speech.stop();
  const clean = text.replace(/[*#`]/g, '').slice(0, 3500);
  Speech.speak(clean, {
    language: LOCALE_MAP[language] || 'ar-MA',
    pitch: 1.0,
    rate: 0.96,
    onDone,
    onStopped: onDone,
    onError,
  });
}

export function stopSpeech(): void {
  Speech.stop();
}

export async function isSpeaking(): Promise<boolean> {
  return Speech.isSpeakingAsync();
}

export const VOICE_ENGINE_NOTES =
  'Text-to-speech uses Android native TTS (ar-MA / ar-SA / fr-FR / en-US). ' +
  'Moroccan Darija speech recognition depends on the device Google Speech Services / keyboard voice engine; ' +
  'full native Darija dialect accuracy is not guaranteed on all Android devices.';
