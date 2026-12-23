<template>
  <div class="completed-page">
    <div class="panel">
      <el-input
        v-model="keyword"
        placeholder="搜索已完成任务"
        clearable
        class="search"
        :prefix-icon="Search"
        @clear="reload"
        @keyup.enter="reload"
      />
      <el-select v-model="categoryId" placeholder="全部分类" clearable class="sel" @change="reload">
        <el-option v-for="item in categories" :key="item.id" :label="item.name" :value="item.id" />
      </el-select>
      <el-button :icon="Search" type="primary" @click="reload">查询</el-button>
      <el-button :icon="Refresh" @click="resetFilters">重置</el-button>
      <span class="total-text">共 {{ total }} 条已完成任务</span>
    </div>

    <div v-if="selection.length" class="batch-bar">
      <span class="batch-text">已选 {{ selection.length }} 项</span>
      <el-button size="small" type="primary" plain @click="restoreSelected">批量恢复为待办</el-button>
      <el-button size="small" type="danger" plain @click="deleteSelected">批量删除</el-button>
    </div>

    <el-table
      v-loading="loading"
      :data="rows"
      row-key="id"
      stripe
      height="calc(100vh - 250px)"
      @selection-change="(list) => (selection = list)"
    >
      <el-table-column type="selection" width="44" reserve-selection />
      <el-table-column label="任务" min-width="260">
        <template #default="{ row }">
          <div class="cell-title">
            <span class="dot" :style="{ background: row.category?.color || '#c0c4cc' }"></span>
            <span class="title-text">{{ row.title }}</span>
          </div>
          <div v-if="row.location" class="cell-desc">地点：{{ row.location }}</div>
        </template>
      </el-table-column>
      <el-table-column label="分类" width="110">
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
      <el-table-column label="结束时间" width="160">
        <template #default="{ row }">{{ formatDateTime(row.end_time) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="160">
        <template #default="{ row }">
          <el-button link type="primary" size="small" @click="restoreOne(row)">恢复为待办</el-button>
          <el-button link type="danger" size="small" @click="deleteOne(row)">删除</el-button>
        </template>
      </el-table-column>
      <template #empty>
        <el-empty description="还没有已完成的任务" />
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
        @size-change="reload"
      />
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Search } from '@element-plus/icons-vue'
import { listCategories } from '@/api/category'
import { batchDeleteTasks, batchUpdateTasks, deleteTask, listTasks, updateTaskStatus } from '@/api/task'
import { formatDateTime } from '@/utils/datetime'

const loading = ref(false)
const rows = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(10)
const categories = ref([])
const selection = ref([])
const keyword = ref('')
const categoryId = ref(null)

function priorityType(priority) {
  return { 高: 'danger', 中: 'warning', 低: 'success' }[priority] || 'info'
}

function buildParams() {
  const params = {
    status: '已完成',
    page: page.value,
    size: size.value,
    sort_by: 'end_time',
    order: 'desc'
  }
  if (keyword.value.trim()) params.keyword = keyword.value.trim()
  if (categoryId.value) params.category_id = categoryId.value
  return params
}

async function load() {
  loading.value = true
  try {
    const data = await listTasks(buildParams())
    rows.value = data.items || []
    total.value = data.total || 0
  } finally {
    loading.value = false
  }
}

function reload() {
  page.value = 1
  load()
}

function resetFilters() {
  keyword.value = ''
  categoryId.value = null
  reload()
}

async function restoreOne(row) {
  try {
    await updateTaskStatus(row.id, '待办')
    ElMessage.success('已恢复为待办')
    load()
  } catch (error) {
    // 统一异常提示
  }
}

async function restoreSelected() {
  const ids = selection.value.map((item) => item.id)
  try {
    const data = await batchUpdateTasks({ ids, status: '待办' })
    ElMessage.success(`已恢复 ${data.updated} 条任务`)
    selection.value = []
    load()
  } catch (error) {
    // 统一异常提示
  }
}

async function deleteOne(row) {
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

async function deleteSelected() {
  const ids = selection.value.map((item) => item.id)
  try {
    await ElMessageBox.confirm(`确定删除选中的 ${ids.length} 条已完成任务吗？`, '批量删除', {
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
.completed-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.panel,
.batch-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  padding: 12px;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
}

.batch-bar {
  background: #f4f8ff;
  border-color: #d9ecff;
  padding: 10px 12px;
}

.search {
  width: 220px;
}

.sel {
  width: 150px;
}

.total-text {
  margin-left: auto;
  font-size: 12px;
  color: #909399;
}

.batch-text {
  font-size: 13px;
  color: #409eff;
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
