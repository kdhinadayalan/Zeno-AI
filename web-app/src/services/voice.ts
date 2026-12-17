import { getTokens } from './api';

let activeAudio: HTMLAudioElement | null = null;
let activeAudioUrl: string | null = null;

export function stopZenoSpeech() {
  if (activeAudio) {
    activeAudio.pause();
    activeAudio = null;
  }
  if (activeAudioUrl) {
    URL.revokeObjectURL(activeAudioUrl);
    activeAudioUrl = null;
  }
  if ('speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
}

function speakWithBrowserFemaleVoice(text: string, language: string, rate: number) {
  if (!('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const utter = new SpeechSynthesisUtterance(text.slice(0, 1200));
  const isTamil = language.startsWith('ta') || /[\u0B80-\u0BFF]/.test(text);
  utter.lang = isTamil ? 'ta-IN' : 'en-IN';
  utter.rate = rate;

  const voices = window.speechSynthesis.getVoices();
  const preferred = voices.find((v) => {
    const n = v.name.toLowerCase();
    const langMatch = isTamil ? v.lang.toLowerCase().startsWith('ta') : v.lang.toLowerCase().startsWith('en');
    const femaleHint =
      n.includes('female') ||
      n.includes('neerja') ||
      n.includes('heera') ||
      n.includes('pallavi') ||
      n.includes('zira') ||
      n.includes('aria') ||
      n.includes('samantha') ||
      n.includes('google');
    return langMatch && femaleHint;
  });
  if (preferred) utter.voice = preferred;
  window.speechSynthesis.speak(utter);
}

export async function speakFemaleVoice(
  text: string,
  language: string = 'en',
  rate: number = 1.0
): Promise<void> {
  stopZenoSpeech();
  const clean = text.trim().slice(0, 2000);
  if (!clean) return;

  try {
    const apiBase = import.meta.env.VITE_API_BASE_URL || '/api';
    const { access } = getTokens();
    const resp = await fetch(`${apiBase}/voice/speak`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(access ? { Authorization: `Bearer ${access}` } : {}),
      },
      body: JSON.stringify({ text: clean, language, rate }),
    });

    const contentType = resp.headers.get('content-type') || '';
    if (resp.ok && contentType.includes('audio')) {
      const blob = await resp.blob();
      activeAudioUrl = URL.createObjectURL(blob);
      activeAudio = new Audio(activeAudioUrl);
      await activeAudio.play();
      return;
    }
  } catch {
    // fallback to device female voice below
  }

  speakWithBrowserFemaleVoice(clean, language, rate);
}
