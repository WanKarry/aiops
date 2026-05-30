<template>
  <div>
    <div class="page-header">
      <h2 class="glitch-text">Docker 主机配置</h2>
      <el-button class="cp-btn" @click="openAdd">+ 添加主机</el-button>
    </div>

    <div class="cp-card" style="padding: 16px;">
      <el-table :data="hosts" stripe v-loading="loading" size="small">
        <el-table-column prop="name" label="主机名称" width="140" />
        <el-table-column prop="ip" label="IP地址" width="140" />
        <el-table-column prop="ssh_port" label="SSH端口" width="80" />
        <el-table-column prop="ssh_user" label="用户名" width="80" />
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '启用' : '禁用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="240">
          <template #default="{ row }">
            <el-button size="small" class="cp-btn cp-btn-purple" :loading="testingId === row.id" @click="handleTest(row)">测试</el-button>
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" plain @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="editId ? '编辑主机' : '添加主机'" width="450px" destroy-on-close>
      <el-form :model="form" label-width="90px">
        <el-form-item label="主机名称">
          <el-input v-model="form.name" placeholder="docker01" />
        </el-form-item>
        <el-form-item label="IP地址">
          <el-input v-model="form.ip" placeholder="10.0.0.101" />
        </el-form-item>
        <el-form-item label="SSH端口">
          <el-input-number v-model="form.ssh_port" :min="1" :max="65535" />
        </el-form-item>
        <el-form-item label="用户名">
          <el-input v-model="form.ssh_user" placeholder="root" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.ssh_password" type="password" show-password :placeholder="editId ? '留空不修改' : '密码'" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button class="cp-btn" :loading="saving" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { dockerHostApi } from '@/api/docker'

const loading = ref(false)
const hosts = ref([])
const dialogVisible = ref(false)
const editId = ref(null)
const saving = ref(false)
const testingId = ref(null)
const form = ref({ name: '', ip: '', ssh_port: 22, ssh_user: 'root', ssh_password: '' })

const fetchHosts = async () => {
  loading.value = true
  try {
    const res = await dockerHostApi.list()
    hosts.value = res.data.results || res.data
  } catch {}
  loading.value = false
}

const openAdd = () => {
  editId.value = null
  form.value = { name: '', ip: '', ssh_port: 22, ssh_user: 'root', ssh_password: '' }
  dialogVisible.value = true
}

const openEdit = (row) => {
  editId.value = row.id
  form.value = { name: row.name, ip: row.ip, ssh_port: row.ssh_port, ssh_user: row.ssh_user, ssh_password: '' }
  dialogVisible.value = true
}

const handleSave = async () => {
  if (!form.value.name || !form.value.ip) {
    ElMessage.warning('请填写主机名称和IP')
    return
  }
  saving.value = true
  try {
    const data = { ...form.value }
    if (editId.value && !data.ssh_password) delete data.ssh_password
    if (editId.value) {
      await dockerHostApi.update(editId.value, data)
    } else {
      await dockerHostApi.create(data)
    }
    ElMessage.success('保存成功')
    dialogVisible.value = false
    fetchHosts()
  } catch (e) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  }
  saving.value = false
}

const handleTest = async (row) => {
  testingId.value = row.id
  try {
    const res = await dockerHostApi.test(row.id)
    ElMessage.success(`${row.name} 连接成功 | Docker ${res.data.docker_version}`)
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '连接失败')
  }
  testingId.value = null
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(`确定删除主机 ${row.name}？`, '删除', { type: 'error' })
    await dockerHostApi.delete(row.id)
    ElMessage.success('已删除')
    fetchHosts()
  } catch {}
}

onMounted(fetchHosts)
</script>
