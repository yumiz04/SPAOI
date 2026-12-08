/** Roles que puede tener un mensaje visible en el chat. */
export type ChatRole = 'user' | 'assistant'

/** Cuerpo que acepta `POST /api/agent/chat/` (§12.1). */
export interface ChatRequestPayload {
  conversation_id: string | null
  message: string
}

/** Respuesta de `POST /api/agent/chat/` (§12.1). */
export interface ChatResponsePayload {
  conversation_id: string
  answer: string
  data: Record<string, unknown>
  tools_used: string[]
  sources: string[]
  created_at: string
}

/** Mensaje ya normalizado para la interfaz. */
export interface ChatMessage {
  id: string
  role: ChatRole
  content: string
  createdAt: string
  toolsUsed: string[]
  sources: string[]
}

/**
 * Resumen de conversación usado por el panel de historial.
 * Corresponde a `app_conversacion` (id, usuario, título, created_at).
 */
export interface ConversationSummary {
  id: string
  title: string
  created_at: string
}

/** Lista paginada estándar de la API. */
export interface ConversationListResponse {
  count: number
  next: string | null
  previous: string | null
  results: ConversationSummary[]
}

/** Mensaje devuelto por el detalle de una conversación. */
export interface ConversationDetailMessage {
  id: string | number
  role: string
  content: string
  created_at: string
  tools_used?: string[]
  sources?: string[]
}

/** Detalle de una conversación con su historial de mensajes. */
export interface ConversationDetail {
  id: string
  title: string
  created_at: string
  messages: ConversationDetailMessage[]
}
