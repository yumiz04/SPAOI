import { useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError } from '../../services/apiClient'
import { assistantKeys, getConversation, listConversations, sendChatMessage } from './api'
import type {
  ChatMessage,
  ChatResponsePayload,
  ConversationDetail,
  ConversationListResponse,
  ConversationSummary,
} from './types'

export const MAX_MESSAGE_LENGTH = 4000

const UNKNOWN_ERROR = 'No se pudo completar la solicitud. Inténtalo de nuevo.'

function messageFor(error: unknown): string {
  return error instanceof ApiError ? error.message : UNKNOWN_ERROR
}

function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && (error.status === 404 || error.code === 'not_found')
}

function toChatMessage(response: ChatResponsePayload): ChatMessage {
  return {
    id: `assistant-${response.conversation_id}-${response.created_at}`,
    role: 'assistant',
    content: response.answer,
    createdAt: response.created_at,
    toolsUsed: response.tools_used ?? [],
    sources: response.sources ?? [],
  }
}

function fromDetail(detail: ConversationDetail): ChatMessage[] {
  return detail.messages
    .filter((message) => message.role === 'user' || message.role === 'assistant')
    .map((message) => ({
      id: `history-${detail.id}-${message.id}`,
      role: message.role as ChatMessage['role'],
      content: message.content,
      createdAt: message.created_at,
      toolsUsed: message.tools_used ?? [],
      sources: message.sources ?? [],
    }))
}

function firstLine(text: string, limit = 80): string {
  const line = text.split('\n')[0].trim()
  return line.length > limit ? `${line.slice(0, limit - 1)}…` : line
}

function addSummary(
  current: ConversationListResponse | undefined,
  summary: ConversationSummary,
): ConversationListResponse {
  const results = current?.results ?? []
  const exists = results.some((item) => item.id === summary.id)
  const nextResults = exists
    ? results.map((item) => (item.id === summary.id && !item.title ? summary : item))
    : [summary, ...results]

  return {
    count: nextResults.length,
    next: current?.next ?? null,
    previous: current?.previous ?? null,
    results: nextResults,
  }
}

/**
 * Estado de la vista de chat: hilo activo, envío de mensajes, historial de
 * conversaciones y mensajes ya cargados en esta sesión.
 */
export function useAssistantChat() {
  const queryClient = useQueryClient()
  const [activeId, setActiveId] = useState<string | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [draft, setDraft] = useState('')
  const [sendError, setSendError] = useState<string | null>(null)
  const [historyDetailError, setHistoryDetailError] = useState<string | null>(null)
  const [isLoadingConversation, setIsLoadingConversation] = useState(false)

  const threads = useRef(new Map<string, ChatMessage[]>())
  const selection = useRef<string | null>(null)

  const conversationsQuery = useQuery({
    queryKey: assistantKeys.conversations,
    queryFn: listConversations,
  })

  const sendMutation = useMutation({ mutationFn: sendChatMessage })
  const isSending = sendMutation.isPending

  async function send() {
    const text = draft.trim()
    if (!text || isSending || isLoadingConversation) {
      return
    }

    const conversationId = activeId
    const previous = messages
    const userMessage: ChatMessage = {
      id: `user-${Date.now()}-${messages.length}`,
      role: 'user',
      content: text,
      createdAt: new Date().toISOString(),
      toolsUsed: [],
      sources: [],
    }

    setSendError(null)
    setDraft('')
    setMessages([...previous, userMessage])

    try {
      const response = await sendMutation.mutateAsync({
        conversation_id: conversationId,
        message: text,
      })
      const assistantMessage = toChatMessage(response)
      const next = [...previous, userMessage, assistantMessage]

      threads.current.set(response.conversation_id, next)
      setActiveId(response.conversation_id)
      setMessages(next)
      queryClient.setQueryData<ConversationListResponse>(
        assistantKeys.conversations,
        (current) =>
          addSummary(current, {
            id: response.conversation_id,
            title: firstLine(text),
            created_at: response.created_at,
          }),
      )
    } catch (error) {
      // Se conserva el texto para que el usuario pueda reintentar sin escribirlo.
      setMessages(previous)
      setDraft(text)
      setSendError(messageFor(error))
    }
  }

  async function selectConversation(id: string) {
    if (id === activeId) {
      return
    }

    selection.current = id
    setActiveId(id)
    setSendError(null)
    setHistoryDetailError(null)

    const cached = threads.current.get(id)
    if (cached) {
      setMessages(cached)
      return
    }

    setMessages([])
    setIsLoadingConversation(true)
    try {
      const detail = await getConversation(id)
      if (selection.current !== id) {
        return
      }
      const loaded = fromDetail(detail)
      threads.current.set(id, loaded)
      setMessages(loaded)
    } catch (error) {
      if (selection.current === id) {
        setHistoryDetailError(messageFor(error))
      }
    } finally {
      if (selection.current === id) {
        setIsLoadingConversation(false)
      }
    }
  }

  function startNewConversation() {
    selection.current = null
    setActiveId(null)
    setMessages([])
    setDraft('')
    setSendError(null)
    setHistoryDetailError(null)
    setIsLoadingConversation(false)
  }

  const conversations = conversationsQuery.data?.results ?? []
  const historyUnavailable = conversationsQuery.isError && isNotFound(conversationsQuery.error)
  const historyError =
    conversationsQuery.isError && !isNotFound(conversationsQuery.error)
      ? messageFor(conversationsQuery.error)
      : null
  const activeTitle = conversations.find((item) => item.id === activeId)?.title ?? null

  return {
    activeId,
    activeTitle,
    messages,
    draft,
    setDraft,
    send,
    isSending,
    sendError,
    clearSendError: () => setSendError(null),
    conversations,
    isHistoryLoading: conversationsQuery.isPending,
    historyUnavailable,
    historyError,
    reloadHistory: () => {
      void conversationsQuery.refetch()
    },
    selectConversation,
    isLoadingConversation,
    historyDetailError,
    clearHistoryDetailError: () => setHistoryDetailError(null),
    startNewConversation,
  }
}
