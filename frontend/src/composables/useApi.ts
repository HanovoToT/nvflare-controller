import { useMessage } from 'naive-ui'

const API_BASE = '/api/v1'

export function useApi() {
  const message = useMessage()

  async function apiCall<T = any>(method: string, path: string, body?: any): Promise<T> {
    try {
      const options: RequestInit = {
        method,
        headers: method !== 'GET' ? { 'Content-Type': 'application/json' } : {},
      }
      if (body && method !== 'GET') {
        options.body = JSON.stringify(body)
      }
      const resp = await fetch(API_BASE + path, options)
      const json = await resp.json()
      if (!resp.ok && json.message) {
        message.error(json.message)
      }
      return json as T
    } catch (e: any) {
      message.error(e.message || 'Request failed')
      throw e
    }
  }

  async function uploadFile(path: string, formData: FormData): Promise<any> {
    try {
      const resp = await fetch(API_BASE + path, { method: 'POST', body: formData })
      const json = await resp.json()
      if (!resp.ok && json.message) {
        message.error(json.message)
      }
      return json
    } catch (e: any) {
      message.error(e.message || 'Upload failed')
      throw e
    }
  }

  return { apiCall, uploadFile }
}
