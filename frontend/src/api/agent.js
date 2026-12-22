import request from './request'

export const getAgentStatus = () => request.get('/agent/status')
export const chatWithAgent = (message) => request.post('/agent/chat', { message })
export const getChatHistory = (limit = 50) => request.get('/agent/history', { params: { limit } })
export const clearChatHistory = () => request.delete('/agent/history')
export const extractTasks = (text) => request.post('/agent/extract', { text })
export const saveExtractedTasks = (tasks) => request.post('/agent/extract/save', { tasks })
