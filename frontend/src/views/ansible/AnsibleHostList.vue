<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// ANSIBLE HOSTS</h2>
      <div style="display: flex; gap: 8px;">
        <el-button class="cp-btn cp-btn-pink" :disabled="!selectedRows.length" @click="handleBatchDelete">
          批量删除 ({{ selectedRows.length }})
        </el-button>
        <el-button class="cp-btn" @click="openDialog()">+ NEW HOST</el-button>
      </div>
    </div>

    <div class="search-bar">
      <el-input v-model="searchText" placeholder="搜索名称/IP..." prefix-icon="Search" style="width: 300px;" clearable @input="fetchData" />
    </div>

    <el-table :data="tableData" class="cp-card" stripe @selection-change="onSelectionChange">
      <el-table-column type="selection" width="50" />
      <el-table-column prop="name" label="名称" min-width="130" />
      <el-table-column prop="ip_address" label="IP地址" width="150" />
      <el-table-column prop="port" label="端口" width="80" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 'online' ? 'success' : 'danger'" size="small">{{ row.status_display }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="ansible_path" label="Ansible路径" min-width="180" />
      <el-table-column prop="description" label="描述" min-width="150" show-overflow-tooltip />
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{ row }">
          <div style="display: flex; flex-wrap: nowrap; gap: 4px;">
            <el-button class="cp-btn" size="small" @click="handleTest(row)">测试</el-button>
            <el-button class="cp-btn" size="small" @click="openDialog(row)">编辑</el-button>
            <el-button class="cp-btn cp-btn-pink" size="small" @click="handleDelete(row)">删除</el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>

    <div style="margin-top: 20px; display: flex; justify-content: flex-end;">
      <el-pagination v-model:current-page="page" :page-size="20" :total="total" layout="total, prev, pager, next" @current-change="fetchData" />
    </div>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑Ansible节点' : '新建Ansible节点'" width="550px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-row :gutter="16">
          <el-col :span="16"><el-form-item label="IP地址" prop="ip_address"><el-input v-model="form.ip_address" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="端口"><el-input v-model.number="form.port" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="SSH用户"><el-input v-model="form.ssh_user" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="SSH密码"><el-input v-model="form.ssh_password" type="password" show-password :placeholder="isEdit ? '留空不修改' : ''" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="SSH私钥"><el-input v-model="form.ssh_key" type="textarea" :rows="3" placeholder="粘贴SSH私钥（可选）" /></el-form-item>
        <el-form-item label="Ansible路径"><el-input v-model="form.ansible_path" /></el-form-item>
        <el-form-item label="Playbook路径"><el-input v-model="form.playbook_path" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button class="cp-btn" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { ansibleHostApi, testAnsibleHost } from '@/api/ansible'
import { useCrudTable } from '@/composables/useCrudTable'

const crud = useCrudTable(ansibleHostApi, { itemLabel: 'Ansible节点' })
const { tableData, total, page, searchText, dialogVisible, isEdit, formRef, submitLoading, selectedRows, onSelectionChange, fetchData, handleDelete, handleBatchDelete } = crud

const form = reactive({
  name: '', ip_address: '', port: 22, ssh_user: 'root',
  ssh_password: '', ssh_key: '', ansible_path: '/usr/local/bin/ansible',
  playbook_path: '/usr/local/bin/ansible-playbook', description: '',
})

const rules = {
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
  ip_address: [{ required: true, message: '请输入IP地址', trigger: 'blur' }],
}

const openDialog = (row) => {
  Object.assign(form, {
    name: row?.name || '', ip_address: row?.ip_address || '', port: row?.port || 22,
    ssh_user: row?.ssh_user || 'root', ssh_password: '', ssh_key: '',
    ansible_path: row?.ansible_path || '/usr/bin/ansible',
    playbook_path: row?.playbook_path || '/usr/bin/ansible-playbook',
    description: row?.description || '',
  })
  crud.openDialog(row)
}

const handleSubmit = () => crud.handleSubmit(form, {
  transformData: (data) => {
    if (crud.isEdit.value && !data.ssh_password) delete data.ssh_password
    if (crud.isEdit.value && !data.ssh_key) delete data.ssh_key
    return data
  },
})

const handleTest = async (row) => {
  try {
    await testAnsibleHost(row.id)
    ElMessage.success('连接成功')
    fetchData()
  } catch (e) {
    ElMessage.error(e.response?.data?.message || '连接失败')
  }
}

onMounted(fetchData)
</script>
