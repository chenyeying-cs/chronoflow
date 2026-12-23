<template>
  <el-dialog
    :model-value="modelValue"
    :title="isEdit ? '编辑任务' : '新建任务'"
    width="520px"
    :close-on-click-modal="false"
    @update:model-value="emit('update:modelValue', $event)"
    @open="fillForm"
  >
    <el-form ref="formRef" :model="form" :rules="rules" label-width="76px">
      <el-form-item label="标题" prop="title">
        <el-input v-model="form.title" maxlength="200" show-word-limit placeholder="例如：与产品部开需求评审会" />
      </el-form-item>

      <el-form-item label="分类" prop="category_id">
        <el-select v-model="form.category_id" placeholder="选择分类" clearable style="width: 100%">
          <el-option v-for="item in categories" :key="item.id" :label="item.name" :value="item.id">
            <span class="dot" :style="{ background: item.color }"></span>{{ item.name }}
          </el-option>
        </el-select>
      </el-form-item>

      <el-form-item label="地点">
        <el-input v-model="form.location" maxlength="200" placeholder="例如：会议室 A301" />
      </el-form-item>

      <el-form-item label="全天" prop="all_day">
        <el-switch v-model="form.all_day" @change="onAllDayChange" />
      </el-form-item>

      <el-form-item label="开始" prop="start_time">
        <el-date-picker
          v-if="form.all_day"
          v-model="form.all_day_date"
          type="date"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          placeholder="选择日期"
          style="width: 100%"
        />
        <el-date-picker
          v-else
          v-model="form.start_time"
          type="datetime"
          format="YYYY-MM-DD HH:mm"
          value-format="YYYY-MM-DDTHH:mm:ss"
          placeholder="开始时间"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item v-if="!form.all_day" label="结束" prop="end_time">
        <el-date-picker
          v-model="form.end_time"
          type="datetime"
          format="YYYY-MM-DD HH:mm"
          value-format="YYYY-MM-DDTHH:mm:ss"
          placeholder="结束时间"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="优先级">
        <el-radio-group v-model="form.priority" class="prio-group">
          <el-radio-button value="高"><span class="prio-dot high"></span>高</el-radio-button>
          <el-radio-button value="中"><span class="prio-dot mid"></span>中</el-radio-button>
          <el-radio-button value="低"><span class="prio-dot low"></span>低</el-radio-button>
        </el-radio-group>
      </el-form-item>

      <el-form-item label="状态">
        <el-radio-group v-model="form.status">
          <el-radio-button value="待办">待办</el-radio-button>
          <el-radio-button value="进行中">进行中</el-radio-button>
          <el-radio-button value="已完成">已完成</el-radio-button>
        </el-radio-group>
      </el-form-item>

      <el-form-item label="描述">
        <el-input v-model="form.description" type="textarea" :rows="3" maxlength="1000" show-word-limit />
      </el-form-item>

      <el-form-item label="备注">
        <el-input v-model="form.remark" maxlength="500" placeholder="可选" />
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="emit('update:modelValue', false)">取消</el-button>
      <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { createTask, updateTask } from '@/api/task'
import { toLocalISO } from '@/utils/datetime'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  task: { type: Object, default: null },
  defaultRange: { type: Object, default: () => ({ start: null, end: null }) },
  categories: { type: Array, default: () => [] }
})

const emit = defineEmits(['update:modelValue', 'saved'])

const formRef = ref()
const saving = ref(false)
const isEdit = computed(() => Boolean(props.task?.id))

const form = reactive({
  title: '',
  category_id: null,
  all_day: false,
  all_day_date: '',
  start_time: '',
  end_time: '',
  priority: '中',
  status: '待办',
  description: '',
  location: '',
  remark: ''
})

function isAllDayRange(start, end) {
  if (!start || !end) return false
  const s = String(start).replace('T', ' ')
  const e = String(end).replace('T', ' ')
  return s.endsWith('00:00:00') && (e.endsWith('23:59:59') || e.endsWith('00:00:00'))
}

