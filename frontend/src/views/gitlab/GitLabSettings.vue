<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// GITLAB SETTINGS</h2>
      <el-button class="cp-btn" @click="openDialog()">+ 添加实例</el-button>
    </div>

    <el-table :data="instances" class="cyber-table" stripe>
      <el-table-column prop="name" label="名称" width="200" />
      <el-table-column prop="url" label="地址" />
      <el-table-column prop="is_active" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
            {{ row.is_active ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="has_token" label="Token" width="100">
        <template #default="{ row }">
          <el-tag :type="row.has_token ? 'success' : 'danger'" size="small">
            {{ row.has_token ? '已配置' : '未配置' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="250">
        <template #default="{ row }">
          <el-button class="cp-btn" size="small" @click="handleTest(row)">测试</el-button>
          <el-button class="cp-btn" size="small" @click="openDialog(row)">编辑</el-button>
          <el-button class="cp-btn cp-btn-pink" size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑GitLab实例' : '添加GitLab实例'"
      width="520px"
      class="cyber-dialog"
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="地址" prop="url">
          <el-input v-model="form.url" placeholder="http://10.0.0.91" />
        </el-form-item>
        <el-form-item label="Private Token" prop="private_token">
          <el-input v-model="form.private_token" type="password" show-password :placeholder="isEdit ? '留空则不修改' : ''" />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="form.is_active" />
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
import { gitlabInstanceApi } from '@/api/gitlab'

const instances = ref([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const formRef = ref(null)
const submitLoading = ref(false)

const form = reactive({ name: 'GitLab', url: '', private_token: '', is_active: true })
const rules = {
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
  url: [{ required: true, message: '请输入地址', trigger: 'blur' }],
}

const fetchData = async () => {
  const res = await gitlabInstanceApi.list()
  instances.value = res.data.results || res.data
}

const openDialog = (row) => {
  isEdit.value = !!row
  editId.value = row?.id || null
  Object.assign(form, {
    name: row?.name || 'GitLab',
    url: row?.url || '',
    private_token: '',
    is_active: row?.is_active ?? true,
  })
  dialogVisible.value = true
}

const handleSubmit = async () => {
  await formRef.value.validate()
  submitLoading.value = true
  try {
    const data = { ...form }
    if (isEdit.value && !data.private_token) delete data.private_token
    if (isEdit.value) {
      await gitlabInstanceApi.update(editId.value, data)
    } else {
      await gitlabInstanceApi.create(data)
    }
    ElMessage.success(isEdit.value ? '更新成功' : '创建成功')
    dialogVisible.value = false
    fetchData()
  } finally {
    submitLoading.value = false
  }
}

const handleTest = async (row) => {
  try {
    const res = await gitlabInstanceApi.test(row.id)
    ElMessage.success(`连接成功 - GitLab ${res.data.version?.version || ''}`)
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '连接失败')
  }
}

const handleDelete = (row) => {
  ElMessageBox.confirm(`确定删除实例 "${row.name}" ?`, '确认删除', { type: 'warning' })
    .then(async () => {
      await gitlabInstanceApi.remove(row.id)
      ElMessage.success('删除成功')
      fetchData()
    }).catch(() => {})
}

onMounted(fetchData)
</script>

<style scoped>
.page-wrapper { min-height: 100%; }
</style>
