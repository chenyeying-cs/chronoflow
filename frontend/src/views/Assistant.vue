<template>
  <div class="assistant-page">
    <el-alert
      v-if="status && !status.llm_ready"
      type="warning"
      show-icon
      :closable="false"
      title="尚未配置大模型密钥"
      description="请在 backend/.env 的 LLM_API_KEY 填入 DeepSeek 平台申请的 Key，保存后重启后端。配置好之前问答与抽取都不可用。"
      class="mb12"
    />

    <el-tabs v-model="activeTab" class="tabs">
      <!-- ================= 智能问答 ================= -->
      <el-tab-pane label="智能问答" name="chat">
        <div class="chat-wrap">
          <div class="chat-bar">
            <el-input
              v-model="historySearch"
              placeholder="搜索对话内容或任务标题"
              clearable
              :prefix-icon="Search"
              class="history-search"
              size="small"
            />
            <el-button text :icon="Delete" size="small" @click="clearHistory">清空历史</el-button>
          </div>

          <div ref="chatBox" class="chat-box">
            <div v-if="!messages.length && !historySearch" class="empty-chat">
              <p class="empty-title">用一句话问你的日程</p>
            </div>

            <div v-if="!groupedMessages.length && historySearch" class="empty-chat">
              <p class="empty-title">没有匹配的对话记录</p>
            </div>

            <div v-for="group in groupedMessages" :key="group.date" class="msg-group">
              <div class="date-divider">{{ group.date }}</div>
              <div
                v-for="(msg, index) in group.items"
                :key="`${group.date}-${index}`"
                :class="['msg', msg.role === 'user' ? 'msg-user' : 'msg-bot']"
              >
                <div class="bubble">
                  <div class="bubble-text">
                    {{ msg.content || (msg.streaming ? stageText || '正在思考并查询数据…' : '') }}
                  </div>

                  <div v-if="msg.tasks && msg.tasks.length" class="task-cards">
                    <div
                      v-for="task in msg.tasks"
                      :key="`t-${task.id}`"
                      class="task-card"
                      @click="jumpToTask(task)"
                    >
                      <span class="card-dot" :style="{ background: task.category_color }"></span>
                      <div class="card-main">
                        <div class="card-title">{{ task.title }}</div>
                        <div class="card-meta">{{ task.start_time }} · {{ task.category }} · {{ task.priority }}优先级</div>
                      </div>
                      <el-tag size="small" :type="statusType(task.status)" effect="plain">{{ task.status }}</el-tag>
                    </div>
                  </div>

                  <div v-if="msg.created && msg.created.length" class="task-cards">
                    <div v-for="task in msg.created" :key="`c-${task.id}`" class="task-card created-card">
                      <el-tag size="small" type="success" effect="dark">已创建</el-tag>
                      <div class="card-main">
                        <div class="card-title">{{ task.title }}</div>
                        <div class="card-meta">{{ task.start_time }} · {{ task.category }} · {{ task.priority }}优先级</div>
                      </div>
                      <el-button link type="primary" size="small" @click.stop="openEditCreated(task)">编辑</el-button>
                      <el-button link size="small" @click.stop="jumpToTask(task)">定位</el-button>
                    </div>
                  </div>

                  <div v-if="msg.tools && msg.tools.length" class="tool-line">
                    调用工具：{{ msg.tools.join('、') }}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div class="composer">
            <div class="quick-chips">
              <el-tag
                v-for="item in suggestions"
                :key="item"
                class="chip"
                effect="plain"
                @click="fillInput(item)"
              >
                {{ item }}
              </el-tag>
            </div>
            <el-input
              v-model="input"
              type="textarea"
              :rows="2"
              resize="none"
              maxlength="500"
              placeholder="例如：下周有哪些学习任务？未完成的高优先级工作有哪些？"
              @keydown.enter.exact.prevent="send"
            />
            <div class="composer-actions">
              <el-button type="primary" :loading="loading" :icon="Promotion" @click="send">发送</el-button>
            </div>
          </div>
        </div>
      </el-tab-pane>

      <!-- ================= 文本提取 ================= -->
      <el-tab-pane label="文本提取" name="extract">
        <div class="extract-wrap">
          <div class="extract-input">
            <el-input
              v-model="rawText"
              type="textarea"
              :rows="6"
              maxlength="2000"
              show-word-limit
              placeholder="粘贴会议纪要、群聊记录、通知或邮件内容，点「智能提取」自动拆成任务"
            />
            <div class="extract-actions">
              <el-button text @click="fillSample">填入示例</el-button>
              <el-button type="primary" :loading="extracting" :icon="MagicStick" @click="doExtract">
                智能提取
              </el-button>
            </div>
          </div>

          <div v-if="extracted.length" class="extract-result">
            <div class="result-head">
              <span class="result-title">
                提取到 {{ extracted.length }} 条任务，确认后批量添加
                <span v-if="duplicateCount" class="duplicate-summary">（{{ duplicateCount }} 条可能与已有任务重复）</span>
              </span>
              <div>
                <el-button size="small" @click="selectAll">全选</el-button>
                <el-button size="small" type="primary" :loading="saving" @click="saveAll">
                  一键添加到系统
                </el-button>
              </div>
            </div>

            <div v-for="(item, index) in extracted" :key="index" class="extract-item">
              <el-checkbox v-model="item.checked" class="item-check" />
              <div class="item-body">
                <div class="item-title-row">
                  <el-input v-model="item.title" size="small" class="item-title" placeholder="任务标题" />
                  <el-tag v-if="item.duplicate" size="small" type="warning" effect="plain">
                    可能与已有任务重复
                  </el-tag>
                </div>
                <div class="item-row">
                  <el-date-picker
                    v-model="item.start_time"
                    type="datetime"
                    size="small"
                    format="YYYY-MM-DD HH:mm"
                    value-format="YYYY-MM-DD HH:mm:ss"
                    placeholder="开始"
                    class="time-picker"
                  />
                  <el-date-picker
                    v-model="item.end_time"
                    type="datetime"
                    size="small"
                    format="YYYY-MM-DD HH:mm"
                    value-format="YYYY-MM-DD HH:mm:ss"
                    placeholder="结束"
                    class="time-picker"
                  />
                </div>
                <div class="item-row">
                  <el-select v-model="item.category_id" size="small" placeholder="分类" class="cat-select" clearable>
                    <el-option v-for="cat in categories" :key="cat.id" :label="cat.name" :value="cat.id" />
                  </el-select>
                  <el-select v-model="item.priority" size="small" class="prio-select">
                    <el-option label="高" value="高" />
                    <el-option label="中" value="中" />
                    <el-option label="低" value="低" />
                  </el-select>
                  <el-input v-model="item.location" size="small" placeholder="地点（可选）" class="loc-input" />
                  <el-input v-model="item.description" size="small" placeholder="描述（可选）" class="desc-input" />
                </div>
              </div>
              <el-button text type="danger" size="small" @click="removeItem(index)">移除</el-button>
            </div>
          </div>

          <el-empty v-else-if="extractedDone" description="没有抽取到任务，试试换个描述更明确的文本" />
        </div>
      </el-tab-pane>
    </el-tabs>

    <TaskFormDialog
      v-model="editDialogVisible"
      :task="editTask"
      :categories="categories"
      @saved="onTaskEdited"
    />
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, MagicStick, Promotion, Search } from '@element-plus/icons-vue'

