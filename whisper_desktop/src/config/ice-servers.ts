const DEFAULT_ICE_SERVERS: RTCIceServer[] = [
  { urls: 'stun:stun.l.google.com:19302' },
  { urls: 'stun:stun1.l.google.com:19302' },
];

function readEnv(key: string): string | undefined {
  const viteEnv = import.meta.env as Record<string, string | undefined>;
  const processEnv =
    typeof globalThis !== 'undefined' && 'process' in globalThis
      ? ((globalThis as { process?: { env?: Record<string, string | undefined> } }).process?.env ?? {})
      : {};
  return viteEnv[key] || processEnv[key];
}

function parseIceServers(raw: string | null | undefined): RTCIceServer[] | null {
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed) || parsed.length === 0) return null;
    return parsed.filter((server) => server && server.urls);
  } catch {
    return null;
  }
}

export function getIceServers(): RTCIceServer[] {
  const localStorageValue =
    typeof localStorage !== 'undefined'
      ? localStorage.getItem('whisper.iceServers.v1')
      : null;

  const configured =
    parseIceServers(localStorageValue) ||
    parseIceServers(readEnv('VITE_ICE_SERVERS_JSON'));

  if (configured && configured.length > 0) {
    return configured;
  }

  const turnUrl = readEnv('VITE_TURN_URL');
  const turnUsername = readEnv('VITE_TURN_USERNAME');
  const turnCredential = readEnv('VITE_TURN_CREDENTIAL');
  if (turnUrl && turnUsername && turnCredential) {
    return [
      ...DEFAULT_ICE_SERVERS,
      {
        urls: turnUrl,
        username: turnUsername,
        credential: turnCredential,
      },
    ];
  }

  return DEFAULT_ICE_SERVERS;
}
