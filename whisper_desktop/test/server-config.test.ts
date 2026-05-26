import test from 'node:test';
import assert from 'node:assert/strict';

import {
  SERVER_CONFIG_STORAGE_KEY,
  normalizeServerAddress,
  readServerConfig,
  shouldRequireServerSetup,
} from '../src/config/server-config.ts';

class MemoryStorage implements Storage {
  private values = new Map<string, string>();

  get length(): number {
    return this.values.size;
  }

  clear(): void {
    this.values.clear();
  }

  getItem(key: string): string | null {
    return this.values.get(key) ?? null;
  }

  key(index: number): string | null {
    return Array.from(this.values.keys())[index] ?? null;
  }

  removeItem(key: string): void {
    this.values.delete(key);
  }

  setItem(key: string, value: string): void {
    this.values.set(key, value);
  }
}

test('normalizes a bare server ip into API and websocket base urls', () => {
  const config = normalizeServerAddress('192.168.1.20');

  assert.equal(config.apiBaseUrl, 'http://192.168.1.20:8000');
  assert.equal(config.wsBaseUrl, 'ws://192.168.1.20:8000');
  assert.equal(config.signalRuntimeUrl, 'http://127.0.0.1:8765');
});

test('normalizes explicit ports and https websocket schemes', () => {
  assert.deepEqual(
    normalizeServerAddress('10.0.0.8:9000'),
    {
      apiBaseUrl: 'http://10.0.0.8:9000',
      wsBaseUrl: 'ws://10.0.0.8:9000',
      signalRuntimeUrl: 'http://127.0.0.1:8765',
    },
  );

  assert.deepEqual(
    normalizeServerAddress('https://chat.example.com'),
    {
      apiBaseUrl: 'https://chat.example.com:8000',
      wsBaseUrl: 'wss://chat.example.com:8000',
      signalRuntimeUrl: 'http://127.0.0.1:8765',
    },
  );
});

test('reads saved runtime server config from storage', () => {
  const storage = new MemoryStorage();
  storage.setItem(SERVER_CONFIG_STORAGE_KEY, JSON.stringify(normalizeServerAddress('172.16.0.3')));

  const config = readServerConfig(storage);

  assert.equal(config?.apiBaseUrl, 'http://172.16.0.3:8000');
  assert.equal(config?.wsBaseUrl, 'ws://172.16.0.3:8000');
});

test('production release requires setup until a server is saved', () => {
  const storage = new MemoryStorage();

  assert.equal(shouldRequireServerSetup({ isProduction: true, storage }), true);

  storage.setItem(SERVER_CONFIG_STORAGE_KEY, JSON.stringify(normalizeServerAddress('192.168.1.20')));

  assert.equal(shouldRequireServerSetup({ isProduction: true, storage }), false);
  assert.equal(shouldRequireServerSetup({ isProduction: false, storage: new MemoryStorage() }), false);
});
