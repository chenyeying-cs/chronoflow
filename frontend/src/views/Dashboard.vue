<template>
  <div v-loading="loading">
    <el-row :gutter="16">
      <el-col :span="6" v-for="card in cards" :key="card.label">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value" :style="{ color: card.color }">{{ card.value }}</div>
          <div class="stat-label">{{ card.label }}</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="block">
      <template #header>
        <div class="block-header">
          <span>本周任务</span>
          <el-tag type="info" size="small">{{ weekRange }}</el-tag>
        </div>
      </template>

      <el-table :data="weekTasks" size="default" empty-text="本周还没有安排任务">
        <el-table-column label="任务" min-width="220">
          <template #default="{ row }">
            <span class="dot" :style="{ background: row.category?.color || '#c0c4cc' }"></span>
            <span :class="{ done: row.status === '已完成' }">{{ row.title }}</span>
          </template>
        </el-table-column>
        <el-table-column label="分类" width="90">
          <template #default="{ row }">{{ row.category?.name || '未分类' }}</template>
        </el-table-column>
        <el-table-column label="开始时间" width="170">
          <template #default="{ row }">{{ formatTime(row.start_time) }}</template>
        </el-table-column>
        <el-table-column label="优先级" width="80">
          <template #default="{ row }">
            <el-tag :type="priorityType(row.priority)" size="small">{{ row.priority }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small" effect="plain">{{ row.status }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card shadow="never" class="block">
      <template #header>开发进度</template>
      <el-steps :active="1" finish-status="success" align-center>
        <el-step title="Day 1" description="需求 · 数据库 · 后端骨架 · 前端骨架" />
        <el-step title="Day 2" description="日/周/月视图" />
        <el-step title="Day 3" description="列表视图与批量操作" />
        <el-step title="Day 4" description="智能体模块" />
        <el-step title="Day 5" description="测试 · 文档 · 演示" />
      </el-steps>
      <el-alert
        class="tip"
        type="success"
        :closable="false"
        show-icon
        title="后端已连通"
        :description="`共 ${categories.length} 个分类、${totalTasks} 条任务，数据来自 MySQL 实时查询。日历视图将在 Day 2 接入。`"
      />
    </el-card>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { listCategories } from '@/api/category'
import { listTasks } from '@/api/task'

const loading = ref(false)
const categories = ref([])
const weekTasks = ref([])
const totalTasks = ref(0)

const cards = computed(() => [
  { label: '本周任务', value: weekTasks.value.length, color: '#409EFF' },
  {
    label: '已完成',
    value: weekTasks.value.filter((t) => t.status === '已完成').length,
    color: '#67C23A'
  },
  {
    label: '高优先级待办',
    value: weekTasks.value.filter((t) => t.priority === '高' && t.status !== '已完成').length,
    color: '#F56C6C'
  },
  { label: '分类数', value: categories.value.length, color: '#E6A23C' }
])

const weekRange = computed(() => {
  const { start, end } = weekBounds()
  return `${fmt(start)} ~ ${fmt(end)}`
})

function fmt(date) {
  const m = `${date.getMonth() + 1}`.padStart(2, '0')
  const d = `${date.getDate()}`.padStart(2, '0')
  return `${m}-${d}`
}

function weekBounds() {
  const now = new Date()
  const day = now.getDay() === 0 ? 7 : now.getDay()
  const start = new Date(now.getFullYear(), now.getMonth(), now.getDate() - (day - 1), 0, 0, 0)
  const end = new Date(start.getTime() + 7 * 24 * 3600 * 1000 - 1000)
  return { start, end }
}

function formatTime(value) {
  if (!value) return ''
  return value.replace('T', ' ').slice(0, 16)
}

function priorityType(priority) {
  return { 高: 'danger', 中: 'warning', 低: 'info' }[priority] || 'info'
}

function statusType(status) {
  return { 待办: 'info', 进行中: 'warning', 已完成: 'success' }[status] || 'info'
}

async function load() {
  loading.value = true
  try {
    const { start, end } = weekBounds()
    const [cats, week, all] = await Promise.all([
      listCategories(),
      listTasks({
        start: start.toISOString(),
        end: end.toISOString(),
        sort_by: 'start_time',
        order: 'asc',
        size: 200
      }),
      listTasks({ size: 1 })
    ])
    categories.value = cats || []
    weekTasks.value = week?.items || []
    totalTasks.value = all?.total || 0
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.stat-card {
  margin-bottom: 16px;
}

.stat-value {
  font-size: 26px;
  font-weight: 600;
  line-height: 1.2;
}

.stat-label {
  margin-top: 6px;
  font-size: 13px;
  color: #909399;
}

.block {
  margin-bottom: 16px;
}

.block-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 8px;
}

.done {
  color: #c0c4cc;
  text-decoration: line-through;
}

.tip {
  margin-top: 20px;
}
</style>
