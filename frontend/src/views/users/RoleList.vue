<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// ROLE MANAGEMENT</h2>
      <div style="display: flex; gap: 8px;">
        <el-button class="cp-btn cp-btn-pink" :disabled="!selectedRows.length" @click="handleBatchDelete">
          批量删除 ({{ selectedRows.length }})
        </el-button>
        <el-button class="cp-btn" @click="openDialog()">+ NEW ROLE</el-button>
      </div>
    </div>

    <div class="search-bar">
      <el-input v-model="searchText" placeholder="搜索角色名称..." prefix-icon="Search" style="width: 300px;" clearable @input="fetchData" />
    </div>

    <el-table :data="tableData" class="cp-card" stripe @selection-change="onSelectionChange">
      <el-table-column type="selection" width="50" />
      <el-table-column prop="name" label="角色名称" min-width="150" />
      <el-table-column label="权限数" width="100">
        <template #default="{ row }">
          <el-tag size="small">{{ row.permissions?.length || 0 }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="用户数" width="100">
        <template #default="{ row }">{{ row.user_count }}</template>
      </el-table-column>
      <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="created_at" label="创建时间" width="180">
        <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
      </el-table-column>
      <el-table-column label="操作" width="180" fixed="right">
        <template #default="{ row }">
          <el-button class="cp-btn" size="small" @click="openDialog(row)">编辑</el-button>
          <el-button class="cp-btn cp-btn-pink" size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="margin-top: 20px; display: flex; justify-content: flex-end;">
      <el-pagination v-model:current-page="page" :page-size="20" :total="total" layout="total, prev, pager, next" @current-change="fetchData" />
    </div>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑角色' : '新建角色'" width="650px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="权限">
          <div class="perm-groups">
            <div v-for="group in permGroups" :key="group.label" class="perm-group">
              <div class="perm-group-title">{{ group.label }}</div>
              <div class="perm-group-items">
                <el-checkbox
                  v-for="p in group.items"
                  :key="p.key"
                  :model-value="form.permissions.includes(p.key)"
                  @change="(val) => togglePerm(p.key, val)"
                >{{ p.shortLabel }}</el-checkbox>
              </div>
            </div>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button class="cp-btn" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getRoles, createRole, updateRole, deleteRole, batchDeleteRoles, getAllPermissions } from '@/api/accounts'

const searchText = ref('')
const tableData = ref([])
const page = ref(1)
const total = ref(0)
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const formRef = ref(null)
const submitLoading = ref(false)
const selectedRows = ref([])
const allPerms = ref([])
const onSelectionChange = (rows) => { selectedRows.value = rows }

const form = reactive({ name: '', description: '', permissions: [] })
const rules = { name: [{ required: true, message: '请输入角色名称', trigger: 'blur' }] }

const permGroups = computed(() => {
  const groups = {}
  for (const p of allPerms.value) {
    const parts = p.label.split(' - ')
    const groupLabel = parts[0] || p.label
    const shortLabel = parts[1] || p.label
    if (!groups[groupLabel]) groups[groupLabel] = { label: groupLabel, items: [] }
    groups[groupLabel].items.push({ key: p.key, shortLabel })
  }
  return Object.values(groups)
})

const togglePerm = (key, val) => {
  if (val) {
    if (!form.permissions.includes(key)) form.permissions.push(key)
  } else {
    form.permissions = form.permissions.filter(k => k !== key)
  }
}

const fetchData = async () => {
  const res = await getRoles({ page: page.value, search: searchText.value })
  tableData.value = res.data.results
  total.value = res.data.count
}

const openDialog = (row) => {
  isEdit.value = !!row
  editId.value = row?.id || null
  Object.assign(form, {
    name: row?.name || '',
    description: row?.description || '',
    permissions: row?.permissions ? [...row.permissions] : [],
  })
  dialogVisible.value = true
}

const handleSubmit = async () => {
  await formRef.value.validate()
  submitLoading.value = true
  try {
    if (isEdit.value) await updateRole(editId.value, { ...form })
    else await createRole({ ...form })
    ElMessage.success(isEdit.value ? '更新成功' : '创建成功')
    dialogVisible.value = false
    fetchData()
  } finally { submitLoading.value = false }
}

const handleDelete = async (row) => {
  await ElMessageBox.confirm(`确认删除角色 "${row.name}"？`, '删除确认', { type: 'warning' })
  await deleteRole(row.id)
  ElMessage.success('删除成功')
  fetchData()
}

const handleBatchDelete = async () => {
  await ElMessageBox.confirm(`确认删除选中的 ${selectedRows.value.length} 项？`, '批量删除', { type: 'warning' })
  await batchDeleteRoles(selectedRows.value.map(r => r.id))
  ElMessage.success('批量删除成功')
  fetchData()
}

onMounted(async () => {
  fetchData()
  try { const res = await getAllPermissions(); allPerms.value = res.data } catch {}
})
</script>

<style scoped>
.perm-groups {
  display: flex;
  flex-direction: column;
  gap: 12px;
  width: 100%;
}
.perm-group {
  background: rgba(10, 6, 22, 0.6);
  border: 1.5px solid #2a1850;
  border-radius: 10px;
  padding: 12px 16px;
}
.perm-group-title {
  font-weight: bold;
  color: var(--cp-neon-purple);
  margin-bottom: 8px;
  font-size: 13px;
  letter-spacing: 1px;
}
.perm-group-items {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
</style>
