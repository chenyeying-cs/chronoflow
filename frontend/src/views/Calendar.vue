<template>
  <div class="calendar-page">
    <div class="toolbar">
      <div class="toolbar-left">
        <el-button-group>
          <el-button @click="api()?.prev()">{{ prevLabel }}</el-button>
          <el-button @click="api()?.today()">今天</el-button>
          <el-button @click="api()?.next()">{{ nextLabel }}</el-button>
        </el-button-group>
        <span class="range-title">{{ rangeTitle }}</span>
      </div>

      <div class="toolbar-right">
        <el-radio-group v-model="viewType" size="small">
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
      <span class="legend-actions">
        <el-button link type="primary" size="small" @click="selectAllCategories">全选</el-button>
        <el-button link type="primary" size="small" @click="invertCategories">反选</el-button>
        <el-date-picker
          v-model="jumpDate"
          type="date"
          size="small"
          class="jump-picker"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          placeholder="跳转日期"
          @change="onJumpDate"
        />
        <el-button size="small" :icon="Download" title="导出 .ics 日历文件" @click="exportIcs">导出</el-button>
      </span>
      <span class="hint">点击空白时段可快速新建，拖拽任务块可调整时间</span>
    </div>

    <div class="calendar-wrap" :class="{ 'week-scroll': isMobile && viewType === 'timeGridWeek' }">
      <FullCalendar ref="calendarRef" :options="options">
        <template #dayHeaderContent="arg">
          <div class="day-head">
            <span class="dh-date">{{ arg.date.getMonth() + 1 }}/{{ arg.date.getDate() }}</span>
            <span class="dh-week">{{ weekNames[arg.date.getDay()] }}</span>
            <span v-if="isToday(arg.date)" class="dh-today">今天</span>
          </div>
        </template>
        <template #dayCellContent="arg">
          <div v-if="arg.view.type === 'dayGridMonth'" class="day-cell-head">
            <span class="day-num">{{ arg.dayNumberText }}</span>
            <span v-if="dayCounts[toDateKey(arg.date)]" class="day-count">
              {{ dayCounts[toDateKey(arg.date)] }}
            </span>
          </div>
        </template>
        <template #eventContent="arg">
          <div
            v-if="arg.view.type === 'dayGridMonth'"
            class="ev-month"
            :title="eventTooltip(arg.event.extendedProps.task)"
          >
            <div class="ev-month-title">{{ arg.event.title }}</div>
            <div class="ev-month-meta">{{ eventTimeText(arg.event.extendedProps.task) }}</div>
            <div class="ev-month-loc">{{ arg.event.extendedProps.task?.location || '未设地点' }}</div>
          </div>
          <div
            v-else
            class="ev-inner"
            :class="{
              'ev-short': isShortTask(arg.event.extendedProps.task),
              'ev-tiny': isTinyTask(arg.event.extendedProps.task)
            }"
            :title="eventTooltip(arg.event.extendedProps.task)"
          >
            <div class="ev-line ev-title">
              <span class="prio-dot" :style="{ background: priorityColor(arg.event.extendedProps.task?.priority) }"></span>
              <span class="ev-title-text">{{ arg.event.title }}</span>
              <el-icon v-if="arg.event.extendedProps.task?.status === '已完成'" class="ev-done-icon"><Check /></el-icon>
            </div>
            <div class="ev-line ev-location">{{ arg.event.extendedProps.task?.location || '未设地点' }}</div>
            <div class="ev-line ev-time">{{ eventTimeText(arg.event.extendedProps.task) }}</div>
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
          <el-descriptions-item label="地点">{{ currentTask.location || '无' }}</el-descriptions-item>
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
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Check, Download, Plus } from '@element-plus/icons-vue'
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
const prevLabel = computed(() => ({ timeGridDay: '上一天', timeGridWeek: '上一周', dayGridMonth: '上一月' }[viewType.value] || '上一周'))
const nextLabel = computed(() => ({ timeGridDay: '下一天', timeGridWeek: '下一周', dayGridMonth: '下一月' }[viewType.value] || '下一周'))
const categories = ref([])
const visibleIds = ref([])
const categoriesLoaded = ref(false)
const isMobile = ref(window.innerWidth < 768)
const jumpDate = ref('')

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

