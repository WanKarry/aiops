<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// INVENTORIES</h2>
      <div style="display: flex; gap: 8px; flex-wrap: wrap;">
        <el-button class="cp-btn cp-btn-pink" :disabled="!selectedRows.length" @click="handleBatchDelete">
          批量删除 ({{ selectedRows.length }})
        </el-button>
        <el-button class="cp-btn cp-btn-purple" @click="showCmdbDialog = true">从CMDB生成</el-button>
        <el-button class="cp-btn" @click="openDialog()">+ NEW INVENTORY</el-button>
      </div>
    </div>

    <div class="search-bar">
      <el-input v-model="searchText" placeholder="搜索清单名称..." prefix-icon="Search" style="width: 300px;" clearable @input="fetchData" />
    </div>

    <el-table :data="tableData" class="cp-card" stripe @selection-change="onSelectionChange">
      <el-table-column type="selection" width="50" />
      <el-table-column prop="name" label="清单名称" min-width="150" />
      <el-table-column label="来源" width="120">
        <template #default="{ row }">
          <el-tag :type="row.source_type === 'cmdb' ? 'warning' : row.source_type === 'sync' ? 'success' : ''" size="small">{{ row.source_type_display }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="ansible_host_name" label="关联节点" width="140" />
      <el-table-column prop="description" label="描述" min-width="180" show-overflow-tooltip />
      <el-table-column label="操作" width="300" fixed="right">
        <template #default="{ row }">
          <div style="display: flex; flex-wrap: nowrap; gap: 4px;">
            <el-button class="cp-btn" size="small" @click="openViewDialog(row)">查看</el-button>
            <el-button class="cp-btn cp-btn-purple" size="small" @click="openSyncDialog(row)">同步</el-button>
            <el-button class="cp-btn" size="small" @click="openDialog(row)">编辑</el-button>
            <el-button class="cp-btn cp-btn-pink" size="small" @click="handleDelete(row)">删除</el-button>
          </div>
        </template>
      </el-table-column>
    </el-table>

    <div style="margin-top: 20px; display: flex; justify-content: flex-end;">
      <el-pagination v-model:current-page="page" :page-size="20" :total="total" layout="total, prev, pager, next" @current-change="fetchData" />
    </div>

    <!-- Edit/Create Dialog -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑清单' : '新建清单'" width="650px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="名称" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="来源类型">
          <el-select v-model="form.source_type" style="width: 100%;">
            <el-option label="手动编写" value="manual" />
            <el-option label="从主机同步" value="sync" />
            <el-option label="从CMDB生成" value="cmdb" />
          </el-select>
        </el-form-item>
        <el-form-item label="清单内容">
          <el-input v-model="form.content" type="textarea" :rows="12" placeholder="[webservers]&#10;192.168.1.10 ansible_user=root&#10;192.168.1.11 ansible_user=root" style="font-family: 'Fira Code', monospace;" />
        </el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button class="cp-btn" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- View Dialog -->
    <el-dialog v-model="viewDialogVisible" title="查看清单内容" width="650px">
      <pre class="inventory-preview">{{ viewContent }}</pre>
    </el-dialog>

    <!-- Sync Dialog -->
    <el-dialog v-model="syncDialogVisible" title="从远程主机同步 /etc/ansible/hosts" width="450px">
      <el-form label-width="100px">
        <el-form-item label="Ansible节点">
          <el-select v-model="syncAnsibleHostId" placeholder="选择节点..." style="width: 100%;" filterable>
            <el-option v-for="h in allAnsibleHosts" :key="h.id" :label="`${h.name} (${h.ip_address})`" :value="h.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="syncDialogVisible = false">取消</el-button>
        <el-button class="cp-btn" :loading="syncLoading" @click="handleSync">同步</el-button>
      </template>
    </el-dialog>

    <!-- CMDB Generate Dialog -->
    <el-dialog v-model="showCmdbDialog" title="从CMDB主机组生成清单" width="450px">
      <el-form label-width="100px">
        <el-form-item label="清单名称"><el-input v-model="cmdbName" placeholder="从CMDB生成" /></el-form-item>
        <el-form-item label="选择主机组">
          <el-select v-model="cmdbGroupIds" multiple placeholder="不选则使用全部" style="width: 100%;" filterable>
            <el-option v-for="g in allCmdbGroups" :key="g.id" :label="g.name" :value="g.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCmdbDialog = false">取消</el-button>
        <el-button class="cp-btn" :loading="cmdbLoading" @click="handleGenerateFromCMDB">生成</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getInventories, createInventory, updateInventory, deleteInventory,
  batchDeleteInventories, syncInventory, generateInventoryFromCMDB,
  getAllAnsibleHosts,
} from '@/api/ansible'
import { getAllHostGroups } from '@/api/cmdb'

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
const onSelectionChange = (rows) => { selectedRows.value = rows }

