<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// USER MANAGEMENT</h2>
      <div style="display: flex; gap: 8px;">
        <el-button class="cp-btn cp-btn-pink" :disabled="!selectedRows.length" @click="handleBatchDelete">
          批量删除 ({{ selectedRows.length }})
        </el-button>
        <el-button class="cp-btn" @click="openDialog()">+ NEW USER</el-button>
      </div>
    </div>

    <div class="search-bar">
      <el-input
        v-model="searchText"
        placeholder="搜索用户名..."
        prefix-icon="Search"
        style="width: 300px;"
        clearable
        @input="fetchData"
      />
    </div>

    <el-table :data="tableData" class="cp-card" stripe @selection-change="onSelectionChange">
      <el-table-column type="selection" width="50" />
      <el-table-column prop="username" label="用户名" />
      <el-table-column prop="email" label="邮箱" />
      <el-table-column prop="phone" label="手机号" />
      <el-table-column label="用户组" min-width="140">
        <template #default="{ row }">
          <div style="display: flex; align-items: center; gap: 4px; flex-wrap: nowrap;">
            <el-tag
              v-if="row.groups_custom_names?.length"
              size="small"
              style="background: transparent; border: 1.5px solid var(--cp-neon-purple); color: var(--cp-neon-purple);"
            >{{ row.groups_custom_names[0] }}</el-tag>
            <el-popover
              v-if="row.groups_custom_names?.length > 1"
              trigger="hover"
              :width="200"
              placement="top"
            >
              <template #reference>
                <el-tag
                  size="small"
                  style="cursor: pointer; background: rgba(120, 80, 255, 0.15); border: 1.5px solid var(--cp-neon-purple); color: var(--cp-neon-purple);"
                >+{{ row.groups_custom_names.length - 1 }}</el-tag>
              </template>
              <div style="display: flex; flex-wrap: wrap; gap: 4px;">
                <el-tag
                  v-for="name in row.groups_custom_names.slice(1)"
                  :key="name"
                  size="small"
                  style="background: transparent; border: 1.5px solid var(--cp-neon-purple); color: var(--cp-neon-purple);"
                >{{ name }}</el-tag>
              </div>
            </el-popover>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="角色" width="120">
        <template #default="{ row }">
          <el-tag v-if="row.role_name" size="small" style="background: transparent; border: 1.5px solid var(--cp-neon-blue); color: var(--cp-neon-blue);">{{ row.role_name }}</el-tag>
          <span v-else style="color: #666;">-</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
            {{ row.is_active ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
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

    <!-- Dialog -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑用户' : '新建用户'" width="500px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="form.phone" />
        </el-form-item>
        <el-form-item label="密码" :prop="isEdit ? '' : 'password'">
          <el-input v-model="form.password" type="password" show-password :placeholder="isEdit ? '留空则不修改' : ''" />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="form.role" placeholder="选择角色（可选）" style="width: 100%;" clearable>
            <el-option v-for="r in allRoles" :key="r.id" :label="r.name" :value="r.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="用户组">
          <el-select v-model="form.groups_custom" multiple placeholder="选择用户组" style="width: 100%;">
            <el-option v-for="g in allGroups" :key="g.id" :label="g.name" :value="g.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-switch v-model="form.is_active" active-text="启用" inactive-text="禁用" />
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
import { getUsers, createUser, updateUser, deleteUser, batchDeleteUsers, getAllUserGroups, getAllRoles } from '@/api/accounts'

const tableData = ref([])
const total = ref(0)
const page = ref(1)
const searchText = ref('')
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const formRef = ref(null)
const submitLoading = ref(false)
const allGroups = ref([])
const allRoles = ref([])
const selectedRows = ref([])

const onSelectionChange = (rows) => {
  selectedRows.value = rows
}

const form = reactive({
  username: '', email: '', phone: '', password: '', groups_custom: [], role: null, is_active: true,
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  email: [{ required: true, message: '请输入邮箱', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

const formatTime = (t) => t ? new Date(t).toLocaleString('zh-CN') : ''

const fetchData = async () => {
  const res = await getUsers({ page: page.value, search: searchText.value })
  tableData.value = res.data.results
  total.value = res.data.count
}

const fetchGroups = async () => {
  const res = await getAllUserGroups()
  allGroups.value = res.data
}

const fetchRoles = async () => {
  const res = await getAllRoles()
  allRoles.value = res.data
}

const openDialog = (row) => {
  isEdit.value = !!row
  editId.value = row?.id || null
  Object.assign(form, {
    username: row?.username || '',
    email: row?.email || '',
    phone: row?.phone || '',
    password: '',
    groups_custom: row?.groups_custom || [],
    role: row?.role || null,
    is_active: row?.is_active ?? true,
  })
  fetchGroups()
  fetchRoles()
  dialogVisible.value = true
}

const handleSubmit = async () => {
  await formRef.value.validate()
  submitLoading.value = true
  try {
    const data = { ...form }
    if (isEdit.value && !data.password) delete data.password
    if (isEdit.value) {
      await updateUser(editId.value, data)
      ElMessage.success('更新成功')
    } else {
      await createUser(data)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchData()
  } finally {
    submitLoading.value = false
  }
}

const handleDelete = (row) => {
  ElMessageBox.confirm(`确定删除用户 "${row.username}" ?`, '确认删除', { type: 'warning' })
    .then(async () => {
      await deleteUser(row.id)
      ElMessage.success('删除成功')
      fetchData()
    }).catch(() => {})
}

const handleBatchDelete = () => {
  const count = selectedRows.value.length
  ElMessageBox.confirm(`确定删除选中的 ${count} 个用户？`, '批量删除', { type: 'warning' })
    .then(async () => {
      await batchDeleteUsers(selectedRows.value.map(r => r.id))
      ElMessage.success(`成功删除 ${count} 个用户`)
      selectedRows.value = []
      fetchData()
    }).catch(() => {})
}

onMounted(fetchData)
</script>

<style scoped>
.page-wrapper {
  min-height: 100%;
}
</style>