const weekNames = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']

function priorityColor(priority) {
  return { 高: '#f56c6c', 中: '#e6a23c', 低: '#67c23a' }[priority] || '#c0c4cc'
}

function isToday(date) {
  return toDateKey(date) === toDateKey(new Date())
}

/** 分类颜色映射，未分类用灰色 */
function colorOf(task) {
  return task?.category?.color || '#909399'
}

function parseHex(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec(hex || '')
  const n = m ? parseInt(m[1], 16) : 0x909399
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255]
}

function toHex(rgb) {
  return '#' + rgb.map((v) => Math.round(Math.min(255, Math.max(0, v))).toString(16).padStart(2, '0')).join('')
}

function mixRgb(from, to, ratio) {
  return from.map((v, i) => v + (to[i] - v) * ratio)
}

/** 保持分类原色相，衍生柔和浅底、细边框与深色文字，避免大面积高饱和色块 */
function softPalette(task) {
  const accent = colorOf(task)
  const rgb = parseHex(accent)
  return {
    accent,
    bg: toHex(mixRgb(rgb, [255, 255, 255], 0.86)),
    border: toHex(mixRgb(rgb, [255, 255, 255], 0.58)),
    text: toHex(mixRgb(rgb, [38, 45, 58], 0.55))
  }
}

function pad2(n) {
  return String(n).padStart(2, '0')
}

function timeOf(value) {
  const d = new Date(value)
  return `${pad2(d.getHours())}:${pad2(d.getMinutes())}`
}

/** 全天任务：00:00:00 起、23:59:59 或次日 00:00:00 止 */
function isAllDayTask(task) {
  if (!task) return false
  const start = String(task.start_time).replace('T', ' ')
  const end = String(task.end_time).replace('T', ' ')
  return start.endsWith('00:00:00') && (end.endsWith('23:59:59') || end.endsWith('00:00:00'))
}

/** FullCalendar 全天事件的 end 为排他日期，需要把 23:59:59 往后推一天 */
function allDayEndDate(task) {
  const d = new Date(String(task.end_time).replace('T', ' '))
  if (String(task.end_time).replace('T', ' ').endsWith('23:59:59')) {
    d.setDate(d.getDate() + 1)
  }
  return toDateKey(d)
}

/** 任务条第三行显示的时间区间 */
function eventTimeText(task) {
  if (!task) return ''
  if (isAllDayTask(task)) return '全天'
  return `${timeOf(task.start_time)}–${timeOf(task.end_time)}`
}

/** 窄列文字省略时，鼠标悬停可看完整信息 */
function eventTooltip(task) {
  if (!task) return ''
  return `${task.title}\n地点：${task.location || '未设地点'}\n时间：${eventTimeText(task)}`
}

/** 给每个任务条加左侧分类色条 */
function onEventDidMount(info) {
  const accent = info.event.extendedProps.accent
  if (accent) info.el.style.borderLeftColor = accent
}

/** 不足 90 分钟的任务条采用紧凑排版，保证三行都能放下 */
function isShortTask(task) {
  if (!task) return false
  return new Date(task.end_time) - new Date(task.start_time) < 90 * 60 * 1000
}

/** 不足 45 分钟的极短任务在手机上只显示标题与时间，避免被挤成折叠条 */
function isTinyTask(task) {
  if (!task) return false
  return new Date(task.end_time) - new Date(task.start_time) < 45 * 60 * 1000
}

