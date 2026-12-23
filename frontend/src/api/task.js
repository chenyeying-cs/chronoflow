import request from './request'

export const listTasks = (params) => request.get('/tasks', { params })
export const getTask = (id) => request.get(`/tasks/${id}`)
export const createTask = (data) => request.post('/tasks', data)
export const updateTask = (id, data) => request.put(`/tasks/${id}`, data)
export const updateTaskStatus = (id, status) => request.patch(`/tasks/${id}/status`, { status })
export const deleteTask = (id) => request.delete(`/tasks/${id}`)
export const batchDeleteTasks = (ids) => request.post('/tasks/batch-delete', { ids })
export const batchUpdateTasks = (data) => request.patch('/tasks/batch-update', data)
export const restoreTasks = (items) => request.post('/tasks/restore', { items })
