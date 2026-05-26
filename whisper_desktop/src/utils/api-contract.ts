export function extractResponseBody(response: any): any {
  return response?.data ?? response;
}

export function extractPayload(response: any): any {
  const body = extractResponseBody(response);
  if (!body || typeof body !== 'object') return body;

  if (Object.prototype.hasOwnProperty.call(body, 'data')) {
    return body.data;
  }

  return body;
}

export function extractAuthPayload(response: any): any {
  const body = extractResponseBody(response);
  const payload = body?.data && (body.data.user || body.data.token || body.data.keys)
    ? body.data
    : body;

  return {
    user: payload?.user ?? null,
    token: payload?.token ?? null,
    keys: payload?.keys ?? null,
    publicKey: payload?.public_key ?? payload?.publicKey ?? null,
    registrationId: payload?.registration_id ?? payload?.registrationId ?? payload?.user?.id ?? payload?.user?.userId ?? null,
  };
}

export function extractUserId(user: any): number | null {
  const rawId = user?.id ?? user?.userId;
  if (rawId === null || rawId === undefined || rawId === '') return null;

  const numericId = Number(rawId);
  return Number.isFinite(numericId) ? numericId : null;
}

export function extractPaginatedItems(response: any): any[] {
  const body = extractResponseBody(response);

  if (Array.isArray(body)) return body;
  if (Array.isArray(body?.items)) return body.items;
  if (Array.isArray(body?.data)) return body.data;
  if (Array.isArray(body?.data?.items)) return body.data.items;

  return [];
}

export function normalizeMessage(message: any): any {
  const normalized: any = {
    id: message.id,
    from: message.from ?? message.fromId ?? message.from_id,
    to: message.to ?? message.toId ?? message.to_id,
    content: message.content ?? message.encryptedContent ?? message.encrypted_content ?? '',
    messageType: message.messageType ?? message.message_type ?? 'text',
    timestamp: message.timestamp,
    delivered: message.delivered ?? false,
    encrypted: message.encrypted ?? false,
    method: message.method ?? 'Server',
  };

  const filePath = message.filePath ?? message.file_path;
  const fileName = message.fileName ?? message.file_name;
  const destroyAfter = message.destroy_after ?? message.destroyAfter;

  if (filePath !== undefined && filePath !== null) normalized.filePath = filePath;
  if (fileName !== undefined && fileName !== null) normalized.fileName = fileName;
  if (destroyAfter !== undefined && destroyAfter !== null) normalized.destroy_after = destroyAfter;

  return normalized;
}

export function normalizeMessageHistory(response: any): any[] {
  const body = extractResponseBody(response);
  const payload = extractPayload(response);
  const items = extractPaginatedItems(response);

  if (items.length > 0) return items.map(normalizeMessage);
  if (payload && typeof payload === 'object' && !Array.isArray(payload) && payload.id !== undefined) {
    return [normalizeMessage(payload)];
  }
  if (body && typeof body === 'object' && !Array.isArray(body) && body.id !== undefined) {
    return [normalizeMessage(body)];
  }

  return [];
}

export function extractWsPayload(message: any): any {
  if (!message || typeof message !== 'object') return message;
  return message.payload ?? message.data ?? message;
}

export function extractPendingSentRequestUserIds(response: any): Set<number> {
  const payload = extractPayload(response);
  const requests = Array.isArray(payload)
    ? payload
    : extractPaginatedItems(response);

  const ids = requests
    .filter((request: any) => request?.status === 'pending')
    .map((request: any) => Number(request?.to_user_id ?? request?.toUserId))
    .filter((id: number) => Number.isFinite(id));

  return new Set(ids);
}