function toEvent(task) {
  const palette = softPalette(task)
  const allDay = isAllDayTask(task)
  return {
    id: String(task.id),
    title: task.title,
    start: allDay ? toDateKey(new Date(task.start_time)) : task.start_time,
    end: allDay ? allDayEndDate(task) : task.end_time,
    allDay,
    backgroundColor: palette.bg,
    borderColor: palette.border,
    textColor: palette.text,
    classNames: task.status === '已完成' ? ['event-done'] : [],
    extendedProps: { task, accent: palette.accent }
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
    // 分类尚未加载完成时先不过滤，避免首屏把所有带分类的任务滤空
    const raw = data.items || []
    const items = categoriesLoaded.value
      ? raw.filter((t) => !t.category_id || visibleIds.value.includes(t.category_id))
      : raw
    buildDayCounts(items)
    successCallback(items.map(toEvent))
  } catch (error) {
    failureCallback(error)
  }
}

function refetch() {
  api()?.refetchEvents()
}

function selectAllCategories() {
  visibleIds.value = categories.value.map((item) => item.id)
  refetch()
}

function invertCategories() {
  const visible = new Set(visibleIds.value)
  visibleIds.value = categories.value.filter((item) => !visible.has(item.id)).map((item) => item.id)
  refetch()
}

function onJumpDate(value) {
  if (value) api()?.gotoDate(value)
}

function formatDateParts(date) {
  return { y: date.getFullYear(), m: date.getMonth() + 1, d: date.getDate() }
}

function onDatesSet(info) {
  const view = info.view
  if (view.type === 'dayGridMonth') {
    const cur = formatDateParts(view.currentStart)
    rangeTitle.value = `${cur.y}年${cur.m}月`
  } else {
    const start = formatDateParts(view.activeStart)
    const end = formatDateParts(new Date(view.activeEnd.getTime() - 1000))
    const showLeftYear = !isMobile.value || start.y !== end.y
    const left = `${showLeftYear ? `${start.y}年` : ''}${start.m}月${start.d}日`
    const right = `${end.y === start.y ? '' : `${end.y}年`}${end.m}月${end.d}日`
    const sameDay = start.y === end.y && start.m === end.m && start.d === end.d
    rangeTitle.value = sameDay ? left : `${left} – ${right}`
  }
  if (viewType.value !== view.type) viewType.value = view.type
}

/** 点击空白时段：日/周视图精确到时间，月视图跳转到当天日视图 */
function onDateClick(info) {
  if (info.view.type === 'dayGridMonth') {
    viewType.value = 'timeGridDay'
    api()?.gotoDate(info.date)
    return
  }
  if (info.allDay) {
    openCreate(info.date, info.date, true)
    return
  }
  openCreate(info.date, addMinutes(info.date, 60))
}

function onSelect(info) {
  openCreate(info.start, info.end, info.allDay)
  api()?.unselect()
}

