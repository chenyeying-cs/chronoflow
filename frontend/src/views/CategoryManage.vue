<template>
  <div class="category-page">
    <div class="panel">
      <el-button type="primary" :icon="Plus" @click="openCreate">新增分类</el-button>
      <span class="tip">可拖拽行或点上下箭头调整顺序，日历图例与筛选同步生效；删除分类时可选择迁移任务</span>
    </div>

    <el-table ref="tableRef" v-loading="loading" :data="rows" stripe class="table">
      <el-table-column label="分类" min-width="180">
        <template #default="{ row }">
          <div class="cat-cell">
            <span class="drag-handle" title="拖拽调整顺序">⋮⋮</span>
            <span class="swatch" :style="{ background: row.color }"></span>
            <span class="cat-name">{{ row.name }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="任务数" width="80">
        <template #default="{ row }">{{ row.task_count ?? 0 }}</template>
      </el-table-column>
      <el-table-column label="本周任务" width="90">
        <template #default="{ row }">{{ row.week_task_count ?? 0 }}</template>
      </el-table-column>
      <el-table-column label="本周完成率" width="110">
        <template #default="{ row }">
          <span v-if="row.week_task_count" class="rate-text">{{ weekRate(row) }}%</span>
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column label="排序" width="100" align="center">
        <template #default="{ row, $index }">
          <el-button
            link
            :icon="Top"
            size="small"
            :disabled="$index === 0 || reordering"
            title="上移"
            @click="move(row, -1)"
          />
          <el-button
            link
            :icon="Bottom"
            size="small"
            :disabled="$index === rows.length - 1 || reordering"
            title="下移"
            @click="move(row, 1)"
          />
        </template>
      </el-table-column>
      <el-table-column label="操作" width="130">
        <template #default="{ row }">
          <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" size="small" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
      <template #empty>
        <el-empty description="还没有分类，先新增一个吧" />
      </template>
    </el-table>

    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑分类' : '新增分类'"
      width="440px"
      :close-on-click-modal="false"
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" maxlength="30" show-word-limit placeholder="例如：健身" />
        </el-form-item>
        <el-form-item label="颜色" prop="color">
          <el-color-picker v-model="form.color" />
          <span class="preview" :style="{ background: form.color }"></span>
          <span class="muted">{{ form.color }}</span>
        </el-form-item>
        <el-form-item label="预设色">
          <div class="palette">
            <button
              v-for="color in presetColors"
              :key="color"
              type="button"
              class="palette-swatch"
              :class="{ active: form.color.toLowerCase() === color.toLowerCase() }"
              :style="{ background: color }"
              :title="color"
              @click="form.color = color"
            />
          </div>
        </el-form-item>
        <el-form-item label="排序值" prop="sort_order">
          <el-input-number v-model="form.sort_order" :min="0" :max="9999" />
          <span class="muted inline">数值越小越靠前</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="deleteDialogVisible" title="删除分类" width="420px" :close-on-click-modal="false">
      <p class="delete-tip">
        分类「{{ deletingRow?.name }}」下有 <b>{{ deletingRow?.task_count ?? 0 }}</b> 条任务，请选择删除后的处理方式：
      </p>
      <el-radio-group v-model="deleteMode" class="delete-modes">
        <el-radio value="migrate">迁移到其他分类</el-radio>
        <el-radio value="unset">变为「未分类」</el-radio>
      </el-radio-group>
      <el-select
        v-if="deleteMode === 'migrate'"
        v-model="migrateTo"
        placeholder="选择目标分类"
        class="migrate-select"
      >
        <el-option
          v-for="item in migrateOptions"
          :key="item.id"
          :label="item.name"
          :value="item.id"
        />
      </el-select>
      <template #footer>
        <el-button @click="deleteDialogVisible = false">取消</el-button>
        <el-button
          type="danger"
          :loading="deleting"
          :disabled="deleteMode === 'migrate' && !migrateTo"
          @click="confirmDelete"
        >
          确认删除
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Bottom, Plus, Top } from '@element-plus/icons-vue'
import {
  createCategory,
  deleteCategory,
  listCategories,
  reorderCategories,
  updateCategory
} from '@/api/category'

const presetColors = [
  '#00CCFF',
  '#F79BCF',
  '#9B6BD6',
  '#67C23A',
  '#ECCE38',
  '#F08C6A',
  '#E6A23C',
  '#4C9AF2',
  '#38B8A0'
]

const tableRef = ref()
const loading = ref(false)
const saving = ref(false)
const reordering = ref(false)
const rows = ref([])
const dragIndex = ref(null)

const dialogVisible = ref(false)
const editing = ref(null)
const isEdit = computed(() => Boolean(editing.value?.id))
const formRef = ref()

const deleteDialogVisible = ref(false)
const deletingRow = ref(null)
const deleteMode = ref('migrate')
const migrateTo = ref(null)
const deleting = ref(false)

const migrateOptions = computed(() => rows.value.filter((item) => item.id !== deletingRow.value?.id))

const form = reactive({
  name: '',
  color: '#409EFF',
  sort_order: 0
})

const rules = {
  name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }],
  color: [{ required: true, message: '请选择颜色', trigger: 'change' }]
}

function weekRate(row) {
  return Math.round(((row.week_done_count || 0) / (row.week_task_count || 1)) * 100)
}

async function load() {
  loading.value = true
  try {
    rows.value = (await listCategories()) || []
    bindRowDrag()
  } catch (error) {
    // 统一异常提示
  } finally {
    loading.value = false
  }
}

