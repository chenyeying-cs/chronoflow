<template>
  <div class="calendar-page">
    <div class="toolbar">
      <div class="toolbar-left">
        <el-button-group>
          <el-button :icon="ArrowLeft" @click="api()?.prev()" />
          <el-button @click="api()?.today()">今天</el-button>
          <el-button :icon="ArrowRight" @click="api()?.next()" />
        </el-button-group>
        <span class="range-title">{{ rangeTitle }}</span>
      </div>

      <div class="toolbar-right">
        <el-radio-group v-model="viewType" size="default">
          <el-radio-button value="timeGridDay">日</el-radio-button>
          <el-radio-button value="timeGridWeek">周</el-radio-button>
          <el-radio-button value="dayGridMonth">月</el-radio-button>
        </el-radio-group>
        <el-button type="primary" :icon="Plus" @click="openCreate()">新建任务</el-button>
      </div>
    </div>

    <div class="legend">
      <span class="legend-label">分类：</span>
      <el-checkbox-group v-model="visibleIds" size="small" @change="refetch">
        <el-checkbox v-for="item in categories" :key="item.id" :value="item.id">
          <span class="dot" :style="{ background: item.color }"></span>{{ item.name }}
        </el-checkbox>
      </el-checkbox-group>
      <span class="hint">点击空白时段可快速新建，拖拽任务块可调整时间</span>
    </div>

    <div class="calendar-wrap">
      <FullCalendar ref="calendarRef" :options="options">
        <template #dayCellContent="arg">
          <div v-if="arg.view.type === 'dayGridMonth'" class="day-cell-head">
            <span class="day-num">{{ arg.dayNumberText }}</span>
            <span v-if="dayCounts[toDateKey(arg.date)]" class="day-count">
              {{ dayCounts[toDateKey(arg.date)] }}
            </span>
          </div>
        </template>
        <template #eventContent="arg">
          <div class="ev-inner">
            <span v-if="arg.timeText && arg.view.type !== 'dayGridMonth'" class="ev-time">{{ arg.timeText }}</span>
            <span class="ev-title">{{ arg.event.title }}</span>
          </div>
        </template>
      </FullCalendar>
    </div>

    <TaskFormDialog
      v-model="dialogVisible"
      :task="editingTask"
      :default-range="defaultRange"
      :categories="categories"
      @saved="refetch"
    />

    <el-drawer v-model="drawerVisible" :with-header="false" size="380px">
      <template v-if="currentTask">
        <div class="detail-header">
          <span class="detail-dot" :style="{ background: currentTask.category?.color || '#c0c4cc' }"></span>
          <h3 class="detail-title">{{ currentTask.title }}</h3>
        </div>

        <el-tag :type="statusType(currentTask.status)" size="small" effect="dark">{{ currentTask.status }}</el-tag>
        <el-tag :type="priorityType(currentTask.priority)" size="small" class="ml8">{{ currentTask.priority }}优先级</el-tag>
        <el-tag type="info" size="small" class="ml8">{{ currentTask.category?.name || '未分类' }}</el-tag>

        <el-descriptions :column="1" border class="detail-desc">
          <el-descriptions-item label="开始">{{ formatDateTime(currentTask.start_time) }}</el-descriptions-item>
          <el-descriptions-item label="结束">{{ formatDateTime(currentTask.end_time) }}</el-descriptions-item>
          <el-descriptions-item label="描述">
            <span class="pre">{{ currentTask.description || '无' }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="备注">{{ currentTask.remark || '无' }}</el-descriptions-item>
          <el-descriptions-item label="创建时间">{{ formatDateTime(currentTask.created_at) }}</el-descriptions-item>
        </el-descriptions>

        <div class="detail-actions">
          <el-button type="primary" plain @click="editCurrent">编辑</el-button>
          <el-button v-if="currentTask.status !== '已完成'" type="success" plain @click="toggleStatus('已完成')">
            标记完成
          </el-button>
          <el-button v-else plain @click="toggleStatus('待办')">取消完成</el-button>
          <el-button type="danger" plain @click="removeCurrent">删除</el-button>
        </div>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { nextTick, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft, ArrowRight, Plus } from '@element-plus/icons-vue'
import FullCalendar from '@fullcalendar/vue3'
import dayGridPlugin from '@fullcalendar/daygrid'
import timeGridPlugin from '@fullcalendar/timegrid'
import interactionPlugin from '@fullcalendar/interaction'
import zhCnLocale from '@fullcalendar/core/locales/zh-cn'

import { useRoute } from 'vue-router'

import TaskFormDialog from '@/components/TaskFormDialog.vue'
import { listCategories } from '@/api/category'
import { deleteTask, listTasks, updateTask, updateTaskStatus } from '@/api/task'
import { addMinutes, formatDateTime, toLocalISO } from '@/utils/datetime'

const calendarRef = ref(null)
const route = useRoute()
const viewType = ref('timeGridWeek')
const rangeTitle = ref('')
const categories = ref([])
const visibleIds = ref([])

const dialogVisible = ref(false)
const editingTask = ref(null)
const defaultRange = ref({ start: null, end: null })

const drawerVisible = ref(false)
const currentTask = ref(null)

/** 月视图每日任务数量：'YYYY-MM-DD' -> count */
const dayCounts = ref({})

const api = () => calendarRef.value?.getApi()

/** 本地日期键，避免 toISOString 的时区偏移 */
function toDateKey(date) {
  const d = new Date(date)
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${m}-${day}`
}

/** 统计每天命中的任务数（跨天任务在覆盖的每一天都计数） */
function buildDayCounts(items) {
  const map = {}
  items.forEach((task) => {
    const start = new Date(task.start_time)
    const end = new Date(task.end_time)
    const cursor = new Date(start.getFullYear(), start.getMonth(), start.getDate())
    const last = new Date(end.getFullYear(), end.getMonth(), end.getDate())
    let guard = 0
    while (cursor <= last && guard < 60) {
      const key = toDateKey(cursor)
      map[key] = (map[key] || 0) + 1
      cursor.setDate(cursor.getDate() + 1)
      guard += 1
    }
  })
  dayCounts.value = map
}

/** 分类颜色映射，未分类用灰色 */
function colorOf(task) {
  return task?.category?.color || '#909399'
}

function toEvent(task) {
  return {
    id: String(task.id),
    title: task.title,
    start: task.start_time,
    end: task.end_time,
    backgroundColor: colorOf(task),
    borderColor: colorOf(task),
    textColor: '#ffffff',
    classNames: task.status === '已完成' ? ['event-done'] : [],
    extendedProps: { task }
  }
}

/** 按当前视口范围向后台取数据 */
async function fetchEvents(info, successCallback, failureCallback) {
  try {
    const data = await listTasks({
      start: toLocalISO(info.start),
      end: toLocalISO(new Date(info.end.getTime() - 1000)),
      size: 500,
      sort_by: 'start_time',
      order: 'asc'
    })
    let items = data.items || []
    if (visibleIds.value.length) {
      items = items.filter((t) => !t.category_id || visibleIds.value.includes(t.category_id))
    }
    buildDayCounts(items)
    successCallback(items.map(toEvent))
  } catch (error) {
    failureCallback(error)
  }
}

function refetch() {
  api()?.refetchEvents()
}

function onDatesSet(info) {
  rangeTitle.value = info.view.title
  if (viewType.value !== info.view.type) viewType.value = info.view.type
}

/** 点击空白时段：日/周视图精确到时间，月视图跳转到当天日视图 */
function onDateClick(info) {
  if (info.view.type === 'dayGridMonth') {
    viewType.value = 'timeGridDay'
    api()?.gotoDate(info.date)
    return
  }
  let start
  if (info.allDay) {
    start = new Date(info.date)
    start.setHours(9, 0, 0, 0)
  } else {
    start = new Date(info.date)
  }
  openCreate(start, addMinutes(start, 60))
}

function onSelect(info) {
  openCreate(info.start, info.end)
  api()?.unselect()
}

function openCreate(start = null, end = null) {
  editingTask.value = null
  defaultRange.value = {
    start: start ? toLocalISO(start) : null,
    end: end ? toLocalISO(end) : null
  }
  dialogVisible.value = true
}

function onEventClick(info) {
  currentTask.value = info.event.extendedProps.task
  drawerVisible.value = true
}

function durationMs(task) {
  return new Date(task.end_time).getTime() - new Date(task.start_time).getTime()
}

/** 拖拽改期：先写库，失败回滚 */
async function onEventDrop(info) {
  const task = info.event.extendedProps.task
  const endTime = info.event.end
    ? toLocalISO(info.event.end)
    : toLocalISO(new Date(info.event.start.getTime() + durationMs(task)))
  try {
    await updateTask(task.id, { start_time: toLocalISO(info.event.start), end_time: endTime })
    ElMessage.success('时间已调整')
  } catch (error) {
    info.revert()
  }
}

async function onEventResize(info) {
  const task = info.event.extendedProps.task
  try {
    await updateTask(task.id, {
      start_time: toLocalISO(info.event.start),
      end_time: toLocalISO(info.event.end)
    })
    ElMessage.success('时长已调整')
  } catch (error) {
    info.revert()
  }
}

const options = {
  plugins: [dayGridPlugin, timeGridPlugin, interactionPlugin],
  initialView: viewType.value,
  locale: zhCnLocale,
  headerToolbar: false,
  height: '100%',
  expandRows: true,
  nowIndicator: true,
  allDaySlot: true,
  slotMinTime: '06:00:00',
  slotMaxTime: '23:00:00',
  slotLabelFormat: { hour: '2-digit', minute: '2-digit', hour12: false },
  eventTimeFormat: { hour: '2-digit', minute: '2-digit', hour12: false },
  dayMaxEvents: 3,
  firstDay: 1,
  selectable: true,
  selectMirror: true,
  editable: true,
  eventResizableFromStart: true,
  events: fetchEvents,
  datesSet: onDatesSet,
  dateClick: onDateClick,
  select: onSelect,
  eventClick: onEventClick,
  eventDrop: onEventDrop,
  eventResize: onEventResize
}

watch(viewType, (value) => {
  const instance = api()
  if (instance && instance.view.type !== value) instance.changeView(value)
})

function statusType(status) {
  return { 待办: 'info', 进行中: 'warning', 已完成: 'success' }[status] || 'info'
}

function priorityType(priority) {
  return { 高: 'danger', 中: 'warning', 低: 'info' }[priority] || 'info'
}

function editCurrent() {
  editingTask.value = currentTask.value
  drawerVisible.value = false
  dialogVisible.value = true
}

async function toggleStatus(status) {
  try {
    const updated = await updateTaskStatus(currentTask.value.id, status)
    currentTask.value = updated
    refetch()
    ElMessage.success('状态已更新')
  } catch (error) {
    // 统一提示
  }
}

async function removeCurrent() {
  try {
    await ElMessageBox.confirm(`确定删除「${currentTask.value.title}」吗？`, '删除任务', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消'
    })
  } catch (error) {
    return
  }

  try {
    await deleteTask(currentTask.value.id)
    drawerVisible.value = false
    refetch()
    ElMessage.success('任务已删除')
  } catch (error) {
    // 统一提示
  }
}

onMounted(async () => {
  try {
    categories.value = (await listCategories()) || []
    visibleIds.value = categories.value.map((item) => item.id)
  } catch (error) {
    // 统一提示
  }

  // 支持 /assistant 结果卡片跳转：?date=YYYY-MM-DD 定位到当天
  const target = route.query.date
  if (target) {
    await nextTick()
    api()?.gotoDate(String(target))
  }
})
</script>

<style scoped>
.calendar-page {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 96px);
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px 12px;
  margin-bottom: 12px;
}

.toolbar-left,
.toolbar-right {
  display: flex;
  align-items: center;
  flex: 0 0 auto;
  gap: 12px;
  white-space: nowrap;
}

.range-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.legend {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 12px;
  margin-bottom: 10px;
  padding: 8px 12px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.legend-label {
  flex: 0 0 auto;
  font-size: 13px;
  color: #909399;
  white-space: nowrap;
}

.hint {
  margin-left: auto;
  font-size: 12px;
  color: #c0c4cc;
}

.dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 6px;
  vertical-align: middle;
}

.calendar-wrap {
  flex: 1;
  min-height: 0;
  padding: 12px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.detail-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.detail-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}

.detail-title {
  margin: 0;
  font-size: 17px;
  line-height: 1.4;
}

.ml8 {
  margin-left: 8px;
}

.detail-desc {
  margin-top: 16px;
}

.detail-actions {
  display: flex;
  gap: 8px;
  margin-top: 20px;
}

.pre {
  white-space: pre-wrap;
}
</style>

<style>
/* FullCalendar 样式微调，需全局作用 */
.fc .event-done {
  opacity: 0.55;
  text-decoration: line-through;
}

.fc .fc-event {
  cursor: pointer;
  font-size: 12px;
}

.fc .fc-daygrid-day-number {
  font-size: 12px;
  color: #606266;
}

.day-cell-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: nowrap;
  gap: 2px;
  padding: 1px 3px;
  white-space: nowrap;
}

.day-num {
  font-size: 12px;
  color: #606266;
  white-space: nowrap;
}

.day-count {
  flex: 0 0 auto;
  min-width: 15px;
  height: 15px;
  padding: 0 3px;
  border-radius: 8px;
  background: #409eff;
  color: #fff;
  font-size: 10px;
  line-height: 15px;
  text-align: center;
}

.ev-inner {
  display: flex;
  align-items: baseline;
  gap: 4px;
  overflow: hidden;
}

.ev-title {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.fc .fc-col-header-cell-cushion {
  font-size: 13px;
  color: #303133;
}
</style>