import TaskFormDialog from '@/components/TaskFormDialog.vue'
import {
  chatWithAgentStream,
  clearChatHistory,
  extractTasks,
  getAgentStatus,
  getChatHistory,
  saveExtractedTasks
} from '@/api/agent'
import { listCategories } from '@/api/category'
import { listTasks } from '@/api/task'
import { toLocalISO } from '@/utils/datetime'

const router = useRouter()

const activeTab = ref('chat')
const status = ref(null)
const categories = ref([])

// ===== 问答 =====
const messages = ref([])
const input = ref('')
const loading = ref(false)
const stageText = ref('')
const historySearch = ref('')
const chatBox = ref(null)
const editDialogVisible = ref(false)
const editTask = ref(null)

const suggestions = [
  '本周有哪些任务？',
  '未完成的高优先级工作有哪些？',
  '今天有几点有课？',
  '上周完成了多少工作任务？'
]

function fillInput(text) {
  input.value = text
}

function statusType(value) {
  return { 待办: 'info', 进行中: 'warning', 已完成: 'success' }[value] || 'info'
}

function scrollToBottom() {
  nextTick(() => {
    const box = chatBox.value
    if (box) box.scrollTop = box.scrollHeight
  })
}

function dateLabel(iso) {
  if (!iso) return '历史对话'
  const date = new Date(String(iso).replace('T', ' '))
  if (Number.isNaN(date.getTime())) return '历史对话'
  const today = new Date()
  const yesterday = new Date(today.getFullYear(), today.getMonth(), today.getDate() - 1)
  const key = (d) => `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`
  if (key(date) === key(today)) return '今天'
  if (key(date) === key(yesterday)) return '昨天'
  const week = '日一二三四五六'[date.getDay()]
  return `${date.getMonth() + 1}月${date.getDate()}日 周${week}`
}

