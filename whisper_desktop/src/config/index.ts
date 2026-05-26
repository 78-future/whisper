import {
  getRuntimeServerConfig,
} from './server-config.ts';

const viteEnv = import.meta.env as Record<string, string | undefined>;
const processEnv =
  typeof globalThis !== 'undefined' && 'process' in globalThis
    ? ((globalThis as { process?: { env?: Record<string, string | undefined> } }).process?.env ?? {})
    : {};

const getEnvVar = (key: string, defaultValue: string) => {
  return viteEnv[key] || processEnv[key] || defaultValue;
};

const isProduction = () => {
  return viteEnv.MODE === 'production' || processEnv.NODE_ENV === 'production';
};

const runtimeServer = getRuntimeServerConfig({
  apiBaseUrl: getEnvVar('VITE_API_BASE_URL', 'http://127.0.0.1:8000'),
  wsBaseUrl: getEnvVar('VITE_WS_BASE_URL', 'ws://127.0.0.1:8000'),
  signalRuntimeUrl: getEnvVar('VITE_SIGNAL_RUNTIME_URL', 'http://127.0.0.1:8765'),
});

const config = {
  api: {
    baseUrl: `${runtimeServer.apiBaseUrl}/api/v1`,
    baseURL: `${runtimeServer.apiBaseUrl}/api/v1`,
    timeout: 10000,
    retryAttempts: 3,
    retryDelay: 1000,
  },

  websocket: {
    url: `${runtimeServer.wsBaseUrl}/ws`,
    reconnectInterval: 3000,
    maxReconnectAttempts: 5,
    heartbeatInterval: 30000,
  },

  p2p: {
    iceServers: [
      { urls: 'stun:stun.l.google.com:19302' },
      { urls: 'stun:stun1.l.google.com:19302' },
    ],
    connectionTimeout: 10000,
    dataChannelOptions: {
      ordered: true,
      maxRetransmits: 3,
    },
    capabilities: {
      video: true,
      audio: true,
      file_transfer: true,
      screen_share: false,
    },
  },

  cache: {
    userStatusTTL: 30000,
    messageHistoryLimit: 100,
    offlineMessageLimit: 50,
  },

  logging: {
    level: isProduction() ? 'error' : 'debug',
    modules: {
      p2p: true,
      websocket: true,
      api: true,
      messaging: true,
      status: true,
      presence: true,
    },
  },

  security: {
    tokenRefreshThreshold: 300000,
    maxLoginAttempts: 5,
    lockoutDuration: 900000,
  },
};

export default config;
