<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// HOST MANAGEMENT</h2>
      <div style="display: flex; gap: 8px; flex-wrap: wrap;">
        <el-button class="cp-btn cp-btn-pink" :disabled="!selectedRows.length" @click="handleBatchDelete">
          批量删除 ({{ selectedRows.length }})
        </el-button>
        <el-button class="cp-btn cp-btn-purple" :disabled="!selectedRows.length" @click="handleExport">
          导出选中
        </el-button>
        <el-button class="cp-btn" @click="handleImportClick">导入主机</el-button>
        <el-button class="cp-btn" @click="handleDownloadTemplate">下载模板</el-button>
        <el-button class="cp-btn" @click="openDialog()">+ NEW HOST</el-button>
      </div>
    </div>
    <input ref="fileInputRef" type="file" accept=".xlsx,.xls" style="display:none;" @change="handleFileChange" />

    <div class="search-bar">
      <el-input
        v-model="searchText"
        placeholder="搜索主机名/IP..."
        prefix-icon="Search"
        style="width: 300px;"
        clearable
        @input="fetchData"
      />
      <el-select v-model="statusFilter" placeholder="状态筛选" clearable style="width: 150px;" @change="fetchData">
        <el-option label="在线" value="online" />
        <el-option label="离线" value="offline" />
        <el-option label="维护中" value="maintenance" />
      </el-select>
    </div>

    <el-table :data="tableData" class="cp-card" stripe @selection-change="onSelectionChange">
      <el-table-column type="selection" width="50" />
      <el-table-column prop="hostname" label="主机名" min-width="130" />
      <el-table-column prop="ip_address" label="IP地址" width="150" />
      <el-table-column prop="port" label="端口" width="80" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag
            :type="row.status === 'online' ? 'success' : row.status === 'offline' ? 'danger' : 'warning'"
            size="small"
          >{{ row.status_display }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="os_type" label="系统" width="100" />
      <el-table-column prop="cpu" label="CPU" width="120" />
      <el-table-column prop="memory" label="内存" width="100" />
      <el-table-column label="主机组" min-width="140">
        <template #default="{ row }">
          <div style="display: flex; align-items: center; gap: 4px; flex-wrap: nowrap;">
            <el-tag
              v-if="row.group_names?.length"
              size="small"
              style="background: transparent; border: 1.5px solid var(--cp-neon-purple); color: var(--cp-neon-purple);"
            >{{ row.group_names[0] }}</el-tag>
            <el-popover
              v-if="row.group_names?.length > 1"
              trigger="hover"
              :width="200"
              placement="top"
            >
              <template #reference>
                <el-tag
                  size="small"
                  style="cursor: pointer; background: rgba(120, 80, 255, 0.15); border: 1.5px solid var(--cp-neon-purple); color: var(--cp-neon-purple);"
                >+{{ row.group_names.length - 1 }}</el-tag>
              </template>
              <div style="display: flex; flex-wrap: wrap; gap: 4px;">
                <el-tag
                  v-for="name in row.group_names.slice(1)"
                  :key="name"
                  size="small"
                  style="background: transparent; border: 1.5px solid var(--cp-neon-purple); color: var(--cp-neon-purple);"
                >{{ name }}</el-tag>
              </div>
            </el-popover>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="340" fixed="right">
        <template #default="{ row }">
          <div style="display: flex; flex-wrap: nowrap; gap: 4px;">
            <el-button class="cp-btn cp-btn-purple" size="small" @click="openTerminal(row)">SSH</el-button>
            <el-button class="cp-btn" size="small" @click="handleTestSSH(row)">测试</el-button>
            <el-button class="cp-btn" size="small" @click="openDialog(row)">编辑</el-button>
            <el-button class="cp-btn cp-btn-pink" size="small" @click="handleDelete(row)">删除</el-button>
          </div>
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
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑主机' : '新建主机'" width="600px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="主机名" prop="hostname">
              <el-input v-model="form.hostname" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="IP地址" prop="ip_address">
              <el-input v-model="form.ip_address" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="SSH端口">
              <el-input v-model.number="form.port" placeholder="22" style="width: 100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="SSH用户">
              <el-input v-model="form.ssh_user" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="状态">
              <el-select v-model="form.status" style="width: 100%;">
                <el-option label="在线" value="online" />
                <el-option label="离线" value="offline" />
                <el-option label="维护中" value="maintenance" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="SSH密码">
          <el-input v-model="form.ssh_password" type="password" show-password :placeholder="isEdit ? '留空则不修改' : ''" />
        </el-form-item>
        <el-form-item label="SSH私钥">
          <el-input v-model="form.ssh_key" type="textarea" :rows="3" placeholder="粘贴SSH私钥（可选）" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="系统">
              <el-input v-model="form.os_type" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="CPU">
              <el-input v-model="form.cpu" />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="内存">
              <el-input v-model="form.memory" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="磁盘">
          <el-input v-model="form.disk" />
        </el-form-item>
        <el-form-item label="主机组">
          <el-select v-model="form.groups" multiple placeholder="选择主机组" style="width: 100%;">
            <el-option v-for="g in allGroups" :key="g.id" :label="g.name" :value="g.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="2" />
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
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getHosts, createHost, updateHost, deleteHost, batchDeleteHosts, exportHosts, importHosts, downloadHostTemplate, getAllHostGroups, testSSH } from '@/api/cmdb'

