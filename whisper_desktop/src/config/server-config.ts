export const SERVER_CONFIG_STORAGE_KEY = 'whisper.serverConfig.v1';

export interface RuntimeServerConfig {
  apiBaseUrl: string;
  wsBaseUrl: string;
  signalRuntimeUrl: string;
}

interface SetupRequirementOptions {
  isProduction: boolean;
  storage?: Storage | null;
}

function browserStorage(): Storage | null {
  try {
    return typeof window !== 'undefined' ? window.localStorage : null;
  } catch {
    return null;
  }
}

function stripTrailingSlash(value: string): string {
  return value.replace(/\/+$/, '');
}

function withDefaultScheme(address: string): string {
  const trimmed = address.trim();
  if (!trimmed) {
    throw new Error('Server address is required');
  }
  if (/^https?:\/\//i.test(trimmed)) {
    return trimmed;
  }
  return `http://${trimmed}`;
}

function ensurePort(url: URL): URL {
  if (!url.port) {
    url.port = '8000';
  }
  return url;
}

function normalizeUrlOrigin(address: string): URL {
  const url = ensurePort(new URL(withDefaultScheme(address)));
  url.pathname = '';
  url.search = '';
  url.hash = '';
  return url;
}

function normalizeSignalRuntimeUrl(value?: string): string {
  if (!value?.trim()) {
    return 'http://127.0.0.1:8765';
  }
  return stripTrailingSlash(normalizeUrlOrigin(value).toString());
}

export function normalizeServerAddress(
  serverAddress: string,
  signalRuntimeUrl?: string,
): RuntimeServerConfig {
  const url = normalizeUrlOrigin(serverAddress);
  const apiBaseUrl = stripTrailingSlash(url.toString());
  const wsProtocol = url.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsBaseUrl = `${wsProtocol}//${url.host}`;

  return {
    apiBaseUrl,
    wsBaseUrl,
    signalRuntimeUrl: normalizeSignalRuntimeUrl(signalRuntimeUrl),
  };
}

export function readServerConfig(storage: Storage | null = browserStorage()): RuntimeServerConfig | null {
  const raw = storage?.getItem(SERVER_CONFIG_STORAGE_KEY);
  if (!raw) return null;

  try {
    const parsed = JSON.parse(raw) as Partial<RuntimeServerConfig>;
    if (!parsed.apiBaseUrl || !parsed.wsBaseUrl) return null;
    return {
      apiBaseUrl: stripTrailingSlash(parsed.apiBaseUrl),
      wsBaseUrl: stripTrailingSlash(parsed.wsBaseUrl),
      signalRuntimeUrl: stripTrailingSlash(parsed.signalRuntimeUrl || 'http://127.0.0.1:8765'),
    };
  } catch {
    return null;
  }
}

export function saveServerConfig(config: RuntimeServerConfig, storage: Storage | null = browserStorage()): void {
  storage?.setItem(SERVER_CONFIG_STORAGE_KEY, JSON.stringify(config));
}

export function clearServerConfig(storage: Storage | null = browserStorage()): void {
  storage?.removeItem(SERVER_CONFIG_STORAGE_KEY);
}

export function shouldRequireServerSetup(options: SetupRequirementOptions): boolean {
  if (!options.isProduction) return false;
  return !readServerConfig(options.storage ?? browserStorage());
}

export function getRuntimeServerConfig(fallback: Partial<RuntimeServerConfig> = {}): RuntimeServerConfig {
  const saved = readServerConfig();
  if (saved) return saved;

  const apiBaseUrl = stripTrailingSlash(fallback.apiBaseUrl || 'http://127.0.0.1:8000');
  const wsBaseUrl = stripTrailingSlash(fallback.wsBaseUrl || 'ws://127.0.0.1:8000');

  return {
    apiBaseUrl,
    wsBaseUrl,
    signalRuntimeUrl: stripTrailingSlash(fallback.signalRuntimeUrl || 'http://127.0.0.1:8765'),
  };
}

export function getApiRootUrl(): string {
  return getRuntimeServerConfig().apiBaseUrl;
}

export function getApiBaseUrl(): string {
  return `${getApiRootUrl()}/api`;
}

export function getApiV1BaseUrl(): string {
  return `${getApiBaseUrl()}/v1`;
}

export function getWebSocketBaseUrl(): string {
  return getRuntimeServerConfig().wsBaseUrl;
}

export function getSignalRuntimeUrl(): string {
  return getRuntimeServerConfig().signalRuntimeUrl;
}
