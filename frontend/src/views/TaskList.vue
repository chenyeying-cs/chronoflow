<template>
  <div class="task-list-page">
    <!-- 筛选区 -->
    <div class="panel">
      <el-radio-group v-model="filters.range" size="small" @change="onRangeTabChange">
        <el-radio-button value="all">全部</el-radio-button>
        <el-radio-button value="today">今天</el-radio-button>
        <el-radio-button value="week">本周</el-radio-button>
        <el-radio-button value="overdue">逾期</el-radio-button>
      </el-radio-group>
      <el-date-picker
        v-model="filters.dates"
        type="daterange"
        size="default"
        class="date-range"
        range-separator="至"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        format="YYYY-MM-DD"
        value-format="YYYY-MM-DD"
        @change="onDateRangeChange"
      />
      <el-input
        v-model="filters.keyword"
        placeholder="搜索任务标题、地点或描述"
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
      <el-select :model-value="primarySortValue" class="sel sort-sel" @change="onPrimarySortChange">
        <el-option label="开始时间 早→晚（同级按优先级）" value="start_time:asc" />
        <el-option label="开始时间 晚→早（同级按优先级）" value="start_time:desc" />
        <el-option label="结束时间 早→晚（同级按时间）" value="end_time:asc" />
        <el-option label="优先级 高→低（同级按时间）" value="priority:asc" />
        <el-option label="优先级 低→高（同级按时间）" value="priority:desc" />
        <el-option label="分类 名称正序（同级按时间）" value="category:asc" />
        <el-option label="分类 名称倒序（同级按时间）" value="category:desc" />
        <el-option label="创建时间 新→旧（同级按时间）" value="created_at:desc" />
      </el-select>
      <el-popover
        v-model:visible="sortPopoverVisible"
        placement="bottom-start"
        :width="360"
        trigger="click"
        @show="syncSortRules"
      >
        <template #reference>
          <el-button :icon="Sort">多字段排序{{ sortRuleCount > 1 ? ` (${sortRuleCount})` : '' }}</el-button>
        </template>
        <div class="multi-sort">
          <div class="multi-sort-head">按条件顺序依次排序，最多 3 级</div>
          <div v-for="(rule, index) in sortRules" :key="index" class="sort-rule">
            <span class="sort-level">{{ index + 1 }}</span>
            <el-select v-model="rule.field" size="small" class="rule-field">
              <el-option v-for="opt in sortFieldOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
            </el-select>
            <el-select v-model="rule.order" size="small" class="rule-order">
              <el-option label="升序" value="asc" />
              <el-option label="降序" value="desc" />
            </el-select>
            <el-button
              v-if="sortRules.length > 1"
              link
              type="danger"
              size="small"
              :icon="Delete"
              @click="removeSortRule(index)"
            />
          </div>
          <div class="multi-sort-foot">
            <el-button v-if="sortRules.length < 3" link type="primary" size="small" :icon="Plus" @click="addSortRule">
              添加条件
            </el-button>
            <el-button type="primary" size="small" @click="applyMultiSort">应用</el-button>
          </div>
        </div>
      </el-popover>
      <el-dropdown trigger="click" @command="onPresetCommand">
        <el-button :icon="Collection">方案</el-button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="save">保存当前筛选与排序…</el-dropdown-item>
            <el-dropdown-item v-for="item in presets" :key="item.name" :command="`apply:${item.name}`">
              {{ item.name }}
            </el-dropdown-item>
            <el-dropdown-item
              v-for="item in presets"
              :key="`del-${item.name}`"
              :command="`delete:${item.name}`"
              divided
            >
              删除方案：{{ item.name }}
            </el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
      <el-button :icon="Search" type="primary" @click="reload">查询</el-button>
      <el-button :icon="Refresh" @click="resetFilters">重置</el-button>
      <el-button :icon="Download" @click="exportCsv">导出 CSV</el-button>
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
      <el-select v-model="batchStatus" placeholder="批量改状态" clearable size="small" class="sel-sm">
        <el-option label="待办" value="待办" />
        <el-option label="进行中" value="进行中" />
        <el-option label="已完成" value="已完成" />
      </el-select>
      <el-button size="small" :disabled="!batchStatus" @click="applyBatchStatus">应用状态</el-button>
      <el-select v-model="batchShift" placeholder="批量顺延" clearable size="small" class="sel-sm">
        <el-option label="延后 1 小时" :value="60" />
        <el-option label="提前 1 小时" :value="-60" />
        <el-option label="延后 1 天" :value="1440" />
        <el-option label="提前 1 天" :value="-1440" />
      </el-select>
      <el-button size="small" :disabled="!batchShift" @click="applyBatchShift">应用顺延</el-button>
      <el-button size="small" type="danger" plain @click="removeSelected">批量删除</el-button>
    </div>

    <div v-if="undoItems.length" class="undo-bar">
      <span>已删除 {{ undoItems.length }} 条任务</span>
      <el-button link type="primary" size="small" @click="undoDelete">撤销</el-button>
      <el-button link size="small" @click="clearUndo">忽略</el-button>
    </div>

    <!-- 任务表格 -->
    <el-table
      ref="tableRef"
      v-loading="loading"
      :data="rows"
      row-key="id"
      stripe
      height="calc(100vh - 300px)"
      :default-sort="defaultSort"
      @sort-change="onSortChange"
      @selection-change="onSelectionChange"
    >
      <el-table-column type="selection" width="44" reserve-selection />
      <el-table-column label="任务" prop="title" min-width="260" sortable="custom">
        <template #default="{ row }">
          <div class="cell-title">
            <span class="dot" :style="{ background: row.category?.color || '#c0c4cc' }"></span>
            <span :class="['title-text', { done: row.status === '已完成' }]">{{ row.title }}</span>
          </div>
          <div v-if="row.location" class="cell-desc">地点：{{ row.location }}</div>
          <div v-if="row.description" class="cell-desc">{{ row.description }}</div>
        </template>
      </el-table-column>
      <el-table-column label="分类" prop="category" width="110" sortable="custom">
        <template #default="{ row }">
          <el-tag size="small" effect="plain" :color="row.category?.color || '#909399'" class="cat-tag">
            {{ row.category?.name || '未分类' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="优先级" prop="priority" width="100" sortable="custom">
        <template #default="{ row }">
          <el-tag size="small" :type="priorityType(row.priority)">{{ row.priority }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" prop="status" width="105" sortable="custom">
        <template #default="{ row }">
          <el-tag size="small" :type="statusType(row.status)">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="开始时间" prop="start_time" width="160" sortable="custom">
        <template #default="{ row }">{{ formatDateTime(row.start_time) }}</template>
      </el-table-column>
      <el-table-column label="结束时间" prop="end_time" width="160" sortable="custom">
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
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Collection, Delete, Download, Plus, Refresh, Search, Sort } from '@element-plus/icons-vue'

import TaskFormDialog from '@/components/TaskFormDialog.vue'
import { listCategories } from '@/api/category'
import {
  batchDeleteTasks,
  batchUpdateTasks,
  deleteTask,
  listTasks,
  restoreTasks,
  updateTaskStatus
} from '@/api/task'
import { formatDateTime, toLocalISO, weekBounds } from '@/utils/datetime'

const tableRef = ref()
const loading = ref(false)
const rows = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(10)
const sortValue = ref('start_time:asc')

const primarySortValue = computed(() => sortValue.value.split(',')[0])
const sortRuleCount = computed(() => sortValue.value.split(',').length)
const sortPopoverVisible = ref(false)
const sortRules = ref([])

const sortFieldOptions = [
  { label: '开始时间', value: 'start_time' },
  { label: '结束时间', value: 'end_time' },
  { label: '优先级', value: 'priority' },
  { label: '状态', value: 'status' },
  { label: '分类', value: 'category' },
  { label: '任务标题', value: 'title' },
  { label: '创建时间', value: 'created_at' }
]

const defaultSort = computed(() => {
  const [prop, order] = primarySortValue.value.split(':')
  return { prop, order: order === 'asc' ? 'ascending' : 'descending' }
})

function syncSortRules() {
  sortRules.value = sortValue.value.split(',').map((part) => {
    const [field, order] = part.split(':')
    return { field, order: order || 'asc' }
  })
}

function addSortRule() {
  const used = new Set(sortRules.value.map((item) => item.field))
  const next = sortFieldOptions.find((item) => !used.has(item.value))
  if (next) sortRules.value.push({ field: next.value, order: 'asc' })
}

function removeSortRule(index) {
  sortRules.value.splice(index, 1)
}

function applyMultiSort() {
  sortValue.value = sortRules.value.map((item) => `${item.field}:${item.order}`).join(',')
  sortPopoverVisible.value = false
  onSortSelectChange()
}

const categories = ref([])
const selection = ref([])
const batchCategory = ref(null)
const batchPriority = ref('')
const batchStatus = ref('')
const batchShift = ref(null)
const undoItems = ref([])
let undoTimer = null

const VIEW_KEY = 'schedule_task_view_v1'
const PRESETS_KEY = 'schedule_task_presets_v1'
const presets = ref([])

const dialogVisible = ref(false)
const editingTask = ref(null)

const filters = reactive({
  keyword: '',
  category_id: null,
  status: null,
  priority: null,
  range: 'all',
  dates: []
})

function priorityType(priority) {
  return { 高: 'danger', 中: 'warning', 低: 'success' }[priority] || 'info'
}

function statusType(status) {
  return { 待办: 'info', 进行中: 'warning', 已完成: 'success' }[status] || 'info'
}

/** 组装查询参数，空值不下发，避免后端把空串当成条件 */
function buildParams() {
  const parts = sortValue.value.split(',').map((part) => part.split(':'))
  const params = {
    page: page.value,
    size: size.value,
    sort_by: parts.map((part) => part[0]).join(','),
    order: parts.map((part) => part[1] || 'asc').join(',')
  }
  if (filters.keyword.trim()) params.keyword = filters.keyword.trim()
  if (filters.category_id) params.category_id = filters.category_id
  if (filters.status) params.status = filters.status
  if (filters.priority) params.priority = filters.priority
  if (filters.range === 'overdue') {
    params.overdue = true
  } else if ((filters.range === 'custom' || filters.range === 'today' || filters.range === 'week') &&
    filters.dates?.length === 2) {
    params.start = filters.dates[0]
    params.end = `${filters.dates[1]}T23:59:59`
  }
  return params
}

function saveViewState() {
  try {
    localStorage.setItem(VIEW_KEY, JSON.stringify({ filters, sort: sortValue.value }))
  } catch (error) {
    // 忽略本地存储不可用
  }
}

function restoreViewState() {
  try {
    const saved = JSON.parse(localStorage.getItem(VIEW_KEY) || 'null')
    if (saved?.filters) Object.assign(filters, saved.filters)
    if (saved?.sort) sortValue.value = saved.sort
  } catch (error) {
    // 忽略损坏的本地数据
  }
}

function loadPresets() {
  try {
    presets.value = JSON.parse(localStorage.getItem(PRESETS_KEY) || '[]')
  } catch (error) {
    presets.value = []
  }
}

function onRangeTabChange(value) {
  if (value === 'today') {
    const today = toLocalISO(new Date()).slice(0, 10)
    filters.dates = [today, today]
  } else if (value === 'week') {
    const { start, end } = weekBounds()
    filters.dates = [toLocalISO(start).slice(0, 10), toLocalISO(end).slice(0, 10)]
  } else if (value === 'overdue') {
    filters.dates = []
  } else if (value === 'all') {
    filters.dates = []
  }
  reload()
}

function onDateRangeChange(value) {
  filters.range = value?.length === 2 ? 'custom' : 'all'
  reload()
}

async function onPresetCommand(command) {
  if (command === 'save') {
    try {
      const { value } = await ElMessageBox.prompt('给当前筛选与排序方案起个名字', '保存方案', {
        confirmButtonText: '保存',
        cancelButtonText: '取消',
        inputPlaceholder: '例如：高优先级待办'
      })
      const name = (value || '').trim()
      if (!name) return
      const payload = {
        name,
        filters: { ...filters, dates: [...(filters.dates || [])] },
        sort: sortValue.value
      }
      presets.value = [...presets.value.filter((item) => item.name !== name), payload]
      localStorage.setItem(PRESETS_KEY, JSON.stringify(presets.value))
      ElMessage.success(`已保存方案「${name}」`)
    } catch (error) {
      // 用户取消
    }
    return
  }
  const [action, ...rest] = command.split(':')
  const name = rest.join(':')
  if (action === 'apply') {
    const preset = presets.value.find((item) => item.name === name)
    if (!preset) return
    Object.assign(filters, preset.filters)
    sortValue.value = preset.sort || 'start_time:asc'
    onSortSelectChange()
  } else if (action === 'delete') {
    presets.value = presets.value.filter((item) => item.name !== name)
    localStorage.setItem(PRESETS_KEY, JSON.stringify(presets.value))
    ElMessage.success(`已删除方案「${name}」`)
  }
}

async function load() {
  loading.value = true
  try {
    const data = await listTasks(buildParams())
    rows.value = data.items || []
    total.value = data.total || 0
    saveViewState()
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

/** 点击表头排序：与右上角排序下拉框双向同步；下拉框/多字段面板主动同步表头时忽略回传 */
let syncingHeader = false

function onSortChange({ prop, order }) {
  if (syncingHeader || !prop || !order) return
  const next = `${prop}:${order === 'ascending' ? 'asc' : 'desc'}`
  if (next === sortValue.value) return
  sortValue.value = next
  reload()
}

function onPrimarySortChange(value) {
  sortValue.value = value
  onSortSelectChange()
}

function onSortSelectChange() {
  const [prop, order] = primarySortValue.value.split(':')
  syncingHeader = true
  tableRef.value?.sort(prop, order === 'asc' ? 'ascending' : 'descending')
  setTimeout(() => { syncingHeader = false }, 0)
  reload()
}

function resetFilters() {
  filters.keyword = ''
  filters.category_id = null
  filters.status = null
  filters.priority = null
  filters.range = 'all'
  filters.dates = []
  sortValue.value = 'start_time:asc'
  onSortSelectChange()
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
    undoItems.value = selection.value.map((item) => ({
      title: item.title,
      description: item.description || null,
      location: item.location || null,
      start_time: item.start_time,
      end_time: item.end_time,
      category_id: item.category_id ?? null,
      priority: item.priority,
      status: item.status,
      remark: item.remark || null
    }))
    await batchDeleteTasks(ids)
    ElMessage.success(`已删除 ${ids.length} 条任务，可点击撤销`)
    selection.value = []
    load()
    clearTimeout(undoTimer)
    undoTimer = setTimeout(() => { undoItems.value = [] }, 15000)
  } catch (error) {
    undoItems.value = []
    // 统一异常提示
  }
}

function clearUndo() {
  clearTimeout(undoTimer)
  undoItems.value = []
}

async function undoDelete() {
  const items = [...undoItems.value]
  if (!items.length) return
  try {
    const data = await restoreTasks(items)
    ElMessage.success(`已恢复 ${data.restored} 条任务`)
    clearUndo()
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

async function applyBatchStatus() {
  const ids = selection.value.map((item) => item.id)
  try {
    await batchUpdateTasks({ ids, status: batchStatus.value })
    ElMessage.success('状态已批量更新')
    batchStatus.value = ''
    selection.value = []
    load()
  } catch (error) {
    // 统一异常提示
  }
}

async function applyBatchShift() {
  const ids = selection.value.map((item) => item.id)
  try {
    await batchUpdateTasks({ ids, shift_minutes: batchShift.value })
    ElMessage.success('时间已批量顺延')
    batchShift.value = null
    selection.value = []
    load()
  } catch (error) {
    // 统一异常提示
  }
}

function csvCell(value) {
  const text = value == null ? '' : String(value)
  return `"${text.replace(/"/g, '""')}"`
}

async function exportCsv() {
  try {
    const data = await listTasks({ ...buildParams(), page: 1, size: 500 })
    const items = data.items || []
    if (!items.length) {
      ElMessage.warning('当前条件下没有可导出的任务')
      return
    }
    const headers = ['标题', '分类', '地点', '开始时间', '结束时间', '优先级', '状态', '描述', '备注']
    const lines = [headers.map(csvCell).join(',')]
    items.forEach((task) => {
      lines.push(
        [
          task.title,
          task.category?.name || '未分类',
          task.location,
          formatDateTime(task.start_time),
          formatDateTime(task.end_time),
          task.priority,
          task.status,
          task.description,
          task.remark
        ].map(csvCell).join(',')
      )
    })
    const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `任务列表-${toLocalISO(new Date()).slice(0, 10)}.csv`
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
    ElMessage.success(`已导出 ${items.length} 条任务`)
  } catch (error) {
    // 统一异常提示
  }
}

onMounted(async () => {
  restoreViewState()
  loadPresets()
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

.sort-sel {
  width: 240px;
}

.date-range {
  width: 240px;
}

.undo-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  background: #f4f8ff;
  border: 1px solid #d9ecff;
  border-radius: 8px;
  font-size: 13px;
  color: #409eff;
}

.multi-sort-head {
  margin-bottom: 10px;
  font-size: 13px;
  color: #606266;
}

.sort-rule {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.sort-level {
  width: 18px;
  height: 18px;
  line-height: 18px;
  text-align: center;
  border-radius: 50%;
  background: #ecf5ff;
  color: #409eff;
  font-size: 11px;
}

.rule-field {
  flex: 1;
}

.rule-order {
  width: 84px;
}

.multi-sort-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 10px;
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