const groupedMessages = computed(() => {
  const keyword = historySearch.value.trim().toLowerCase()
  const filtered = keyword
    ? messages.value.filter((msg) => {
        const inContent = (msg.content || '').toLowerCase().includes(keyword)
        const inTasks = [...(msg.tasks || []), ...(msg.created || [])].some((task) =>
          (task.title || '').toLowerCase().includes(keyword)
        )
        return inContent || inTasks
      })
    : messages.value
  const groups = []
  filtered.forEach((msg) => {
    const label = dateLabel(msg.created_at)
    let group = groups.find((item) => item.date === label)
    if (!group) {
      group = { date: label, items: [] }
      groups.push(group)
    }
    group.items.push(msg)
  })
  return groups
})

async function send() {
  const text = input.value.trim()
  if (!text || loading.value) return
  messages.value.push({ role: 'user', content: text, created_at: toLocalISO(new Date()) })
  input.value = ''
  loading.value = true
  stageText.value = '正在理解问题…'
  const bot = {
    role: 'assistant',
    content: '',
    tasks: [],
    created: [],
    tools: [],
    created_at: toLocalISO(new Date()),
    streaming: true
  }
  messages.value.push(bot)
  scrollToBottom()
  try {
    const data = await chatWithAgentStream(text, {
      onStage: (label) => {
        stageText.value = label
        bot.content = ''
        scrollToBottom()
      },
      onDelta: (chunk) => {
        bot.content += chunk
        stageText.value = ''
        scrollToBottom()
      }
    })
    bot.content = data?.answer || bot.content || '抱歉，我暂时没能整理出答案，请换个说法再试一次。'
    bot.tasks = data?.tasks || []
    bot.created = data?.created_tasks || []
    bot.tools = data?.tool_calls || []
  } catch (error) {
    bot.content = '这次没能拿到结果：' + (error?.message || '未知错误')
  } finally {
    bot.streaming = false
    stageText.value = ''
    loading.value = false
    scrollToBottom()
  }
}

function normalizeTaskTime(value) {
  if (!value) return ''
  const text = String(value).replace(' ', 'T')
  return text.length === 16 ? `${text}:00` : text
}

function openEditCreated(task) {
  editTask.value = {
    id: task.id,
    title: task.title,
    description: task.description || '',
    location: task.location || '',
    start_time: normalizeTaskTime(task.start_time),
    end_time: normalizeTaskTime(task.end_time),
    category_id: matchCategory(task.category),
    priority: task.priority || '中',
    status: task.status || '待办'
  }
  editDialogVisible.value = true
}

async function onTaskEdited() {
  ElMessage.success('任务已更新')
}

function jumpToTask(task) {
  const date = (task.start_time || '').slice(0, 10)
  router.push({ path: '/calendar', query: date ? { date } : {} })
}

async function clearHistory() {
  try {
    await ElMessageBox.confirm('清空后多轮对话上下文会丢失，确定继续？', '清空对话历史', {
      type: 'warning',
      confirmButtonText: '清空',
      cancelButtonText: '取消'
    })
  } catch (error) {
    return
  }
  try {
    await clearChatHistory()
    messages.value = []
    ElMessage.success('已清空')
  } catch (error) {
    // 统一异常提示
  }
}

// ===== 文本提取 =====
const rawText = ref('')
const extracting = ref(false)
const extractedDone = ref(false)
const saving = ref(false)
const extracted = ref([])
const duplicateCount = computed(() => extracted.value.filter((item) => item.duplicate).length)

const sampleText =
  '下周二上午9点和产品部开需求评审会，周三下班前提交原型设计稿，周六下午带孩子去科技馆，记得提前订票。'

function fillSample() {
  rawText.value = sampleText
}

async function doExtract() {
  if (!rawText.value.trim()) {
    ElMessage.warning('请先粘贴一段文本')
    return
  }
  extracting.value = true
  extractedDone.value = false
  try {
    const [data, existing] = await Promise.all([
      extractTasks(rawText.value.trim()),
      listTasks({ size: 500 }).catch(() => ({ items: [] }))
    ])
    const existingTasks = existing?.items || []
    extracted.value = (data.tasks || []).map((item) => {
      const title = (item.title || '').trim().toLowerCase()
      const day = (item.start_time || '').slice(0, 10)
      const duplicate = Boolean(
        title &&
          existingTasks.some(
            (task) =>
              (task.title || '').trim().toLowerCase() === title &&
              (task.start_time || '').slice(0, 10) === day
          )
      )
      return {
        ...item,
        checked: true,
        duplicate,
        category_id: item.category_id ?? matchCategory(item.category)
      }
    })
    extractedDone.value = true
    if (!extracted.value.length) {
      ElMessage.info('这段文本里没有识别到明确任务')
    }
  } catch (error) {
    // 统一异常提示
  } finally {
    extracting.value = false
  }
}

