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

    <el-row :gutter="16">
      <el-col :span="12">
        <el-card shadow="never" class="block">
          <template #header><span>近 30 天完成趋势</span></template>
          <div class="trend">
            <div v-for="day in trendDays" :key="day.key" class="trend-col" :title="`${day.key}：完成 ${day.done} / 共 ${day.total}`">
              <div class="trend-track">
                <div class="trend-total" :style="{ height: `${day.total ? Math.max(6, (day.total / trendMax) * 100) : 0}%` }"></div>
                <div class="trend-done-bar" :style="{ height: `${day.done ? Math.max(6, (day.done / trendMax) * 100) : 0}%` }"></div>
              </div>
              <span class="trend-label">{{ day.label }}</span>
            </div>
          </div>
          <div class="chart-legend">
            <span><i class="legend-box total"></i>任务总数</span>
            <span><i class="legend-box done"></i>已完成</span>
          </div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="never" class="block">
          <template #header><span>分类分布</span></template>
          <div v-if="categoryStats.length" class="dist-list">
            <div v-for="item in categoryStats" :key="item.name" class="dist-row">
              <span class="dist-name"><i class="dot" :style="{ background: item.color }"></i>{{ item.name }}</span>
              <el-progress class="dist-bar" :percentage="item.percent" :stroke-width="8" :show-text="false" :color="item.color" />
              <span class="dist-count">{{ item.count }} 项</span>
              <span class="dist-rate">{{ item.rate }}%</span>
            </div>
          </div>
          <el-empty v-else description="暂无任务数据" :image-size="50" />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <el-col :span="12">
        <el-card shadow="never" class="block">
          <template #header><span>优先级分布</span></template>
          <div class="dist-list">
            <div v-for="item in priorityStats" :key="item.name" class="dist-row">
              <span class="dist-name"><i class="dot" :style="{ background: item.color }"></i>{{ item.name }}</span>
              <el-progress class="dist-bar" :percentage="item.percent" :stroke-width="8" :show-text="false" :color="item.color" />
              <span class="dist-count">{{ item.count }} 项</span>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="never" class="block">
          <template #header><span>按星期分布</span></template>
          <div class="weekday-chart">
            <div v-for="day in weekdayStats" :key="day.name" class="weekday-col">
              <span class="weekday-count">{{ day.count }}</span>
              <div class="weekday-track">
                <div class="weekday-fill" :style="{ height: `${day.count ? Math.max(8, (day.count / weekdayMax) * 100) : 0}%` }"></div>
              </div>
              <span class="trend-label">{{ day.name }}</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { listTasks } from '@/api/task'

const loading = ref(false)
const tasks = ref([])

const doneTasks = computed(() => tasks.value.filter((t) => t.status === '已完成'))
const doneRate = computed(() =>
  tasks.value.length ? Math.round((doneTasks.value.length / tasks.value.length) * 100) : 0
)
const overdueCount = computed(
  () =>
    tasks.value.filter(
      (t) => t.status !== '已完成' && new Date(t.end_time) < new Date()
    ).length
)

const cards = computed(() => [
  { label: '全部任务', value: tasks.value.length, color: '#409EFF' },
  { label: '已完成', value: doneTasks.value.length, color: '#67C23A' },
  { label: '累计完成率', value: `${doneRate.value}%`, color: '#E6A23C' },
  { label: '逾期未完成', value: overdueCount.value, color: '#F56C6C' }
])

function dateKey(date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(
    date.getDate()
  ).padStart(2, '0')}`
}

const trendDays = computed(() => {
  const today = new Date()
  const days = []
  for (let i = 29; i >= 0; i -= 1) {
    const date = new Date(today.getFullYear(), today.getMonth(), today.getDate() - i)
    const key = dateKey(date)
    const items = tasks.value.filter((t) => dateKey(new Date(t.start_time)) === key)
    days.push({
      key,
      label: i % 7 === 1 ? `${date.getMonth() + 1}/${date.getDate()}` : '',
      total: items.length,
      done: items.filter((t) => t.status === '已完成').length
    })
  }
  return days
})

const trendMax = computed(() => Math.max(1, ...trendDays.value.map((d) => d.total)))

const categoryStats = computed(() => {
  const total = tasks.value.length || 1
  const map = new Map()
  tasks.value.forEach((t) => {
    const name = t.category?.name || '未分类'
    const color = t.category?.color || '#c0c4cc'
    const entry = map.get(name) || { name, color, count: 0, done: 0 }
    entry.count += 1
    if (t.status === '已完成') entry.done += 1
    map.set(name, entry)
  })
  return [...map.values()]
    .sort((a, b) => b.count - a.count)
    .map((item) => ({
      ...item,
      percent: Math.round((item.count / total) * 100),
      rate: Math.round((item.done / item.count) * 100)
    }))
})

const priorityStats = computed(() => {
  const total = tasks.value.length || 1
  return ['高', '中', '低'].map((name, index) => {
    const count = tasks.value.filter((t) => t.priority === name).length
    return {
      name,
      count,
      percent: Math.round((count / total) * 100),
      color: ['#f56c6c', '#e6a23c', '#67c23a'][index]
    }
  })
})

const weekdayStats = computed(() => {
  const names = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
  return names.map((name, index) => ({
    name,
    count: tasks.value.filter((t) => (new Date(t.start_time).getDay() + 6) % 7 === index).length
  }))
})

const weekdayMax = computed(() => Math.max(1, ...weekdayStats.value.map((d) => d.count)))

async function load() {
  loading.value = true
  try {
    const all = await listTasks({ size: 500 })
    tasks.value = all?.items || []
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

.trend {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 3px;
  height: 150px;
  padding-top: 8px;
}

.trend-col {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
  min-width: 0;
}

.trend-track {
  flex: 1;
  width: 100%;
  max-width: 18px;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  background: #f5f7fa;
  border-radius: 3px 3px 0 0;
  overflow: hidden;
  position: relative;
}

.trend-total {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  background: #dbeafe;
}

.trend-done-bar {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  background: #409eff;
}

.trend-label {
  font-size: 10px;
  color: #909399;
  margin-top: 4px;
  white-space: nowrap;
}

.chart-legend {
  display: flex;
  gap: 16px;
  justify-content: flex-end;
  margin-top: 8px;
  font-size: 11px;
  color: #909399;
}

.legend-box {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 2px;
  margin-right: 4px;
  vertical-align: middle;
}

.legend-box.total {
  background: #dbeafe;
}

.legend-box.done {
  background: #409eff;
}

.dist-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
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
  width: 48px;
  text-align: right;
  color: #909399;
  font-variant-numeric: tabular-nums;
}

.dist-rate {
  width: 36px;
  text-align: right;
  color: #67c23a;
  font-variant-numeric: tabular-nums;
}

.dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 8px;
}

.weekday-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 168px;
  padding-top: 8px;
}

.weekday-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  height: 100%;
}

.weekday-count {
  font-size: 11px;
  color: #909399;
  font-variant-numeric: tabular-nums;
}

.weekday-track {
  flex: 1;
  width: 24px;
  display: flex;
  align-items: flex-end;
  background: #f2f4f7;
  border-radius: 4px 4px 0 0;
  overflow: hidden;
}

.weekday-fill {
  width: 100%;
  background: linear-gradient(180deg, #79c4ff, #409eff);
  border-radius: 4px 4px 0 0;
}

@media (max-width: 767px) {
  .el-col {
    flex: 0 0 100% !important;
    max-width: 100% !important;
    margin-bottom: 12px;
  }
}
</style>
