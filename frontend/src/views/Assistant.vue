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
          <div ref="chatBox" class="chat-box">
            <div v-if="!messages.length" class="empty-chat">
              <p class="empty-title">用一句话问你的日程</p>
              <div class="chips">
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
            </div>

            <div
              v-for="(msg, index) in messages"
              :key="index"
              :class="['msg', msg.role === 'user' ? 'msg-user' : 'msg-bot']"
            >
              <div class="bubble">
                <div class="bubble-text">{{ msg.content }}</div>

                <div v-if="msg.tasks && msg.tasks.length" class="task-cards">
                  <div
                    v-for="task in msg.tasks"
                    :key="task.id"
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

                <div v-if="msg.tools && msg.tools.length" class="tool-line">
                  调用工具：{{ msg.tools.join('、') }}
                </div>
              </div>
            </div>

            <div v-if="loading" class="msg msg-bot">
              <div class="bubble typing">正在思考并查询数据…</div>
            </div>
          </div>

          <div class="composer">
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
              <el-button text :icon="Delete" @click="clearHistory">清空历史</el-button>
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
              <span class="result-title">提取到 {{ extracted.length }} 条任务，确认后批量添加</span>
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
                <el-input v-model="item.title" size="small" class="item-title" placeholder="任务标题" />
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
  </div>
</template>

<script setup>
import { nextTick, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, MagicStick, Promotion } from '@element-plus/icons-vue'

import {
  chatWithAgent,
  clearChatHistory,
  extractTasks,
  getAgentStatus,
  getChatHistory,
  saveExtractedTasks
} from '@/api/agent'
import { listCategories } from '@/api/category'

const router = useRouter()

const activeTab = ref('chat')
const status = ref(null)
const categories = ref([])

// ===== 问答 =====
const messages = ref([])
const input = ref('')
const loading = ref(false)
const chatBox = ref(null)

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

async function send() {
  const text = input.value.trim()
  if (!text || loading.value) return
  messages.value.push({ role: 'user', content: text })
  input.value = ''
  loading.value = true
  scrollToBottom()
  try {
    const data = await chatWithAgent(text)
    messages.value.push({
      role: 'assistant',
      content: data.answer,
      tasks: data.tasks || [],
      tools: data.tool_calls || []
    })
  } catch (error) {
    messages.value.push({
      role: 'assistant',
      content: '这次没能拿到结果：' + (error?.response?.data?.message || error.message || '未知错误')
    })
  } finally {
    loading.value = false
    scrollToBottom()
  }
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
    const data = await extractTasks(rawText.value.trim())
    extracted.value = (data.tasks || []).map((item) => ({
      ...item,
      checked: true,
      category_id: item.category_id ?? matchCategory(item.category)
    }))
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
    messages.value = (data.items || []).map((item) => ({
      role: item.role,
      content: item.content
    }))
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

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
}

.chip {
  cursor: pointer;
  background: #f4f8ff !important;
  border-color: #c6e2ff !important;
  color: #409eff !important;
  padding: 0 12px;
  height: 28px;
  line-height: 26px;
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

.typing {
  color: #909399;
  font-size: 13px;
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

.desc-input {
  flex: 1;
  min-width: 160px;
}
</style>
