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

      <el-form-item label="开始" prop="start_time">
        <el-date-picker
          v-model="form.start_time"
          type="datetime"
          format="YYYY-MM-DD HH:mm"
          value-format="YYYY-MM-DDTHH:mm:ss"
          placeholder="开始时间"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="结束" prop="end_time">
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
        <el-radio-group v-model="form.priority">
          <el-radio-button value="高">高</el-radio-button>
          <el-radio-button value="中">中</el-radio-button>
          <el-radio-button value="低">低</el-radio-button>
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
  start_time: '',
  end_time: '',
  priority: '中',
  status: '待办',
  description: '',
  remark: ''
})

const rules = {
  title: [{ required: true, message: '请输入任务标题', trigger: 'blur' }],
  start_time: [{ required: true, message: '请选择开始时间', trigger: 'change' }],
  end_time: [
    { required: true, message: '请选择结束时间', trigger: 'change' },
    {
      validator: (_rule, value, callback) => {
        if (value && form.start_time && new Date(value) < new Date(form.start_time)) {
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
    form.start_time = props.task.start_time || ''
    form.end_time = props.task.end_time || ''
    form.priority = props.task.priority || '中'
    form.status = props.task.status || '待办'
    form.description = props.task.description || ''
    form.remark = props.task.remark || ''
    return
  }

  // 新建：优先用日历点击带过来的时间，否则默认今天 09:00 - 10:00
  const base = props.defaultRange?.start ? new Date(props.defaultRange.start) : new Date()
  if (!props.defaultRange?.start) base.setHours(9, 0, 0, 0)
  const end = props.defaultRange?.end ? new Date(props.defaultRange.end) : new Date(base.getTime() + 60 * 60 * 1000)

  form.title = ''
  form.category_id = props.categories?.[0]?.id ?? null
  form.start_time = toLocalISO(base)
  form.end_time = toLocalISO(end)
  form.priority = '中'
  form.status = '待办'
  form.description = ''
  form.remark = ''
}

async function submit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  const payload = {
    title: form.title.trim(),
    category_id: form.category_id || null,
    start_time: form.start_time,
    end_time: form.end_time,
    priority: form.priority,
    status: form.status,
    description: form.description || null,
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
</style>
