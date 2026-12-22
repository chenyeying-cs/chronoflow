<template>
  <div class="task-list-page">
    <!-- 筛选区 -->
    <div class="panel">
      <el-input
        v-model="filters.keyword"
        placeholder="搜索任务标题或描述"
        clearable
        class="search"
        :prefix-icon="Search"
        @clear="reload"
        @keyup.enter="reload"
      />
      <el-select v-model="filters.category_id" placeholder="全部分类" clearable class="sel" @change="reload">
        <el-option v-for="item in categories" :key="item.id" :label="item.name" :value="item.id" />
      </el-select>
      <el-select v-model="filters.status" placeholder="全部状态" clearable class="sel" @change="reload">
        <el-option label="待办" value="待办" />
        <el-option label="进行中" value="进行中" />
        <el-option label="已完成" value="已完成" />
      </el-select>
      <el-select v-model="filters.priority" placeholder="全部优先级" clearable class="sel" @change="reload">
        <el-option label="高" value="高" />
        <el-option label="中" value="中" />
        <el-option label="低" value="低" />
      </el-select>
      <el-select v-model="sortValue" class="sel" @change="reload">
        <el-option label="开始时间 早→晚" value="start_time:asc" />
        <el-option label="开始时间 晚→早" value="start_time:desc" />
        <el-option label="优先级 高→低" value="priority:asc" />
        <el-option label="创建时间 新→旧" value="created_at:desc" />
      </el-select>
      <el-button :icon="Search" type="primary" @click="reload">查询</el-button>
      <el-button :icon="Refresh" @click="resetFilters">重置</el-button>
      <el-button type="primary" plain :icon="Plus" @click="openCreate">新建任务</el-button>
    </div>

    <!-- 批量操作条 -->
    <div v-if="selection.length" class="batch-bar">
      <span class="batch-text">已选 {{ selection.length }} 项</span>
      <el-select v-model="batchCategory" placeholder="批量改分类" clearable size="small" class="sel-sm">
        <el-option v-for="item in categories" :key="item.id" :label="item.name" :value="item.id" />
      </el-select>
      <el-button size="small" :disabled="batchCategory === null" @click="applyBatchCategory">应用分类</el-button>
      <el-select v-model="batchPriority" placeholder="批量改优先级" clearable size="small" class="sel-sm">
        <el-option label="高" value="高" />
        <el-option label="中" value="中" />
        <el-option label="低" value="低" />
      </el-select>
      <el-button size="small" :disabled="!batchPriority" @click="applyBatchPriority">应用优先级</el-button>
      <el-button size="small" type="danger" plain @click="removeSelected">批量删除</el-button>
    </div>

    <!-- 任务表格 -->
    <el-table
      ref="tableRef"
      v-loading="loading"
      :data="rows"
      row-key="id"
      stripe
      height="calc(100vh - 300px)"
      @selection-change="onSelectionChange"
    >
      <el-table-column type="selection" width="44" reserve-selection />
      <el-table-column label="任务" min-width="260">
        <template #default="{ row }">
          <div class="cell-title">
            <span class="dot" :style="{ background: row.category?.color || '#c0c4cc' }"></span>
            <span :class="['title-text', { done: row.status === '已完成' }]">{{ row.title }}</span>
          </div>
          <div v-if="row.description" class="cell-desc">{{ row.description }}</div>
        </template>
      </el-table-column>
      <el-table-column label="分类" width="100">
        <template #default="{ row }">
          <el-tag size="small" effect="plain" :color="row.category?.color || '#909399'" class="cat-tag">
            {{ row.category?.name || '未分类' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="优先级" width="90">
        <template #default="{ row }">
          <el-tag size="small" :type="priorityType(row.priority)">{{ row.priority }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag size="small" :type="statusType(row.status)">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="开始时间" width="150">
        <template #default="{ row }">{{ formatDateTime(row.start_time) }}</template>
      </el-table-column>
      <el-table-column label="结束时间" width="150">
        <template #default="{ row }">{{ formatDateTime(row.end_time) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="180">
        <template #default="{ row }">
          <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button link type="success" size="small" @click="toggleDone(row)">
            {{ row.status === '已完成' ? '取消完成' : '完成' }}
          </el-button>
          <el-button link type="danger" size="small" @click="removeOne(row)">删除</el-button>
        </template>
      </el-table-column>
      <template #empty>
        <el-empty description="没有符合条件的任务" />
      </template>
    </el-table>

    <div class="pager">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="size"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        @current-change="load"
        @size-change="onSizeChange"
      />
    </div>

    <TaskFormDialog
      v-model="dialogVisible"
      :task="editingTask"
      :categories="categories"
      @saved="afterSave"
    />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, Search } from '@element-plus/icons-vue'

import TaskFormDialog from '@/components/TaskFormDialog.vue'
import { listCategories } from '@/api/category'
import {
  batchDeleteTasks,
  batchUpdateTasks,
  deleteTask,
  listTasks,
  updateTaskStatus
} from '@/api/task'
import { formatDateTime } from '@/utils/datetime'

const loading = ref(false)
const rows = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(10)
const sortValue = ref('start_time:asc')

const categories = ref([])
const selection = ref([])
const batchCategory = ref(null)
const batchPriority = ref('')

const dialogVisible = ref(false)
const editingTask = ref(null)

const filters = reactive({
  keyword: '',
  category_id: null,
  status: null,
  priority: null
})

function priorityType(priority) {
  return { 高: 'danger', 中: 'warning', 低: 'info' }[priority] || 'info'
}

function statusType(status) {
  return { 待办: 'info', 进行中: 'warning', 已完成: 'success' }[status] || 'info'
}

/** 组装查询参数，空值不下发，避免后端把空串当成条件 */
function buildParams() {
  const [sortBy, order] = sortValue.value.split(':')
  const params = { page: page.value, size: size.value, sort_by: sortBy, order }
  if (filters.keyword.trim()) params.keyword = filters.keyword.trim()
  if (filters.category_id) params.category_id = filters.category_id
  if (filters.status) params.status = filters.status
  if (filters.priority) params.priority = filters.priority
  return params
}

async function load() {
  loading.value = true
  try {
    const data = await listTasks(buildParams())
    rows.value = data.items || []
    total.value = data.total || 0
  } catch (error) {
    // 统一异常提示
  } finally {
    loading.value = false
  }
}

function reload() {
  page.value = 1
  load()
}

function onSizeChange() {
  page.value = 1
  load()
}

function resetFilters() {
  filters.keyword = ''
  filters.category_id = null
  filters.status = null
  filters.priority = null
  sortValue.value = 'start_time:asc'
  reload()
}

function onSelectionChange(list) {
  selection.value = list
}

function openCreate() {
  editingTask.value = null
  dialogVisible.value = true
}

function openEdit(row) {
  editingTask.value = row
  dialogVisible.value = true
}

function afterSave() {
  load()
}

async function toggleDone(row) {
  const next = row.status === '已完成' ? '待办' : '已完成'
  try {
    await updateTaskStatus(row.id, next)
    row.status = next
    ElMessage.success('状态已更新')
  } catch (error) {
    // 统一异常提示
  }
}

async function removeOne(row) {
  try {
    await ElMessageBox.confirm(`确定删除「${row.title}」吗？`, '删除任务', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
  } catch (error) {
    return
  }
  try {
    await deleteTask(row.id)
    ElMessage.success('任务已删除')
    load()
  } catch (error) {
    // 统一异常提示
  }
}

async function removeSelected() {
  const ids = selection.value.map((item) => item.id)
  try {
    await ElMessageBox.confirm(`确定删除选中的 ${ids.length} 条任务吗？`, '批量删除', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
  } catch (error) {
    return
  }
  try {
    await batchDeleteTasks(ids)
    ElMessage.success(`已删除 ${ids.length} 条任务`)
    selection.value = []
    load()
  } catch (error) {
    // 统一异常提示
  }
}

async function applyBatchCategory() {
  const ids = selection.value.map((item) => item.id)
  try {
    await batchUpdateTasks({ ids, category_id: batchCategory.value })
    ElMessage.success('分类已批量更新')
    batchCategory.value = null
    selection.value = []
    load()
  } catch (error) {
    // 统一异常提示
  }
}

async function applyBatchPriority() {
  const ids = selection.value.map((item) => item.id)
  try {
    await batchUpdateTasks({ ids, priority: batchPriority.value })
    ElMessage.success('优先级已批量更新')
    batchPriority.value = ''
    selection.value = []
    load()
  } catch (error) {
    // 统一异常提示
  }
}

onMounted(async () => {
  try {
    categories.value = (await listCategories()) || []
  } catch (error) {
    // 统一异常提示
  }
  load()
})
</script>

<style scoped>
.task-list-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.panel {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  padding: 12px;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
}

.search {
  width: 240px;
}

.sel {
  width: 150px;
}

.sel-sm {
  width: 130px;
}

.batch-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  padding: 10px 12px;
  background: #f4f8ff;
  border: 1px solid #d9ecff;
  border-radius: 8px;
}

.batch-text {
  font-size: 13px;
  color: #409eff;
  white-space: nowrap;
  margin-right: 4px;
}

.cell-title {
  display: flex;
  align-items: center;
  gap: 6px;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex: 0 0 auto;
}

.title-text {
  font-size: 14px;
  color: #303133;
}

.title-text.done {
  text-decoration: line-through;
  color: #a8abb2;
}

.cell-desc {
  margin-left: 14px;
  font-size: 12px;
  color: #909399;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 340px;
}

.cat-tag {
  color: #fff;
  border: none;
}

.pager {
  display: flex;
  justify-content: flex-end;
}
</style>
