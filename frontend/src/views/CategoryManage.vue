<template>
  <div class="category-page">
    <div class="panel">
      <el-button type="primary" :icon="Plus" @click="openCreate">新增分类</el-button>
      <span class="tip">删除分类后，原有任务会变为「未分类」，不会被删除</span>
    </div>

    <el-table v-loading="loading" :data="rows" stripe class="table">
      <el-table-column label="分类" min-width="180">
        <template #default="{ row }">
          <div class="cat-cell">
            <span class="swatch" :style="{ background: row.color }"></span>
            <span class="cat-name">{{ row.name }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="任务数" width="80">
        <template #default="{ row }">{{ row.task_count ?? 0 }}</template>
      </el-table-column>
      <el-table-column label="操作" width="120">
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
      width="420px"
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
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { createCategory, deleteCategory, listCategories, updateCategory } from '@/api/category'

const loading = ref(false)
const saving = ref(false)
const rows = ref([])

const dialogVisible = ref(false)
const editing = ref(null)
const isEdit = computed(() => Boolean(editing.value?.id))
const formRef = ref()

const form = reactive({
  name: '',
  color: '#409EFF',
  sort_order: 0
})

const rules = {
  name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }],
  color: [{ required: true, message: '请选择颜色', trigger: 'change' }]
}

async function load() {
  loading.value = true
  try {
    rows.value = (await listCategories()) || []
  } catch (error) {
    // 统一异常提示
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editing.value = null
  form.name = ''
  form.color = '#409EFF'
  form.sort_order = rows.value.length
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

async function remove(row) {
  try {
    await ElMessageBox.confirm(
      `确定删除分类「${row.name}」吗？该分类下的任务会变为未分类。`,
      '删除分类',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' }
    )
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

.swatch {
  display: inline-block;
  width: 18px;
  height: 18px;
  border-radius: 4px;
  vertical-align: middle;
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

.preview {
  display: inline-block;
  width: 22px;
  height: 22px;
  border-radius: 4px;
  margin-left: 10px;
  vertical-align: middle;
  border: 1px solid #ebeef5;
}

.muted {
  font-size: 12px;
  color: #909399;
}

.muted.inline {
  margin-left: 8px;
}
</style>