function openCreate(start = null, end = null, allDay = false) {
  editingTask.value = null
  defaultRange.value = {
    start: start ? toLocalISO(start) : null,
    end: end ? toLocalISO(end) : null,
    allDay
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

/** 与目标时段已有任务重叠时先提醒，用户可取消 */
async function confirmConflict(taskId, start, end) {
  const events = api()?.getEvents() || []
  const startMs = new Date(start).getTime()
  const endMs = new Date(end).getTime()
  const hits = events.filter((ev) => {
    if (String(ev.id) === String(taskId)) return false
    const evStart = ev.start ? new Date(ev.start).getTime() : 0
    const evEnd = ev.end ? new Date(ev.end).getTime() : evStart + 24 * 3600 * 1000
    return evStart < endMs && evEnd > startMs
  })
  if (!hits.length) return true
  const names = hits.slice(0, 3).map((ev) => ev.title).join('、')
  try {
    await ElMessageBox.confirm(
      `该时段与「${names}」${hits.length > 3 ? ` 等 ${hits.length} 项任务` : ''}重叠，仍要保存吗？`,
      '时间冲突提醒',
      { type: 'warning', confirmButtonText: '仍然保存', cancelButtonText: '取消调整' }
    )
    return true
  } catch (error) {
    return false
  }
}

function rangePayload(info, task) {
  if (info.event.allDay) {
    const key = toDateKey(info.event.start)
    return {
      start: new Date(`${key}T00:00:00`),
      end: new Date(`${key}T23:59:59`),
      payload: { start_time: `${key}T00:00:00`, end_time: `${key}T23:59:59` }
    }
  }
  const start = info.event.start
  const end = info.event.end || new Date(start.getTime() + durationMs(task))
  return {
    start,
    end,
    payload: { start_time: toLocalISO(start), end_time: toLocalISO(end) }
  }
}

/** 拖拽改期：先查冲突并写库，失败回滚 */
async function onEventDrop(info) {
  const task = info.event.extendedProps.task
  const { start, end, payload } = rangePayload(info, task)
  if (!(await confirmConflict(task.id, start, end))) {
    info.revert()
    return
  }
  try {
    await updateTask(task.id, payload)
    ElMessage.success('时间已调整')
  } catch (error) {
    info.revert()
  }
}

async function onEventResize(info) {
  const task = info.event.extendedProps.task
  const { start, end, payload } = rangePayload(info, task)
  if (!(await confirmConflict(task.id, start, end))) {
    info.revert()
    return
  }
  try {
    await updateTask(task.id, payload)
    ElMessage.success('时长已调整')
  } catch (error) {
    info.revert()
  }
}

function icsEscape(text) {
  return String(text || '')
    .replace(/\\/g, '\\\\')
    .replace(/\r?\n/g, '\\n')
    .replace(/,/g, '\\,')
    .replace(/;/g, '\\;')
}

function icsStamp(date) {
  return `${date.getFullYear()}${pad2(date.getMonth() + 1)}${pad2(date.getDate())}T${pad2(
    date.getHours()
  )}${pad2(date.getMinutes())}${pad2(date.getSeconds())}`
}

/** 导出当前视图范围内的任务为 .ics 日历文件 */
async function exportIcs() {
  const view = api()?.getView()
  const fallbackStart = new Date()
  fallbackStart.setDate(fallbackStart.getDate() - 30)
  const fallbackEnd = new Date()
  fallbackEnd.setDate(fallbackEnd.getDate() + 30)
  const start = view?.activeStart || fallbackStart
  const end = view?.activeEnd || fallbackEnd
  try {
    const data = await listTasks({
      start: toLocalISO(start),
      end: toLocalISO(new Date(end.getTime() - 1000)),
      size: 500,
      sort_by: 'start_time',
      order: 'asc'
    })
    const items = (data.items || []).filter(
      (t) => !t.category_id || visibleIds.value.includes(t.category_id)
    )
    if (!items.length) {
      ElMessage.warning('当前视图范围内没有可导出的任务')
      return
    }
    const stamp = icsStamp(new Date()) + 'Z'
    const lines = [
      'BEGIN:VCALENDAR',
      'VERSION:2.0',
      'PRODID:-//Schedule System//ZH',
      'CALSCALE:GREGORIAN',
      'METHOD:PUBLISH'
    ]
    items.forEach((task) => {
      lines.push('BEGIN:VEVENT', `UID:task-${task.id}@schedule-system`, `DTSTAMP:${stamp}`)
      if (isAllDayTask(task)) {
        lines.push(`DTSTART;VALUE=DATE:${toDateKey(new Date(task.start_time)).replace(/-/g, '')}`)
        lines.push(`DTEND;VALUE=DATE:${allDayEndDate(task).replace(/-/g, '')}`)
      } else {
        lines.push(`DTSTART:${icsStamp(new Date(task.start_time))}`)
        lines.push(`DTEND:${icsStamp(new Date(task.end_time))}`)
      }
      lines.push(`SUMMARY:${icsEscape(task.title)}`)
      if (task.location) lines.push(`LOCATION:${icsEscape(task.location)}`)
      if (task.description) lines.push(`DESCRIPTION:${icsEscape(task.description)}`)
      lines.push('END:VEVENT')
    })
    lines.push('END:VCALENDAR')
    const blob = new Blob([lines.join('\r\n')], { type: 'text/calendar;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `日程-${toDateKey(start)}_${toDateKey(end)}.ics`
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
    ElMessage.success(`已导出 ${items.length} 条任务`)
  } catch (error) {
    // 统一异常提示
  }
}

const options = computed(() => ({
  plugins: [dayGridPlugin, timeGridPlugin, interactionPlugin],
  initialView: viewType.value,
  locale: zhCnLocale,
  headerToolbar: false,
  height: '100%',
  expandRows: false,
  nowIndicator: true,
  allDaySlot: true,
  slotEventOverlap: false,
  eventDidMount: onEventDidMount,
  slotMinTime: isMobile.value ? '07:00:00' : '06:00:00',
  slotMaxTime: isMobile.value ? '22:00:00' : '23:00:00',
  slotLabelFormat: { hour: '2-digit', minute: '2-digit', hour12: false },
  eventTimeFormat: { hour: '2-digit', minute: '2-digit', hour12: false },
  dayMaxEvents: isMobile.value ? 2 : 3,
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
}))

watch(viewType, (value) => {
  const instance = api()
  if (instance && instance.view.type !== value) instance.changeView(value)
})

function statusType(status) {
  return { 待办: 'info', 进行中: 'warning', 已完成: 'success' }[status] || 'info'
}

function priorityType(priority) {
  return { 高: 'danger', 中: 'warning', 低: 'success' }[priority] || 'info'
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

function onResize() {
  isMobile.value = window.innerWidth < 768
}

onMounted(async () => {
  window.addEventListener('resize', onResize)
  try {
    categories.value = (await listCategories()) || []
    visibleIds.value = categories.value.map((item) => item.id)
  } catch (error) {
    // 统一提示
  }
  categoriesLoaded.value = true
  refetch()

  // 手机窄屏默认展示日视图，避免周视图七列挤在一起
  if (isMobile.value) {
    viewType.value = 'timeGridDay'
    await nextTick()
    api()?.changeView('timeGridDay')
  }

  // 支持 /assistant 结果卡片跳转：?date=YYYY-MM-DD 定位到当天
  const target = route.query.date
  if (target) {
    await nextTick()
    api()?.gotoDate(String(target))
  }
})

onUnmounted(() => {
  window.removeEventListener('resize', onResize)
})
</script>

<style scoped>
.calendar-page {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 88px);
}

.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: nowrap;
  gap: 10px;
  margin-bottom: 10px;
}

.toolbar-left {
  display: flex;
  align-items: center;
  flex: 1 1 auto;
  min-width: 0;
  gap: 8px;
  white-space: nowrap;
}

.toolbar-left :deep(.el-button-group) {
  flex: 0 0 auto;
}

.toolbar-right {
  display: flex;
  align-items: center;
  flex: 0 0 auto;
  gap: 6px;
  white-space: nowrap;
}

.range-title {
  flex: 1 1 auto;
  min-width: 60px;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.legend {
  display: flex;
  align-items: center;
  flex-wrap: nowrap;
  gap: 8px 12px;
  margin-bottom: 10px;
  padding: 8px 12px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.legend :deep(.el-checkbox-group) {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px 10px;
  min-width: 0;
}

.legend-actions :deep(.jump-picker) {
  width: 116px;
}

@media (max-width: 1280px) {
  .legend .hint {
    display: none;
  }
}

@media (max-width: 767px) {
  .toolbar {
    flex-wrap: wrap;
  }

  .toolbar-left,
  .toolbar-right {
    flex: 1 1 100%;
    justify-content: space-between;
  }

  .range-title {
    font-size: 13px;
  }

  .legend {
    flex-wrap: wrap;
  }

  .legend-actions {
    margin-left: auto;
  }

  .day-head {
    gap: 1px;
  }

  .dh-date {
    font-size: 10px;
  }

  .dh-week,
  .dh-today {
    display: none;
  }

  .calendar-wrap.week-scroll {
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
  }

  .calendar-wrap.week-scroll :deep(.fc) {
    min-width: 840px;
  }

  .ev-tiny .ev-location,
  .ev-month-loc {
    display: none;
  }

  .fc .fc-timegrid-slot {
    height: 38px;
  }
}

.legend-label {
  flex: 0 0 auto;
  font-size: 13px;
  color: #909399;
  white-space: nowrap;
}

.legend-actions {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex: 0 0 auto;
}

.hint {
  margin-left: auto;
  flex: 0 0 auto;
  font-size: 12px;
  color: #909399;
  white-space: nowrap;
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
}

.fc .event-done .ev-title {
  text-decoration: line-through;
}

.fc .fc-event {
  cursor: pointer;
  font-size: 12px;
  border-radius: 5px;
  border: 1px solid transparent;
  border-left: 3px solid #c0c4cc;
  box-shadow: none;
  padding: 2px 5px;
  overflow: hidden;
}

.fc .fc-event:hover {
  filter: brightness(0.97);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.1);
}

/* 今日列用极浅蓝底，避免与黄色分类色块冲突 */
.fc .fc-day-today {
  background: #f4f8ff !important;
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
  flex-direction: column;
  gap: 1px;
  height: 100%;
  overflow: hidden;
  line-height: 1.25;
  padding: 1px 0;
}

.ev-line {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
}

.ev-title {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  font-weight: 600;
}

.ev-title-text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
}

.prio-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  flex: 0 0 auto;
}

.ev-done-icon {
  margin-left: auto;
  flex: 0 0 auto;
  font-size: 11px;
  opacity: 0.8;
}

.ev-location {
  font-size: 10.5px;
  opacity: 0.9;
}

.ev-time {
  font-size: 10px;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.2px;
  opacity: 0.85;
}

.ev-short {
  gap: 0;
  padding: 0;
  line-height: 1.15;
}

.ev-short .ev-title,
.ev-short .ev-location,
.ev-short .ev-time {
  font-size: 10px;
}

.ev-month {
  display: flex;
  flex-direction: column;
  gap: 1px;
  overflow: hidden;
  font-size: 11px;
  line-height: 1.35;
}

.ev-month-title,
.ev-month-meta,
.ev-month-loc {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ev-month-title {
  font-weight: 600;
}

.ev-month-meta,
.ev-month-loc {
  opacity: 0.85;
  font-size: 10px;
}

.day-head {
  display: flex;
  align-items: baseline;
  justify-content: center;
  gap: 3px;
  white-space: nowrap;
}

.dh-date {
  font-size: 12px;
  font-weight: 600;
  color: #303133;
}

.dh-week {
  font-size: 11px;
  color: #909399;
}

.dh-today {
  padding: 0 4px;
  border-radius: 8px;
  background: #409eff;
  color: #fff;
  font-size: 10px;
  line-height: 15px;
}

.fc .fc-col-header-cell-cushion {
  padding: 6px 2px;
  font-size: 12px;
  color: #303133;
}

/* 固定时间格行高，让任务条有三行内容的舒展空间，超出部分在日历内滚动 */
.fc .fc-timegrid-slot {
  height: 30px;
}

.fc .fc-scroller {
  scrollbar-width: thin;
}

/* 表头与全天行本身不滚动，隐藏其空滚动条，只保留时段区域一条滚动条 */
.fc .fc-scroller-harness:not(.fc-scroller-harness-liquid) .fc-scroller {
  overflow: hidden !important;
}
</style>
