<template>
  <div v-loading="loading">
    <el-row :gutter="16">
      <el-col :span="6" class="stat-col" v-for="card in cards" :key="card.label">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-value" :style="{ color: card.color }">{{ card.value }}</div>
          <div class="stat-label">{{ card.label }}</div>
        </el-card>
      </el-col>
    </el-row>

    <div class="rate-card">
      <div class="rate-row">
        <div class="rate-main">
          <div class="rate-head">
            <span>本周完成率</span>
            <span class="rate-value">{{ weekCompletionRate }}%</span>
          </div>
          <el-progress :percentage="weekCompletionRate" :stroke-width="8" :show-text="false" />
          <div class="rate-sub">{{ doneCount }} / {{ weekTasks.length }} 项已完成</div>
        </div>
        <div class="rate-main">
          <div class="rate-head">
            <span>累计完成率</span>
            <span class="rate-value">{{ totalCompletionRate }}%</span>
          </div>
          <el-progress :percentage="totalCompletionRate" :stroke-width="8" :show-text="false" color="#67C23A" />
          <div class="rate-sub">{{ totalDone }} / {{ totalTasks }} 项已完成</div>
        </div>
      </div>
    </div>

    <div v-if="overdueTasks.length" class="overdue-card">
      <div class="overdue-head">
        <span class="overdue-title">逾期未完成任务 · {{ overdueTasks.length }} 项</span>
        <span class="overdue-hint">已过结束时间，建议尽快处理</span>
      </div>
      <div v-for="task in overdueTasks.slice(0, 5)" :key="task.id" class="overdue-item">
        <span class="dot" :style="{ background: task.category?.color || '#c0c4cc' }"></span>
        <span class="overdue-name" @click="jumpToDate(task.start_time)">{{ task.title }}</span>
        <span class="overdue-time">截止 {{ formatTime(task.end_time) }}</span>
        <el-button link type="success" size="small" @click="quickComplete(task)">标记完成</el-button>
      </div>
      <div v-if="overdueTasks.length > 5" class="overdue-more">
        还有 {{ overdueTasks.length - 5 }} 项，可在任务列表中筛选「逾期」查看
      </div>
    </div>

    <el-row :gutter="16">
      <el-col :span="12" class="chart-col">
        <el-card shadow="never" class="block">
          <template #header><span>本周分类分布</span></template>
          <div v-if="categoryStats.length" class="dist-list">
            <div v-for="item in categoryStats" :key="item.name" class="dist-row">
              <span class="dist-name">
                <span class="dot" :style="{ background: item.color }"></span>{{ item.name }}
              </span>
              <el-progress
                class="dist-bar"
                :percentage="item.percent"
                :stroke-width="8"
                :show-text="false"
                :color="item.color"
              />
              <span class="dist-count">{{ item.count }} 项</span>
            </div>
          </div>
          <el-empty v-else description="本周还没有安排任务" :image-size="50" />
        </el-card>
      </el-col>
      <el-col :span="12" class="chart-col">
        <el-card shadow="never" class="block">
          <template #header><span>近 7 天完成趋势</span></template>
          <div class="trend">
            <div v-for="day in trendDays" :key="day.key" class="trend-col">
              <span class="trend-done">{{ day.done }}</span>
              <div class="trend-track" :title="`${day.key}：完成 ${day.done} / 共 ${day.total} 项`">
                <div
                  class="trend-fill"
                  :style="{ height: `${day.done ? Math.max(14, (day.done / trendMax) * 100) : 0}%` }"
                ></div>
              </div>
              <span class="trend-label">{{ day.label }}</span>
            </div>
          </div>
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
            <span :class="['title-link', { done: row.status === '已完成' }]" @click="jumpToDate(row.start_time)">
              {{ row.title }}
            </span>
          </template>
        </el-table-column>
        <el-table-column label="分类" width="90">
          <template #default="{ row }">{{ row.category?.name || '未分类' }}</template>
        </el-table-column>
        <el-table-column label="地点" min-width="120">
          <template #default="{ row }">{{ row.location || '—' }}</template>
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
        <el-table-column label="操作" width="90" align="center">
          <template #default="{ row }">
            <el-button
              v-if="row.status !== '已完成'"
              link
              type="success"
              size="small"
              @click="quickComplete(row)"
            >
              完成
            </el-button>
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card shadow="never" class="block">
      <template #header>
        <div class="block-header">
          <span>即将开始</span>
          <el-button link type="primary" size="small" @click="router.push('/calendar')">查看日历</el-button>
        </div>
      </template>
      <div v-if="upcomingTasks.length" class="upcoming-list">
        <div v-for="task in upcomingTasks" :key="task.id" class="upcoming-item" @click="jumpToDate(task.start_time)">
          <span class="upcoming-dot" :style="{ background: task.category?.color || '#c0c4cc' }"></span>
          <span class="upcoming-time">{{ shortTime(task.start_time) }}</span>
          <span class="upcoming-title">{{ task.title }}</span>
          <span v-if="task.location" class="upcoming-loc">{{ task.location }}</span>
          <el-tag size="small" effect="plain" :type="priorityType(task.priority)">{{ task.priority }}</el-tag>
        </div>
      </div>
      <el-empty v-else description="近期没有待办安排" :image-size="60" />
    </el-card>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { listCategories } from '@/api/category'
