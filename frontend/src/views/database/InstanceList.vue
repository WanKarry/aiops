<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// DATABASE INSTANCES</h2>
      <div style="display: flex; gap: 8px;">
        <el-button class="cp-btn cp-btn-pink" :disabled="!selectedRows.length" @click="handleBatchDelete">
          批量删除 ({{ selectedRows.length }})
        </el-button>
        <el-button class="cp-btn" @click="openDialog()">+ 添加实例</el-button>
      </div>
    </div>

    <div class="search-bar">
      <el-input v-model="searchText" placeholder="搜索实例名/主机..." prefix-icon="Search" style="width: 300px;" clearable @input="fetchData" />
    </div>

    <el-table :data="tableData" class="cyber-table" stripe @selection-change="onSelectionChange">
      <el-table-column type="selection" width="45" />
      <el-table-column prop="name" label="实例名称" min-width="150">
        <template #default="{ row }">
          <router-link :to="`/database/instances/${row.id}`" class="instance-link">{{ row.name }}</router-link>
        </template>
      </el-table-column>
      <el-table-column prop="db_type" label="类型" width="100">
        <template #default="{ row }">
          <el-tag size="small">{{ row.db_type.toUpperCase() }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="地址" min-width="180">
        <template #default="{ row }">{{ row.host }}:{{ row.port }}</template>
      </el-table-column>
      <el-table-column label="状态" width="120">
        <template #default="{ row }">
          <el-tag :type="row._status === 'running' ? 'success' : row._status === 'loading' ? 'warning' : 'danger'" size="small">
            {{ row._status === 'running' ? '运行中' : row._status === 'loading' ? '检测中...' : '已停止' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="连接数" width="100">
        <template #default="{ row }">
          <span v-if="row._threads">{{ row._threads }}/{{ row._maxConn }}</span>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="280">
        <template #default="{ row }">
          <el-button class="cp-btn" size="small" @click="handleTest(row)">测试</el-button>
          <el-button class="cp-btn" size="small" :type="row._status === 'running' ? 'danger' : 'success'" @click="handleToggle(row)">
            {{ row._status === 'running' ? '停止' : '启动' }}
          </el-button>
          <el-button class="cp-btn" size="small" @click="openDialog(row)">编辑</el-button>
          <el-button class="cp-btn cp-btn-pink" size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="display: flex; justify-content: center; margin-top: 16px;">
      <el-pagination v-model:current-page="page" :page-size="20" :total="total" layout="prev, pager, next" @current-change="fetchData" />
    </div>

    <!-- 添加/编辑 -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑实例' : '添加实例'" width="560px" class="cyber-dialog">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="实例名称" prop="name">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="数据库类型" prop="db_type">
          <el-select v-model="form.db_type" style="width: 100%;">
            <el-option label="MySQL" value="mysql" />
            <el-option label="PostgreSQL" value="postgresql" />
          </el-select>
        </el-form-item>
        <el-form-item label="主机地址" prop="host">
          <el-input v-model="form.host" placeholder="10.0.0.x" />
        </el-form-item>
        <el-form-item label="端口" prop="port">
          <el-input-number v-model="form.port" :min="1" :max="65535" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="管理员用户" prop="admin_user">
          <el-input v-model="form.admin_user" />
        </el-form-item>
        <el-form-item label="管理员密码">
          <el-input v-model="form.admin_password" type="password" show-password :placeholder="isEdit ? '留空不修改' : ''" />
        </el-form-item>
        <el-divider content-position="left">SSH (启停服务用)</el-divider>
        <el-form-item label="SSH主机">
          <el-input v-model="form.ssh_host" placeholder="留空则与数据库主机相同" />
        </el-form-item>
        <el-form-item label="SSH端口">
          <el-input-number v-model="form.ssh_port" :min="1" :max="65535" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="SSH用户">
          <el-input v-model="form.ssh_user" />
        </el-form-item>
        <el-form-item label="SSH密码">
          <el-input v-model="form.ssh_password" type="password" show-password :placeholder="isEdit ? '留空不修改' : ''" />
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
import { ElMessage, ElMessageBox } from 'element-plus'
import { dbInstanceApi } from '@/api/database'
import { useCrudTable } from '@/composables/useCrudTable'

const {
  tableData, total, page, searchText, dialogVisible, isEdit, editId,
  formRef, submitLoading, selectedRows, onSelectionChange,
  fetchData: _fetchData, openDialog: _openDialog, handleDelete, handleBatchDelete,
} = useCrudTable(dbInstanceApi, { itemLabel: '实例', labelField: 'name' })

const form = reactive({
  name: '', db_type: 'mysql', host: '', port: 3306,
  admin_user: 'root', admin_password: '',
  ssh_host: '', ssh_port: 22, ssh_user: 'root', ssh_password: '',
  description: '',
})
const rules = {
  name: [{ required: true, message: '请输入实例名', trigger: 'blur' }],
  host: [{ required: true, message: '请输入主机地址', trigger: 'blur' }],
  port: [{ required: true, message: '请输入端口', trigger: 'blur' }],
  admin_user: [{ required: true, message: '请输入管理员用户', trigger: 'blur' }],
}

const fetchData = async () => {
  await _fetchData()
  // 异步获取每个实例状态
  tableData.value.forEach(row => {
    row._status = 'loading'
    row._threads = null
    row._maxConn = null
    dbInstanceApi.status(row.id).then(res => {
      if (res.data.running) {
        row._status = 'running'
        row._threads = res.data.threads_connected
        row._maxConn = res.data.max_connections
      } else {
        row._status = 'stopped'
      }
    }).catch(() => { row._status = 'stopped' })
  })
}

const openDialog = (row) => {
  _openDialog(row)
  if (row) {
    Object.assign(form, {
      name: row.name, db_type: row.db_type, host: row.host, port: row.port,
      admin_user: row.admin_user, admin_password: '',
      ssh_host: row.ssh_host || '', ssh_port: row.ssh_port || 22,
      ssh_user: row.ssh_user || 'root', ssh_password: '',
      description: row.description || '',
    })
  } else {
    Object.assign(form, {
      name: '', db_type: 'mysql', host: '', port: 3306,
      admin_user: 'root', admin_password: '',
      ssh_host: '', ssh_port: 22, ssh_user: 'root', ssh_password: '',
      description: '',
    })
  }
}

const handleSubmit = async () => {
  await formRef.value.validate()
  submitLoading.value = true
  try {
    const data = { ...form }
    if (isEdit.value) {
      if (!data.admin_password) delete data.admin_password
      if (!data.ssh_password) delete data.ssh_password
      await dbInstanceApi.update(editId.value, data)
    } else {
      await dbInstanceApi.create(data)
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
    const res = await dbInstanceApi.testConnection(row.id)
    ElMessage.success(`连接成功 - ${res.data.version}`)
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '连接失败')
  }
}

const handleToggle = (row) => {
  const action = row._status === 'running' ? 'stop' : 'start'
  const label = action === 'stop' ? '停止' : '启动'
  ElMessageBox.confirm(`确定${label}数据库 "${row.name}" ?`, '确认操作', { type: 'warning' })
    .then(async () => {
      try {
        const fn = action === 'stop' ? dbInstanceApi.stop : dbInstanceApi.start
        await fn(row.id)
        ElMessage.success(`${label}成功`)
        setTimeout(fetchData, 2000)
      } catch (e) {
        ElMessage.error(e.response?.data?.message || `${label}失败`)
      }
    }).catch(() => {})
}

onMounted(fetchData)
</script>

<style scoped>
.page-wrapper { min-height: 100%; }
.instance-link { color: #00F0FF; text-decoration: none; font-weight: 600; }
.instance-link:hover { text-decoration: underline; }
</style>
