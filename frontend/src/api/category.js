import request from './request'

export const listCategories = () => request.get('/categories')
export const createCategory = (data) => request.post('/categories', data)
export const updateCategory = (id, data) => request.put(`/categories/${id}`, data)
export const deleteCategory = (id, targetCategoryId = null) =>
  request.delete(`/categories/${id}`, { params: targetCategoryId ? { target_category_id: targetCategoryId } : {} })
export const reorderCategories = (ids) => request.put('/categories/reorder', { ids })