import { listTasks, updateTaskStatus } from '@/api/task'
import { toLocalISO, weekBounds } from '@/utils/datetime'

const router = useRouter()
const loading = ref(false)
const categories = ref([])
const weekTasks = ref([])
const overdueTasks = ref([])
const trendTasks = ref([])
const totalTasks = ref(0)
const totalDone = ref(0)

const doneCount = computed(() => weekTasks.value.filter((t) => t.status === '已完成').length)

const weekCompletionRate = computed(() =>
  weekTasks.value.length ? Math.round((doneCount.value / weekTasks.value.length) * 100) : 0
)

const totalCompletionRate = computed(() =>
  totalTasks.value ? Math.round((totalDone.value / totalTasks.value) * 100) : 0
)

const cards = computed(() => [
  { label: '本周任务', value: weekTasks.value.length, color: '#409EFF' },
  {
    label: '已完成',
    value: doneCount.value,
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

const categoryStats = computed(() => {
  const map = new Map()
  weekTasks.value.forEach((task) => {
    const name = task.category?.name || '未分类'
    const color = task.category?.color || '#c0c4cc'
    const entry = map.get(name) || { name, color, count: 0 }
    entry.count += 1
    map.set(name, entry)
  })
  const total = weekTasks.value.length || 1
  return [...map.values()]
    .sort((a, b) => b.count - a.count)
    .map((item) => ({ ...item, percent: Math.round((item.count / total) * 100) }))
})

const trendDays = computed(() => {
  const days = []
  const today = new Date()
  for (let i = 6; i >= 0; i -= 1) {
    const date = new Date(today.getFullYear(), today.getMonth(), today.getDate() - i)
    const key = dateKey(date)
    const items = trendTasks.value.filter((t) => dateKey(new Date(t.start_time)) === key)
    days.push({
      key,
      label: `${date.getMonth() + 1}/${date.getDate()}`,
      total: items.length,
      done: items.filter((t) => t.status === '已完成').length
    })
  }
  return days
})

const trendMax = computed(() => Math.max(1, ...trendDays.value.map((day) => day.done)))

function dateKey(date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(
    date.getDate()
  ).padStart(2, '0')}`
}

function fmt(date) {
  const m = `${date.getMonth() + 1}`.padStart(2, '0')
  const d = `${date.getDate()}`.padStart(2, '0')
  return `${m}-${d}`
}

const upcomingTasks = computed(() =>
  weekTasks.value
    .filter((t) => t.status !== '已完成' && new Date(t.start_time) >= new Date())
    .sort((a, b) => new Date(a.start_time) - new Date(b.start_time))
    .slice(0, 4)
)

function formatTime(value) {
  if (!value) return ''
  return value.replace('T', ' ').slice(0, 16)
}

function shortTime(value) {
  if (!value) return ''
  return value.replace('T', ' ').slice(5, 16)
}

function priorityType(priority) {
  return { 高: 'danger', 中: 'warning', 低: 'success' }[priority] || 'info'
}

function statusType(status) {
  return { 待办: 'info', 进行中: 'warning', 已完成: 'success' }[status] || 'info'
}

function jumpToDate(value) {
  const date = (value || '').slice(0, 10)
  router.push({ path: '/calendar', query: date ? { date } : {} })
}

async function quickComplete(task) {
  try {
    await updateTaskStatus(task.id, '已完成')
    task.status = '已完成'
    overdueTasks.value = overdueTasks.value.filter((item) => item.id !== task.id)
    ElMessage.success('已标记完成')
  } catch (error) {
    // 统一异常提示
  }
}

async function load() {
  loading.value = true
  try {
    const { start, end } = weekBounds()
    const trendStart = new Date()
    trendStart.setDate(trendStart.getDate() - 6)
    trendStart.setHours(0, 0, 0, 0)
    const [cats, week, all, allDoneData, overdue, trend] = await Promise.all([
      listCategories(),
      listTasks({
        start: toLocalISO(start),
        end: toLocalISO(end),
        sort_by: 'start_time',
        order: 'asc',
        size: 200
      }),
      listTasks({ size: 1 }),
      listTasks({ status: '已完成', size: 1 }),
      listTasks({ overdue: true, sort_by: 'end_time', order: 'asc', size: 100 }),
      listTasks({
        start: toLocalISO(trendStart),
        end: toLocalISO(new Date()),
        sort_by: 'start_time',
        order: 'asc',
        size: 500
      })
    ])
    categories.value = cats || []
    weekTasks.value = week?.items || []
    totalTasks.value = all?.total || 0
    totalDone.value = allDoneData?.total || 0
    overdueTasks.value = overdue?.items || []
    trendTasks.value = trend?.items || []
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.stat-card {
  margin-bottom: var(--app-gap);
}

.rate-card,
.overdue-card {
  padding: 12px 16px;
  margin-bottom: var(--app-gap);
  background: var(--app-surface);
  border: 1px solid var(--app-border);
  border-radius: var(--app-radius);
}

.rate-row {
  display: flex;
  gap: 24px;
}

.rate-main {
  flex: 1;
}

.rate-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  margin-bottom: 8px;
  font-size: 13px;
  color: #606266;
}

.rate-value {
  font-size: 18px;
  font-weight: 600;
  color: var(--app-primary);
  font-variant-numeric: tabular-nums;
}

.rate-sub {
  margin-top: 6px;
  font-size: 12px;
  color: var(--app-muted);
}

.overdue-card {
  border-color: #fbc4c4;
  background: #fff7f7;
}

.overdue-head {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 6px;
}

.overdue-title {
  font-size: 13px;
  font-weight: 600;
  color: #f56c6c;
}

.overdue-hint,
.overdue-more {
  font-size: 12px;
  color: #c0a0a0;
}

.overdue-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 0;
  font-size: 13px;
}

.overdue-name {
  cursor: pointer;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.overdue-name:hover {
  color: var(--app-primary);
}

.overdue-time {
  margin-left: auto;
  font-size: 12px;
  color: #909399;
  font-variant-numeric: tabular-nums;
}

.overdue-more {
  margin-top: 4px;
}

.dist-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 4px 0;
}

.dist-row {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
}

.dist-name {
  width: 72px;
  flex: 0 0 auto;
  color: #606266;
}

.dist-bar {
  flex: 1;
}

.dist-count {
  width: 40px;
  text-align: right;
  color: #909399;
  font-variant-numeric: tabular-nums;
}

.trend {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 150px;
  padding: 8px 0 0;
}

.trend-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  height: 100%;
}

.trend-done {
  font-size: 11px;
  color: #909399;
  font-variant-numeric: tabular-nums;
}

.trend-track {
  flex: 1;
  width: 22px;
  display: flex;
  align-items: flex-end;
  background: #f2f4f7;
  border-radius: 4px 4px 0 0;
  overflow: hidden;
}

.trend-fill {
  width: 100%;
  background: linear-gradient(180deg, #79c4ff, #409eff);
  border-radius: 4px 4px 0 0;
  transition: height 0.25s ease;
}

.trend-label {
  font-size: 11px;
  color: #909399;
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

.title-link {
  cursor: pointer;
}

.title-link:hover {
  color: var(--app-primary);
}

.done {
  color: #c0c4cc;
  text-decoration: line-through;
}

.muted {
  color: #c0c4cc;
}

.upcoming-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.upcoming-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  border-radius: 6px;
  font-size: 13px;
  cursor: pointer;
}

.upcoming-item:hover {
  background: #f5f7fa;
}

.upcoming-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex: 0 0 auto;
}

.upcoming-time {
  color: #909399;
  font-variant-numeric: tabular-nums;
  flex: 0 0 auto;
}

.upcoming-title {
  font-weight: 500;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.upcoming-loc {
  color: #909399;
  font-size: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 160px;
}

.upcoming-item .el-tag {
  margin-left: auto;
  flex: 0 0 auto;
}

@media (max-width: 767px) {
  .stat-col {
    flex: 0 0 50% !important;
    max-width: 50% !important;
    margin-bottom: 8px;
  }

  .stat-card {
    margin-bottom: 0;
  }

  .chart-col {
    flex: 0 0 100% !important;
    max-width: 100% !important;
  }

  .rate-row {
    gap: 12px;
  }
}
</style>
