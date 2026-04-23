<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// USER GROUP MANAGEMENT</h2>
      <div style="display: flex; gap: 8px;">
        <el-button class="cp-btn cp-btn-pink" :disabled="!selectedRows.length" @click="handleBatchDelete">
          批量删除 ({{ selectedRows.length }})
        </el-button>
        <el-button class="cp-btn" @click="openDialog()">+ NEW GROUP</el-button>
      </div>
    </div>

    <div class="search-bar">
      <el-input
        v-model="searchText"
        placeholder="搜索用户组..."
        prefix-icon="Search"
        style="width: 300px;"
        clearable
        @input="fetchData"
      />
    </div>

    <el-table :data="tableData" class="cp-card" stripe @selection-change="onSelectionChange">
      <el-table-column type="selection" width="50" />
      <el-table-column prop="name" label="组名" />
      <el-table-column prop="description" label="描述" />
      <el-table-column prop="user_count" label="用户数" width="100" />
      <el-table-column prop="created_at" label="创建时间" width="180">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button class="cp-btn" size="small" @click="openDialog(row)">编辑</el-button>
          <el-button class="cp-btn cp-btn-pink" size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="margin-top: 20px; display: flex; justify-content: flex-end;">
      <el-pagination
        v-model:current-page="page"
        :page-size="20"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="fetchData"
      />
    </div>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑用户组' : '新建用户组'" width="500px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="组名" prop="name">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" />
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
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getUserGroups, createUserGroup, updateUserGroup, deleteUserGroup, batchDeleteUserGroups } from '@/api/accounts'

const tableData = ref([])
const total = ref(0)
const page = ref(1)
const searchText = ref('')
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const formRef = ref(null)
const submitLoading = ref(false)
const selectedRows = ref([])

const onSelectionChange = (rows) => {
  selectedRows.value = rows
}

const form = reactive({ name: '', description: '' })
const rules = { name: [{ required: true, message: '请输入组名', trigger: 'blur' }] }

const formatTime = (t) => t ? new Date(t).toLocaleString('zh-CN') : ''

const fetchData = async () => {
  const res = await getUserGroups({ page: page.value, search: searchText.value })
  tableData.value = res.data.results
  total.value = res.data.count
}

const openDialog = (row) => {
  isEdit.value = !!row
  editId.value = row?.id || null
  Object.assign(form, { name: row?.name || '', description: row?.description || '' })
  dialogVisible.value = true
}

const handleSubmit = async () => {
  await formRef.value.validate()
  submitLoading.value = true
  try {
    if (isEdit.value) {
      await updateUserGroup(editId.value, form)
      ElMessage.success('更新成功')
    } else {
      await createUserGroup(form)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchData()
  } finally {
    submitLoading.value = false
  }
}

const handleDelete = (row) => {
  ElMessageBox.confirm(`确定删除用户组 "${row.name}" ?`, '确认删除', { type: 'warning' })
    .then(async () => {
      await deleteUserGroup(row.id)
      ElMessage.success('删除成功')
      fetchData()
    }).catch(() => {})
}

const handleBatchDelete = () => {
  const count = selectedRows.value.length
  ElMessageBox.confirm(`确定删除选中的 ${count} 个用户组？`, '批量删除', { type: 'warning' })
    .then(async () => {
      await batchDeleteUserGroups(selectedRows.value.map(r => r.id))
      ElMessage.success(`成功删除 ${count} 个用户组`)
      selectedRows.value = []
      fetchData()
    }).catch(() => {})
}

onMounted(fetchData)
</script>
