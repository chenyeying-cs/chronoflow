import request from './request'

export const getAgentStatus = () => request.get('/agent/status')
export const chatWithAgent = (message) => request.post('/agent/chat', { message })

/** SSE 流式问答：实时回调阶段提示与回答文本，结束时返回结构化结果 */
export async function chatWithAgentStream(message, { onStage, onDelta } = {}) {
  const token = localStorage.getItem('token')
  const response = await fetch('/api/agent/chat/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {})
    },
    body: JSON.stringify({ message })
  })
  if (!response.ok) {
    let msg = `请求失败（${response.status}）`
    try {
      const body = await response.json()
      if (body.message) msg = body.message
    } catch (error) {
      // 保留默认提示
    }
    throw new Error(msg)
  }

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let result = null

  const handleBlock = (block) => {
    let event = 'message'
    const dataLines = []
    for (const line of block.split('\n')) {
      if (line.startsWith('event:')) event = line.slice(6).trim()
      else if (line.startsWith('data:')) dataLines.push(line.slice(5).trim())
    }
    if (!dataLines.length) return
    let payload
    try {
      payload = JSON.parse(dataLines.join('\n'))
    } catch (error) {
      return
    }
    if (event === 'stage') onStage?.(payload.text)
    else if (event === 'delta') onDelta?.(payload.text)
    else if (event === 'done') result = payload
    else if (event === 'error') throw new Error(payload.message || '大模型调用失败')
  }

  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    let index = buffer.indexOf('\n\n')
    while (index !== -1) {
      handleBlock(buffer.slice(0, index))
      buffer = buffer.slice(index + 2)
      index = buffer.indexOf('\n\n')
    }
  }
  if (buffer.trim()) handleBlock(buffer)
  return result
}
export const getChatHistory = (limit = 50) => request.get('/agent/history', { params: { limit } })
export const clearChatHistory = () => request.delete('/agent/history')
export const extractTasks = (text) => request.post('/agent/extract', { text })
export const saveExtractedTasks = (tasks) => request.post('/agent/extract/save', { tasks })