const viewDialogVisible = ref(false)
const viewContent = ref('')

const syncDialogVisible = ref(false)
const syncInventoryId = ref(null)
const syncAnsibleHostId = ref(null)
const syncLoading = ref(false)
const allAnsibleHosts = ref([])

const showCmdbDialog = ref(false)
const cmdbName = ref('从CMDB生成')
const cmdbGroupIds = ref([])
const cmdbLoading = ref(false)
const allCmdbGroups = ref([])

const form = reactive({ name: '', source_type: 'manual', content: '', description: '' })
const rules = { name: [{ required: true, message: '请输入名称', trigger: 'blur' }] }

const fetchData = async () => {
  const res = await getInventories({ page: page.value, search: searchText.value })
  tableData.value = res.data.results
  total.value = res.data.count
}

const openDialog = (row) => {
  isEdit.value = !!row
  editId.value = row?.id || null
  Object.assign(form, {
    name: row?.name || '', source_type: row?.source_type || 'manual',
    content: row?.content || '', description: row?.description || '',
  })
  dialogVisible.value = true
}

const handleSubmit = async () => {
  await formRef.value.validate()
  submitLoading.value = true
  try {
    if (isEdit.value) await updateInventory(editId.value, { ...form })
    else await createInventory({ ...form })
    ElMessage.success(isEdit.value ? '更新成功' : '创建成功')
    dialogVisible.value = false
    fetchData()
  } finally { submitLoading.value = false }
}

const handleDelete = async (row) => {
  await ElMessageBox.confirm(`确认删除 ${row.name}？`, '删除确认', { type: 'warning' })
  await deleteInventory(row.id)
  ElMessage.success('删除成功')
  fetchData()
}

const handleBatchDelete = async () => {
  await ElMessageBox.confirm(`确认删除选中的 ${selectedRows.value.length} 项？`, '批量删除', { type: 'warning' })
  await batchDeleteInventories(selectedRows.value.map(r => r.id))
  ElMessage.success('批量删除成功')
  fetchData()
}

const openViewDialog = (row) => {
  viewContent.value = row.content || '(空)'
  viewDialogVisible.value = true
}

const openSyncDialog = async (row) => {
  syncInventoryId.value = row.id
  syncAnsibleHostId.value = row.ansible_host || null
  const res = await getAllAnsibleHosts()
  allAnsibleHosts.value = res.data
  syncDialogVisible.value = true
}

const handleSync = async () => {
  if (!syncAnsibleHostId.value) return ElMessage.warning('请选择节点')
  syncLoading.value = true
  try {
    await syncInventory(syncInventoryId.value, { ansible_host_id: syncAnsibleHostId.value })
    ElMessage.success('同步成功')
    syncDialogVisible.value = false
    fetchData()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '同步失败')
  } finally { syncLoading.value = false }
}

const handleGenerateFromCMDB = async () => {
  cmdbLoading.value = true
  try {
    await generateInventoryFromCMDB({ name: cmdbName.value || '从CMDB生成', group_ids: cmdbGroupIds.value })
    ElMessage.success('生成成功')
    showCmdbDialog.value = false
    fetchData()
  } catch (e) {
    ElMessage.error('生成失败')
  } finally { cmdbLoading.value = false }
}

onMounted(async () => {
  fetchData()
  try { const res = await getAllHostGroups(); allCmdbGroups.value = res.data } catch {}
})
</script>

<style scoped>
.inventory-preview {
  background: #0a0616;
  color: #00F0FF;
  padding: 16px;
  border-radius: 10px;
  border: 1.5px solid #2a1850;
  font-family: 'Fira Code', 'Consolas', monospace;
  font-size: 13px;
  max-height: 400px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
