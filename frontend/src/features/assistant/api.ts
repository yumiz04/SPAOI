import { apiFetch } from '../../services/apiClient'
import type {
  ChatRequestPayload,
  ChatResponsePayload,
  ConversationDetail,
  ConversationListResponse,
} from './types'

export const assistantKeys = {
  conversations: ['assistant', 'conversations'] as const,
  conversation: (id: string) => ['assistant', 'conversations', id] as const,
}

export function sendChatMessage(payload: ChatRequestPayload): Promise<ChatResponsePayload> {
  return apiFetch<ChatResponsePayload>('/api/agent/chat/', {
    method: 'POST',
    body: payload,
  })
}

export function listConversations(): Promise<ConversationListResponse> {
  return apiFetch<ConversationListResponse>('/api/agent/conversations/')
}

export function getConversation(id: string): Promise<ConversationDetail> {
  return apiFetch<ConversationDetail>(`/api/agent/conversations/${encodeURIComponent(id)}/`)
}