function onAllDayChange(value) {
  if (value) {
    const date = (form.start_time || form.all_day_date || toLocalISO(new Date())).slice(0, 10)
    form.all_day_date = date
    form.start_time = `${date}T00:00:00`
    form.end_time = `${date}T23:59:59`
  } else {
    const date = form.all_day_date || (form.start_time || '').slice(0, 10) || toLocalISO(new Date()).slice(0, 10)
    form.start_time = `${date}T09:00:00`
    form.end_time = `${date}T10:00:00`
  }
  formRef.value?.clearValidate()
}

const rules = {
  title: [{ required: true, message: '请输入任务标题', trigger: 'blur' }],
  start_time: [
    {
      validator: (_rule, _value, callback) => {
        if (form.all_day ? !form.all_day_date : !form.start_time) {
          callback(new Error('请选择开始时间'))
        } else {
          callback()
        }
      },
      trigger: 'change'
    }
  ],
  end_time: [
    {
      validator: (_rule, value, callback) => {
        if (form.all_day) return callback()
        if (!value) return callback(new Error('请选择结束时间'))
        if (form.start_time && new Date(value) < new Date(form.start_time)) {
          callback(new Error('结束时间不能早于开始时间'))
        } else {
          callback()
        }
      },
      trigger: 'change'
    }
  ]
}

function fillForm() {
  if (props.task) {
    form.title = props.task.title || ''
    form.category_id = props.task.category_id ?? null
    form.all_day = isAllDayRange(props.task.start_time, props.task.end_time)
    form.all_day_date = (props.task.start_time || '').slice(0, 10)
    form.start_time = props.task.start_time || ''
    form.end_time = props.task.end_time || ''
    form.priority = props.task.priority || '中'
    form.status = props.task.status || '待办'
    form.description = props.task.description || ''
    form.location = props.task.location || ''
    form.remark = props.task.remark || ''
    return
  }

  // 新建：优先用日历点击带过来的时间，否则默认今天 09:00 - 10:00
  const base = props.defaultRange?.start ? new Date(props.defaultRange.start) : new Date()
  if (!props.defaultRange?.start) base.setHours(9, 0, 0, 0)
  const end = props.defaultRange?.end ? new Date(props.defaultRange.end) : new Date(base.getTime() + 60 * 60 * 1000)

  form.title = ''
  form.category_id = props.categories?.[0]?.id ?? null
  form.all_day = Boolean(props.defaultRange?.allDay)
  form.all_day_date = toLocalISO(base).slice(0, 10)
  form.start_time = form.all_day ? `${form.all_day_date}T00:00:00` : toLocalISO(base)
  form.end_time = form.all_day ? `${form.all_day_date}T23:59:59` : toLocalISO(end)
  form.priority = '中'
  form.status = '待办'
  form.description = ''
  form.location = ''
  form.remark = ''
}

async function submit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  const start = form.all_day ? `${form.all_day_date}T00:00:00` : form.start_time
  const end = form.all_day ? `${form.all_day_date}T23:59:59` : form.end_time
  const payload = {
    title: form.title.trim(),
    category_id: form.category_id || null,
    start_time: start,
    end_time: end,
    priority: form.priority,
    status: form.status,
    description: form.description || null,
    location: form.location.trim() || null,
    remark: form.remark || null
  }

  saving.value = true
  try {
    if (isEdit.value) {
      await updateTask(props.task.id, payload)
      ElMessage.success('任务已更新')
    } else {
      await createTask(payload)
      ElMessage.success('任务已创建')
    }
    emit('update:modelValue', false)
    emit('saved')
  } catch (error) {
    // 错误提示由 axios 拦截器统一处理
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 8px;
  vertical-align: middle;
}

.prio-group :deep(.el-radio-button__inner) {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.prio-dot {
  display: inline-block;
  width: 7px;
  height: 7px;
  border-radius: 50%;
}

.prio-dot.high {
  background: #f56c6c;
}

.prio-dot.mid {
  background: #e6a23c;
}

.prio-dot.low {
  background: #67c23a;
}
</style>