function matchCategory(name) {
  const hit = categories.value.find((item) => item.name === name)
  return hit ? hit.id : null
}

function selectAll() {
  const allChecked = extracted.value.every((item) => item.checked)
  extracted.value.forEach((item) => {
    item.checked = !allChecked
  })
}

function removeItem(index) {
  extracted.value.splice(index, 1)
}

async function saveAll() {
  const picked = extracted.value.filter((item) => item.checked)
  if (!picked.length) {
    ElMessage.warning('请先勾选要添加的任务')
    return
  }
  const payload = picked.map((item) => ({
    title: item.title,
    start_time: item.start_time,
    end_time: item.end_time,
    category: item.category,
    category_id: item.category_id,
    priority: item.priority || '中',
    location: item.location || null,
    description: item.description || null
  }))
  saving.value = true
  try {
    const data = await saveExtractedTasks(payload)
    ElMessage.success(`已添加 ${data.created} 条任务，可去日历或列表查看`)
    extracted.value = extracted.value.filter((item) => !item.checked)
  } catch (error) {
    // 统一异常提示
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    status.value = await getAgentStatus()
  } catch (error) {
    // 统一异常提示
  }
  try {
    categories.value = (await listCategories()) || []
  } catch (error) {
    // 统一异常提示
  }
  try {
    const data = await getChatHistory(50)
    messages.value = (data.items || []).map((item) => {
      const allTasks = item.tasks || []
      return {
        role: item.role,
        content: item.content,
        tasks: allTasks.filter((task) => !task.created),
        created: allTasks.filter((task) => task.created),
        tools: item.tool_calls || [],
        created_at: item.created_at
      }
    })
    scrollToBottom()
  } catch (error) {
    // 统一异常提示
  }
})
</script>

<style scoped>
.assistant-page {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 96px);
}

.mb12 {
  margin-bottom: 12px;
}

.tabs {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.chat-wrap {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 210px);
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
}

.chat-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-bottom: 1px solid #ebeef5;
}

.history-search {
  width: 240px;
}

.chat-bar :deep(.el-button) {
  margin-left: auto;
}

.chat-box {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

.empty-chat {
  padding: 24px 8px;
  text-align: center;
}

.empty-title {
  color: #909399;
  margin-bottom: 16px;
}

.date-divider {
  text-align: center;
  font-size: 11px;
  color: #a8abb2;
  margin: 4px 0 14px;
}

.msg {
  display: flex;
  margin-bottom: 14px;
}

.msg-user {
  justify-content: flex-end;
}

.bubble {
  max-width: 82%;
  padding: 10px 14px;
  border-radius: 10px;
  background: #f4f4f5;
  font-size: 14px;
  line-height: 1.65;
  color: #303133;
}

.msg-user .bubble {
  background: #409eff;
  color: #fff;
}

.bubble-text {
  white-space: pre-wrap;
  word-break: break-word;
}

.task-cards {
  margin-top: 10px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.task-card {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  cursor: pointer;
  transition: border-color 0.2s;
}

.task-card:hover {
  border-color: #409eff;
}

.created-card {
  cursor: default;
  border-color: #d9f0e1;
}

.card-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex: 0 0 auto;
}

.card-main {
  flex: 1;
  min-width: 0;
}

.card-title {
  font-size: 13px;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-meta {
  font-size: 12px;
  color: #909399;
}

.tool-line {
  margin-top: 8px;
  font-size: 12px;
  color: #a8abb2;
}

.composer {
  border-top: 1px solid #ebeef5;
  padding: 10px 12px;
}

.quick-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 8px;
}

.chip {
  cursor: pointer;
  background: #f4f8ff !important;
  border-color: #c6e2ff !important;
  color: #409eff !important;
  padding: 0 10px;
  height: 26px;
  line-height: 24px;
}

.composer-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 8px;
}

.extract-wrap {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 14px;
  max-height: calc(100vh - 210px);
  overflow-y: auto;
}

.extract-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 8px;
}

.extract-result {
  margin-top: 16px;
}

.result-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.result-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.duplicate-summary {
  font-size: 12px;
  font-weight: 400;
  color: #e6a23c;
}

.extract-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  margin-bottom: 10px;
}

.item-check {
  margin-top: 4px;
}

.item-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}

.item-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.item-title {
  max-width: 420px;
}

.item-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.time-picker {
  width: 170px;
}

.cat-select {
  width: 110px;
}

.prio-select {
  width: 80px;
}

.loc-input {
  width: 130px;
}

.desc-input {
  flex: 1;
  min-width: 140px;
}
</style>
