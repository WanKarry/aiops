<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// CREDENTIALS</h2>
      <div style="display: flex; gap: 8px;">
        <el-button class="cp-btn cp-btn-pink" :disabled="!selectedRows.length" @click="handleBatchDelete">
          批量删除 ({{ selectedRows.length }})
        </el-button>
        <el-button class="cp-btn" @click="openDialog()">+ NEW CREDENTIAL</el-button>
      </div>
    </div>

    <div class="search-bar">
      <el-input v-model="searchText" placeholder="搜索凭据名称..." prefix-icon="Search" style="width: 300px;" clearable @input="fetchData" />
    </div>

    <el-table :data="tableData" class="cp-card" stripe @selection-change="onSelectionChange">
      <el-table-column type="selection" width="50" />
      <el-table-column prop="name" label="凭据名称" min-width="150" />
      <el-table-column label="类型" width="100">
        <template #default="{ row }">
          <el-tag :type="row.credential_type === 'key' ? 'warning' : ''" size="small">{{ row.type_display }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="username" label="用户名" width="120" />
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

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑凭据' : '新建凭据'" width="500px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="类型">
          <el-select v-model="form.credential_type" style="width: 100%;">
            <el-option label="密码" value="password" />
            <el-option label="密钥" value="key" />
          </el-select>
        </el-form-item>
        <el-form-item label="用户名"><el-input v-model="form.username" /></el-form-item>
        <el-form-item v-if="form.credential_type === 'password'" label="密码">
          <el-input v-model="form.password" type="password" show-password :placeholder="isEdit ? '留空不修改' : ''" />
        </el-form-item>
        <el-form-item v-if="form.credential_type === 'key'" label="私钥">
          <el-input v-model="form.private_key" type="textarea" :rows="5" placeholder="粘贴SSH私钥" />
        </el-form-item>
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
import { credentialApi } from '@/api/ansible'
import { useCrudTable } from '@/composables/useCrudTable'

const crud = useCrudTable(credentialApi, { itemLabel: '凭据' })
const { tableData, total, page, searchText, dialogVisible, isEdit, formRef, submitLoading, selectedRows, onSelectionChange, fetchData, handleDelete, handleBatchDelete } = crud

const form = reactive({ name: '', credential_type: 'password', username: 'root', password: '', private_key: '', description: '' })
const rules = { name: [{ required: true, message: '请输入名称', trigger: 'blur' }] }

const openDialog = (row) => {
  Object.assign(form, {
    name: row?.name || '', credential_type: row?.credential_type || 'password',
    username: row?.username || 'root', password: '', private_key: '',
    description: row?.description || '',
  })
  crud.openDialog(row)
}

const handleSubmit = () => crud.handleSubmit(form, {
  transformData: (data) => {
    if (crud.isEdit.value && !data.password) delete data.password
    if (crud.isEdit.value && !data.private_key) delete data.private_key
    return data
  },
})

onMounted(fetchData)
</script>
