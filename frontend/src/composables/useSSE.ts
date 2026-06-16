import { ref, onUnmounted, type Ref } from 'vue'

export interface SSEMessage {
  event: string
  data: string
}

export function useSSE() {
  const connectionStatus: Ref<'connected' | 'reconnecting' | 'disconnected'> = ref('disconnected')
  const listeners = new Map<string, Set<(data: any) => void>>()
  let eventSource: EventSource | null = null
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  let reconnectDelay = 1000

  function connect() {
    if (eventSource) return

    connectionStatus.value = 'reconnecting'
    eventSource = new EventSource('/api/v1/events')

    eventSource.onopen = () => {
      connectionStatus.value = 'connected'
      reconnectDelay = 1000
    }

    eventSource.onmessage = (e) => {
      try {
        const msg: SSEMessage = { event: 'message', data: e.data }
        notifyListeners(msg)
      } catch {}
    }

    // Handle named events via addEventListener
    const eventTypes = ['dashboard_status', 'poc_status', 'heartbeat', 'job_list_updated']
    const handlers: Record<string, (e: MessageEvent) => void> = {}
    eventTypes.forEach(type => {
      const handler = (e: MessageEvent) => {
        try {
          const data = JSON.parse(e.data)
          notifyListeners({ event: type, data: e.data }, data)
        } catch {}
      }
      handlers[type] = handler
      eventSource!.addEventListener(type, handler)
    })

    eventSource.onerror = () => {
      eventSource?.close()
      eventSource = null
      // Clean up named listeners
      Object.keys(handlers).forEach(type => {
        // EventSource close clears listeners automatically
      })
      connectionStatus.value = 'disconnected'
      scheduleReconnect()
    }
  }

  function scheduleReconnect() {
    if (reconnectTimer) clearTimeout(reconnectTimer)
    reconnectTimer = setTimeout(() => {
      reconnectDelay = Math.min(reconnectDelay * 2, 30000)
      connect()
    }, reconnectDelay)
  }

  function notifyListeners(msg: SSEMessage, parsed?: any) {
    const subs = listeners.get(msg.event)
    if (subs) {
      const data = parsed ?? (() => { try { return JSON.parse(msg.data) } catch { return msg.data } })()
      subs.forEach(fn => fn(typeof parsed !== 'undefined' ? parsed : data))
    }
    // Also notify 'all' listeners
    const all = listeners.get('*')
    if (all) {
      const data = parsed ?? (() => { try { return JSON.parse(msg.data) } catch { return msg.data } })()
      all.forEach(fn => fn(msg.event, data))
    }
  }

  function onEvent(event: string, callback: (data: any) => void) {
    if (!listeners.has(event)) listeners.set(event, new Set())
    listeners.get(event)!.add(callback)
  }

  function disconnect() {
    if (reconnectTimer) {
      clearTimeout(reconnectTimer)
      reconnectTimer = null
    }
    eventSource?.close()
    eventSource = null
    connectionStatus.value = 'disconnected'
  }

  onUnmounted(disconnect)

  // Auto-connect
  connect()

  return { connectionStatus, onEvent, disconnect }
}
