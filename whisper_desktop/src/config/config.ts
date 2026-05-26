import { getRuntimeServerConfig } from './server-config.ts';

const runtimeServer = getRuntimeServerConfig({
  apiBaseUrl: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000',
  wsBaseUrl: import.meta.env.VITE_WS_BASE_URL || 'ws://127.0.0.1:8000',
  signalRuntimeUrl: import.meta.env.VITE_SIGNAL_RUNTIME_URL || 'http://127.0.0.1:8765',
});

const config = {
  API_BASE_URL: runtimeServer.apiBaseUrl,
  WS_BASE_URL: runtimeServer.wsBaseUrl,
  DEBUG: import.meta.env.MODE !== 'production',
  LOG_LEVEL: import.meta.env.MODE === 'production' ? 'error' : 'debug',
};

export default config;

export const {
  API_BASE_URL,
  WS_BASE_URL,
  DEBUG,
  LOG_LEVEL,
} = config;