const router = useRouter()
const tableData = ref([])
const total = ref(0)
const page = ref(1)
const searchText = ref('')
const statusFilter = ref('')
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const formRef = ref(null)
const fileInputRef = ref(null)
const submitLoading = ref(false)
const allGroups = ref([])
const selectedRows = ref([])

const onSelectionChange = (rows) => {
  selectedRows.value = rows
}

const form = reactive({
  hostname: '', ip_address: '', port: 22, os_type: 'Linux',
  cpu: '', memory: '', disk: '', status: 'offline',
  ssh_user: 'root', ssh_password: '', ssh_key: '',
  description: '', groups: [],
})

const rules = {
  hostname: [{ required: true, message: '请输入主机名', trigger: 'blur' }],
  ip_address: [{ required: true, message: '请输入IP地址', trigger: 'blur' }],
}

const fetchData = async () => {
  const res = await getHosts({ page: page.value, search: searchText.value, status: statusFilter.value })
  tableData.value = res.data.results
  total.value = res.data.count
}

const fetchGroups = async () => {
  const res = await getAllHostGroups()
  allGroups.value = res.data
}

const openDialog = (row) => {
  isEdit.value = !!row
  editId.value = row?.id || null
  Object.assign(form, {
    hostname: row?.hostname || '', ip_address: row?.ip_address || '', port: row?.port || 22,
    os_type: row?.os_type || 'Linux', cpu: row?.cpu || '', memory: row?.memory || '',
    disk: row?.disk || '', status: row?.status || 'offline', ssh_user: row?.ssh_user || 'root',
    ssh_password: '', ssh_key: '', description: row?.description || '', groups: row?.groups || [],
  })
  fetchGroups()
  dialogVisible.value = true
}

const handleSubmit = async () => {
  await formRef.value.validate()
  submitLoading.value = true
  try {
    const data = { ...form }
    if (isEdit.value) {
      if (!data.ssh_password) delete data.ssh_password
      if (!data.ssh_key) delete data.ssh_key
      await updateHost(editId.value, data)
      ElMessage.success('更新成功')
    } else {
      await createHost(data)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchData()
  } finally {
    submitLoading.value = false
  }
}

const handleDelete = (row) => {
  ElMessageBox.confirm(`确定删除主机 "${row.hostname}" ?`, '确认删除', { type: 'warning' })
    .then(async () => {
      await deleteHost(row.id)
      ElMessage.success('删除成功')
      fetchData()
    }).catch(() => {})
}

const handleTestSSH = async (row) => {
  try {
    const res = await testSSH(row.id)
    ElMessage.success(res.data.message)
  } catch {
    // handled by interceptor
  }
}

const openTerminal = (row) => {
  router.push(`/terminal/${row.id}`)
}

const handleBatchDelete = () => {
  const count = selectedRows.value.length
  ElMessageBox.confirm(`确定删除选中的 ${count} 台主机？`, '批量删除', { type: 'warning' })
    .then(async () => {
      await batchDeleteHosts(selectedRows.value.map(r => r.id))
      ElMessage.success(`成功删除 ${count} 台主机`)
      selectedRows.value = []
      fetchData()
    }).catch(() => {})
}

const handleExport = async () => {
  try {
    const res = await exportHosts(selectedRows.value.map(r => r.id))
    const blob = new Blob([res.data], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'hosts_export.xlsx'
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch {
    ElMessage.error('导出失败')
  }
}

const handleImportClick = () => {
  fileInputRef.value.click()
}

const handleFileChange = async (e) => {
  const file = e.target.files[0]
  if (!file) return
  try {
    const res = await importHosts(file)
    const msg = `成功导入 ${res.data.created} 台主机`
    if (res.data.errors?.length) {
      ElMessage.warning(`${msg}，${res.data.errors.length} 条错误`)
    } else {
      ElMessage.success(msg)
    }
    fetchData()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '导入失败')
  } finally {
    fileInputRef.value.value = ''
  }
}

const handleDownloadTemplate = async () => {
  try {
    const res = await downloadHostTemplate()
    const blob = new Blob([res.data], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'hosts_import_template.xlsx'
    a.click()
    URL.revokeObjectURL(url)
  } catch {
    ElMessage.error('下载模板失败')
  }
}

onMounted(fetchData)
</script>
