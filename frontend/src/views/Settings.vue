<template>
  <div v-loading="loading" class="settings-page">
    <el-card shadow="never" class="block">
      <template #header><span>账号信息</span></template>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="用户名">{{ userStore.user?.username || '—' }}</el-descriptions-item>
        <el-descriptions-item label="显示名称">{{ userStore.displayName }}</el-descriptions-item>
        <el-descriptions-item label="登录状态">
          <el-tag type="success" size="small" effect="plain">已登录</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="令牌有效期">{{ tokenDays }} 天</el-descriptions-item>
      </el-descriptions>
      <div class="actions">
        <el-button type="danger" plain @click="logout">退出登录</el-button>
      </div>
    </el-card>

    <el-card shadow="never" class="block">
      <template #header><span>智能助手状态</span></template>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="大模型">
          <el-tag :type="agentStatus?.llm_ready ? 'success' : 'warning'" size="small" effect="plain">
            {{ agentStatus?.llm_ready ? '已就绪' : '未配置密钥' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="模型">{{ agentStatus?.model || '—' }}</el-descriptions-item>
        <el-descriptions-item label="接口地址" :span="2">{{ agentStatus?.base_url || '—' }}</el-descriptions-item>
      </el-descriptions>
      <p class="tip">
        如需启用智能问答与文本提取，请在 <code>backend/.env</code> 中填写 <code>LLM_API_KEY</code>，保存后重启后端。
      </p>
    </el-card>

    <el-card shadow="never" class="block">
      <template #header><span>数据导出</span></template>
      <p class="tip">把全部任务导出为文件，便于备份或导入其他日历应用。</p>
      <div class="actions">
        <el-button :icon="Download" @click="exportCsv">导出全部任务 CSV</el-button>
        <el-button :icon="Calendar" @click="exportIcs">导出全部日程 .ics</el-button>
      </div>
    </el-card>

    <el-card shadow="never" class="block">
      <template #header><span>分类快捷操作</span></template>
      <p class="tip">恢复系统默认的五个分类顺序：工作、学习、考试、个人、其他（需要这五个分类都存在）。</p>
      <div class="actions">
        <el-button :icon="Refresh" @click="resetCategoryOrder">恢复默认分类顺序</el-button>
      </div>
    </el-card>

    <el-card shadow="never" class="block">
      <template #header><span>关于</span></template>
      <p class="tip">智能日程管理系统 · FastAPI + SQLAlchemy + Vue 3 + Element Plus + LangChain</p>
    </el-card>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Calendar, Download, Refresh } from '@element-plus/icons-vue'
import { getAgentStatus } from '@/api/agent'
import { listCategories, reorderCategories } from '@/api/category'
import { listTasks } from '@/api/task'
import { formatDateTime, toLocalISO } from '@/utils/datetime'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const loading = ref(false)
const agentStatus = ref(null)

const tokenDays = computed(() => {
  const token = localStorage.getItem('token')
  if (!token) return '—'
  try {
    const payload = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')))
    if (!payload.exp) return '—'
    return Math.max(0, Math.round((payload.exp * 1000 - Date.now()) / (24 * 3600 * 1000)))
  } catch (error) {
    return '—'
  }
})

function csvCell(value) {
  const text = value == null ? '' : String(value)
  return `"${text.replace(/"/g, '""')}"`
}

function downloadFile(content, filename, type) {
  const blob = new Blob([content], { type })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

function pad2(n) {
  return String(n).padStart(2, '0')
}

function keyOf(date) {
  return `${date.getFullYear()}-${pad2(date.getMonth() + 1)}-${pad2(date.getDate())}`
}

function icsStamp(date) {
  return `${date.getFullYear()}${pad2(date.getMonth() + 1)}${pad2(date.getDate())}T${pad2(
    date.getHours()
  )}${pad2(date.getMinutes())}${pad2(date.getSeconds())}`
}

function icsEscape(text) {
  return String(text || '')
    .replace(/\\/g, '\\\\')
    .replace(/\r?\n/g, '\\n')
    .replace(/,/g, '\\,')
    .replace(/;/g, '\\;')
}

function isAllDay(task) {
  const s = String(task.start_time).replace('T', ' ')
  const e = String(task.end_time).replace('T', ' ')
  return s.endsWith('00:00:00') && (e.endsWith('23:59:59') || e.endsWith('00:00:00'))
}

async function exportCsv() {
  try {
    const data = await listTasks({ size: 500, sort_by: 'start_time', order: 'asc' })
    const items = data.items || []
    if (!items.length) {
      ElMessage.warning('暂无任务可导出')
      return
    }
    const lines = [
      ['标题', '分类', '地点', '开始时间', '结束时间', '优先级', '状态', '描述', '备注']
        .map(csvCell)
        .join(',')
    ]
    items.forEach((t) => {
      lines.push(
        [
          t.title,
          t.category?.name || '未分类',
          t.location,
          formatDateTime(t.start_time),
          formatDateTime(t.end_time),
          t.priority,
          t.status,
          t.description,
          t.remark
        ]
          .map(csvCell)
          .join(',')
      )
    })
    downloadFile('\uFEFF' + lines.join('\r\n'), `任务备份-${toLocalISO(new Date()).slice(0, 10)}.csv`, 'text/csv;charset=utf-8')
    ElMessage.success(`已导出 ${items.length} 条任务`)
  } catch (error) {
    // 统一异常提示
  }
}

async function exportIcs() {
  try {
    const data = await listTasks({ size: 500, sort_by: 'start_time', order: 'asc' })
    const items = data.items || []
    if (!items.length) {
      ElMessage.warning('暂无任务可导出')
      return
    }
    const stamp = icsStamp(new Date()) + 'Z'
    const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Schedule System//ZH', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH']
    items.forEach((t) => {
      lines.push('BEGIN:VEVENT', `UID:task-${t.id}@schedule-system`, `DTSTAMP:${stamp}`)
      if (isAllDay(t)) {
        const end = new Date(String(t.end_time).replace('T', ' '))
        if (String(t.end_time).replace('T', ' ').endsWith('23:59:59')) end.setDate(end.getDate() + 1)
        lines.push(`DTSTART;VALUE=DATE:${keyOf(new Date(t.start_time)).replace(/-/g, '')}`)
        lines.push(`DTEND;VALUE=DATE:${keyOf(end).replace(/-/g, '')}`)
      } else {
        lines.push(`DTSTART:${icsStamp(new Date(t.start_time))}`)
        lines.push(`DTEND:${icsStamp(new Date(t.end_time))}`)
      }
      lines.push(`SUMMARY:${icsEscape(t.title)}`)
      if (t.location) lines.push(`LOCATION:${icsEscape(t.location)}`)
      if (t.description) lines.push(`DESCRIPTION:${icsEscape(t.description)}`)
      lines.push('END:VEVENT')
    })
    lines.push('END:VCALENDAR')
    downloadFile(lines.join('\r\n'), `日程备份-${toLocalISO(new Date()).slice(0, 10)}.ics`, 'text/calendar;charset=utf-8')
    ElMessage.success(`已导出 ${items.length} 条日程`)
  } catch (error) {
    // 统一异常提示
  }
}

async function resetCategoryOrder() {
  const names = ['工作', '学习', '考试', '个人', '其他']
  try {
    const cats = (await listCategories()) || []
    const ids = []
    for (const name of names) {
      const found = cats.find((item) => item.name === name)
      if (!found) {
        ElMessage.warning(`缺少默认分类「${name}」，无法恢复默认顺序`)
        return
      }
      ids.push(found.id)
    }
    await ElMessageBox.confirm('将按「工作、学习、考试、个人、其他」重排分类，其他自定义分类排在后面，继续？', '恢复默认分类顺序', {
      type: 'warning',
      confirmButtonText: '恢复',
      cancelButtonText: '取消'
    })
    await reorderCategories([...ids, ...cats.filter((c) => !ids.includes(c.id)).map((c) => c.id)])
    ElMessage.success('已恢复默认分类顺序')
  } catch (error) {
    // 用户取消或统一异常提示
  }
}

function logout() {
  userStore.logout()
  ElMessage.success('已退出登录')
  router.push('/login')
}

onMounted(async () => {
  try {
    agentStatus.value = await getAgentStatus()
  } catch (error) {
    // 统一异常提示
  }
})
</script>

<style scoped>
.settings-page {
  max-width: 900px;
}

.block {
  margin-bottom: 16px;
}

.actions {
  margin-top: 12px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.tip {
  margin: 10px 0 0;
  font-size: 12px;
  color: #909399;
  line-height: 1.6;
}

code {
  padding: 1px 4px;
  background: #f5f7fa;
  border-radius: 3px;
  color: #606266;
}
</style>
