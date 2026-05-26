<template>
  <div class="server-setup-page">
    <TitleBar variant="login" />
    <SmokeEffect />

    <main class="setup-shell">
      <section class="setup-panel">
        <div class="setup-header">
          <span class="material-symbols-outlined setup-icon">dns</span>
          <div>
            <h1>连接 Whisper 服务器</h1>
            <p>输入真实服务器 IP 或域名，两台客户端会连接到同一个后端。</p>
          </div>
        </div>

        <form class="setup-form" @submit.prevent="save">
          <label class="field">
            <span>服务器地址</span>
            <input
              v-model.trim="serverAddress"
              class="text-input"
              placeholder="例如 192.168.1.20 或 chat.example.com"
              autocomplete="off"
              spellcheck="false"
            />
          </label>

          <details class="advanced">
            <summary>高级设置</summary>
            <label class="field">
              <span>本机 Signal Runtime</span>
              <input
                v-model.trim="signalRuntimeUrl"
                class="text-input"
                placeholder="http://127.0.0.1:8765"
                autocomplete="off"
                spellcheck="false"
              />
            </label>
          </details>

          <div v-if="preview" class="preview">
            <div>
              <span>API</span>
              <strong>{{ preview.apiBaseUrl }}</strong>
            </div>
            <div>
              <span>WebSocket</span>
              <strong>{{ preview.wsBaseUrl }}</strong>
            </div>
          </div>

          <p v-if="message" class="message" :class="{ error: messageType === 'error' }">
            {{ message }}
          </p>

          <div class="actions">
            <button type="button" class="secondary-btn" :disabled="busy" @click="testConnection">
              测试连接
            </button>
            <button type="submit" class="primary-btn" :disabled="busy">
              保存并继续
            </button>
          </div>
        </form>
      </section>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useRouter } from 'vue-router';
import SmokeEffect from '../components/SmokeEffect.vue';
import TitleBar from '../components/TitleBar.vue';
import {
  getRuntimeServerConfig,
  normalizeServerAddress,
  saveServerConfig,
} from '../config/server-config.ts';

const router = useRouter();
const existing = getRuntimeServerConfig();
const serverAddress = ref(existing.apiBaseUrl === 'http://127.0.0.1:8000' ? '' : existing.apiBaseUrl);
const signalRuntimeUrl = ref(existing.signalRuntimeUrl);
const busy = ref(false);
const message = ref('');
const messageType = ref<'info' | 'error'>('info');

const preview = computed(() => {
  if (!serverAddress.value) return null;
  try {
    return normalizeServerAddress(serverAddress.value, signalRuntimeUrl.value);
  } catch {
    return null;
  }
});

function parseForm() {
  return normalizeServerAddress(serverAddress.value, signalRuntimeUrl.value);
}

async function testConnection() {
  busy.value = true;
  message.value = '';
  messageType.value = 'info';

  try {
    const config = parseForm();
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 5000);
    const response = await fetch(`${config.apiBaseUrl}/docs`, {
      method: 'GET',
      signal: controller.signal,
    });
    window.clearTimeout(timeout);

    if (!response.ok) {
      throw new Error(`服务器响应异常：${response.status}`);
    }

    message.value = '连接成功，可以保存。';
  } catch (error) {
    messageType.value = 'error';
    message.value = error instanceof Error
      ? `连接失败：${error.message}`
      : '连接失败，请检查服务器 IP、端口和防火墙。';
  } finally {
    busy.value = false;
  }
}

async function save() {
  try {
    const config = parseForm();
    saveServerConfig(config);
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    await router.replace('/login');
    window.location.reload();
  } catch (error) {
    messageType.value = 'error';
    message.value = error instanceof Error ? error.message : '服务器地址无效。';
  }
}
</script>

<style scoped>
.server-setup-page {
  position: relative;
  min-height: 100vh;
  overflow: hidden;
  background: var(--whisper-bg);
}

.setup-shell {
  position: relative;
  z-index: 1;
  display: grid;
  min-height: 100vh;
  place-items: center;
  padding: 64px 28px 28px;
}

.setup-panel {
  width: min(460px, 100%);
  padding: 28px;
  border: 1px solid var(--whisper-outline-variant);
  border-radius: var(--whisper-radius-lg);
  background: rgba(24, 25, 24, 0.9);
  box-shadow: var(--whisper-elevation-3);
}

.setup-header {
  display: flex;
  gap: 16px;
  align-items: flex-start;
  margin-bottom: 24px;
}

.setup-icon {
  display: grid;
  width: 44px;
  height: 44px;
  place-items: center;
  border-radius: 50%;
  background: var(--whisper-primary-container);
  color: var(--whisper-on-primary-container);
  font-size: 24px;
}

h1 {
  margin: 0 0 6px;
  color: var(--whisper-on-surface);
  font-size: 26px;
  font-weight: 700;
  line-height: 1.15;
}

p {
  margin: 0;
  color: var(--whisper-on-surface-variant);
  line-height: 1.5;
}

.setup-form,
.field {
  display: grid;
  gap: 12px;
}

.field span,
.advanced summary {
  color: var(--whisper-on-surface-variant);
  font-size: 14px;
  font-weight: 600;
}

.text-input {
  width: 100%;
  min-height: 48px;
  border: 1px solid var(--whisper-outline-variant);
  border-radius: var(--whisper-radius-md);
  outline: none;
  padding: 0 14px;
  background: var(--whisper-surface-container);
  color: var(--whisper-on-surface);
  font-size: 15px;
}

.text-input:focus {
  border-color: var(--whisper-primary);
}

.advanced {
  border: none;
}

.advanced summary {
  cursor: pointer;
  margin-bottom: 12px;
}

.preview {
  display: grid;
  gap: 8px;
  padding: 12px;
  border-radius: var(--whisper-radius-md);
  background: var(--whisper-surface-container-low);
}

.preview div {
  display: grid;
  gap: 4px;
}

.preview span {
  color: var(--whisper-on-surface-variant);
  font-size: 12px;
}

.preview strong {
  color: var(--whisper-on-surface);
  font-size: 13px;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.message {
  padding: 10px 12px;
  border-radius: var(--whisper-radius-md);
  background: rgba(167, 201, 196, 0.14);
  color: var(--whisper-primary);
  font-size: 14px;
}

.message.error {
  background: rgba(186, 26, 26, 0.18);
  color: var(--whisper-error);
}

.actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.primary-btn,
.secondary-btn {
  min-height: 46px;
  border: none;
  border-radius: var(--whisper-radius-full);
  cursor: pointer;
  font-size: 15px;
  font-weight: 700;
}

.primary-btn {
  background: var(--whisper-primary);
  color: var(--whisper-on-primary);
}

.secondary-btn {
  border: 1px solid var(--whisper-outline-variant);
  background: transparent;
  color: var(--whisper-on-surface);
}

.primary-btn:disabled,
.secondary-btn:disabled {
  cursor: default;
  opacity: 0.55;
}
</style>