/** 给表格行绑定原生拖拽排序 */
function bindRowDrag() {
  nextTick(() => {
    const trs = tableRef.value?.$el?.querySelectorAll('.el-table__body-wrapper tbody tr') || []
    trs.forEach((tr, index) => {
      tr.draggable = true
      tr.ondragstart = (event) => {
        dragIndex.value = index
        if (event.dataTransfer) event.dataTransfer.effectAllowed = 'move'
      }
      tr.ondragover = (event) => {
        event.preventDefault()
        if (event.dataTransfer) event.dataTransfer.dropEffect = 'move'
        tr.classList.add('drag-over')
      }
      tr.ondragleave = () => tr.classList.remove('drag-over')
      tr.ondrop = (event) => {
        event.preventDefault()
        tr.classList.remove('drag-over')
        onDrop(index)
      }
      tr.ondragend = () => {
        trs.forEach((row) => row.classList.remove('drag-over'))
        dragIndex.value = null
      }
    })
  })
}

watch(rows, bindRowDrag)

async function applyOrder(next) {
  reordering.value = true
  try {
    await reorderCategories(next.map((item) => item.id))
    rows.value = next.map((item, idx) => ({ ...item, sort_order: idx + 1 }))
    ElMessage.success('分类排序已更新')
  } catch (error) {
    // 统一异常提示
  } finally {
    reordering.value = false
  }
}

async function onDrop(target) {
  const from = dragIndex.value
  dragIndex.value = null
  if (from === null || from === target || reordering.value) return
  const next = [...rows.value]
  const [item] = next.splice(from, 1)
  next.splice(target, 0, item)
  await applyOrder(next)
}

function openCreate() {
  editing.value = null
  form.name = ''
  form.color = '#409EFF'
  form.sort_order = rows.value.length + 1
  dialogVisible.value = true
}

function openEdit(row) {
  editing.value = row
  form.name = row.name
  form.color = row.color
  form.sort_order = row.sort_order ?? 0
  dialogVisible.value = true
}

async function submit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  saving.value = true
  try {
    const payload = { name: form.name.trim(), color: form.color, sort_order: form.sort_order }
    if (isEdit.value) {
      await updateCategory(editing.value.id, payload)
      ElMessage.success('分类已更新')
    } else {
      await createCategory(payload)
      ElMessage.success('分类已创建')
    }
    dialogVisible.value = false
    load()
  } catch (error) {
    // 统一异常提示
  } finally {
    saving.value = false
  }
}

async function move(row, delta) {
  const index = rows.value.findIndex((item) => item.id === row.id)
  const target = index + delta
  if (index < 0 || target < 0 || target >= rows.value.length || reordering.value) return
  const next = [...rows.value]
  const [item] = next.splice(index, 1)
  next.splice(target, 0, item)
  await applyOrder(next)
}

async function remove(row) {
  if (!row.task_count) {
    try {
      await ElMessageBox.confirm(`确定删除分类「${row.name}」吗？`, '删除分类', {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消'
      })
    } catch (error) {
      return
    }
    try {
      await deleteCategory(row.id)
      ElMessage.success('分类已删除')
      load()
    } catch (error) {
      // 统一异常提示
    }
    return
  }
  deletingRow.value = row
  deleteMode.value = 'migrate'
  migrateTo.value = migrateOptions.value[0]?.id ?? null
  deleteDialogVisible.value = true
}

async function confirmDelete() {
  const target = deleteMode.value === 'migrate' ? migrateTo.value : null
  deleting.value = true
  try {
    const data = await deleteCategory(deletingRow.value.id, target)
    ElMessage.success(data?.moved ? `分类已删除，${data.moved} 条任务已迁移` : '分类已删除')
    deleteDialogVisible.value = false
    load()
  } catch (error) {
    // 统一异常提示
  } finally {
    deleting.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.category-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.panel {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
}

.tip {
  font-size: 12px;
  color: #909399;
}

.table {
  background: #fff;
  border-radius: 8px;
}

.table :deep(.drag-over > td.el-table__cell) {
  background: #ecf5ff !important;
}

.swatch,
.palette-swatch {
  display: inline-block;
  width: 18px;
  height: 18px;
  border-radius: 4px;
  vertical-align: middle;
}

.drag-handle {
  color: #c0c4cc;
  cursor: grab;
  font-size: 13px;
  letter-spacing: -2px;
  user-select: none;
}

.cat-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.cat-name {
  font-size: 14px;
  color: #303133;
}

.rate-text {
  color: #67c23a;
  font-variant-numeric: tabular-nums;
}

.muted {
  font-size: 12px;
  color: #909399;
}

.muted.inline {
  margin-left: 8px;
}

.preview {
  display: inline-block;
  width: 22px;
  height: 22px;
  border-radius: 4px;
  margin-left: 10px;
  vertical-align: middle;
  border: 1px solid #ebeef5;
}

.palette {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.palette-swatch {
  width: 24px;
  height: 24px;
  border: 2px solid transparent;
  cursor: pointer;
  padding: 0;
}

.palette-swatch.active {
  border-color: #303133;
  box-shadow: 0 0 0 2px #fff inset;
}

.delete-tip {
  margin: 0 0 12px;
  font-size: 14px;
  color: #606266;
}

.delete-modes {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.migrate-select {
  width: 100%;
  margin-top: 12px;
}
</style>
