<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// PLAYBOOKS</h2>
      <div style="display: flex; gap: 8px;">
        <el-button class="cp-btn cp-btn-pink" :disabled="!selectedRows.length" @click="handleBatchDelete">
          批量删除 ({{ selectedRows.length }})
        </el-button>
        <el-button class="cp-btn" @click="openDialog()">+ NEW PLAYBOOK</el-button>
      </div>
    </div>

    <div class="search-bar">
      <el-input v-model="searchText" placeholder="搜索Playbook名称..." prefix-icon="Search" style="width: 300px;" clearable @input="fetchData" />
      <el-select v-model="typeFilter" placeholder="全部类型" clearable style="width: 140px;" @change="fetchData">
        <el-option label="预设" value="preset" />
        <el-option label="自定义" value="custom" />
      </el-select>
    </div>

    <el-table :data="tableData" class="cp-card" stripe @selection-change="onSelectionChange">
      <el-table-column type="selection" width="50" />
      <el-table-column prop="name" label="名称" min-width="180" />
      <el-table-column label="类型" width="100">
        <template #default="{ row }">
          <el-tag :type="row.playbook_type === 'preset' ? 'warning' : ''" size="small">{{ row.type_display }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="description" label="描述" min-width="250" show-overflow-tooltip />
      <el-table-column prop="created_at" label="创建时间" width="180">
        <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
      </el-table-column>
      <el-table-column label="操作" width="300" fixed="right">
        <template #default="{ row }">
          <div style="display: flex; flex-wrap: nowrap; gap: 4px;">
            <el-button class="cp-btn cp-btn-purple" size="small" @click="openRunDialog(row)">执行</el-button>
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
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑Playbook' : '新建Playbook'" width="750px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-row :gutter="16">
          <el-col :span="16"><el-form-item label="名称" prop="name"><el-input v-model="form.name" /></el-form-item></el-col>
          <el-col :span="8">
            <el-form-item label="类型">
              <el-select v-model="form.playbook_type" style="width: 100%;">
                <el-option label="预设" value="preset" />
                <el-option label="自定义" value="custom" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="内容">
          <el-input
            v-model="form.content"
            type="textarea"
            :rows="18"
            placeholder="---&#10;- hosts: all&#10;  tasks:&#10;    - name: Example&#10;      shell: echo hello"
            style="font-family: 'Fira Code', monospace;"
          />
        </el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="2" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button class="cp-btn" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- Run Dialog -->
    <el-dialog v-model="runDialogVisible" title="执行Playbook" width="500px">
      <el-form label-width="100px">
        <el-form-item label="Playbook">
          <el-input :model-value="runPlaybookName" disabled />
        </el-form-item>
        <el-form-item label="Ansible节点">
          <el-select v-model="runForm.ansible_host_id" placeholder="选择节点..." style="width: 100%;" filterable>
            <el-option v-for="h in ansibleHosts" :key="h.id" :label="`${h.name} (${h.ip_address})`" :value="h.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="凭据">
          <el-select v-model="runForm.credential_id" placeholder="选择凭据..." style="width: 100%;" filterable>
            <el-option v-for="c in credentials" :key="c.id" :label="`${c.name} (${c.username})`" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="主机清单">
          <el-select v-model="runForm.inventory_id" placeholder="选择清单..." style="width: 100%;" filterable>
            <el-option v-for="i in inventories" :key="i.id" :label="i.name" :value="i.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="额外变量">
          <el-input v-model="runForm.extra_vars" placeholder="key=value (可选)" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="runDialogVisible = false">取消</el-button>
        <el-button class="cp-btn" :loading="runLoading" @click="handleRun">执行</el-button>
      </template>
    </el-dialog>

    <!-- Output Dialog -->
    <el-dialog v-model="outputVisible" title="执行输出" width="750px">
      <div class="output-status">
        状态：<el-tag :type="statusType(currentTask?.status)" size="small">{{ currentTask?.status_display }}</el-tag>
        <el-button v-if="currentTask?.status === 'running' || currentTask?.status === 'pending'" class="cp-btn" size="small" style="margin-left: 12px;" @click="refreshOutput">刷新</el-button>
      </div>
      <pre class="output-pre">{{ currentTask?.output || '(暂无输出)' }}</pre>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getPlaybooks, createPlaybook, updatePlaybook, deletePlaybook, batchDeletePlaybooks,
  getAllAnsibleHosts, getAllCredentials, getAllInventories,
  runPlaybook as runPlaybookApi, getExecution,
} from '@/api/ansible'

const searchText = ref('')
const typeFilter = ref('')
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

const form = reactive({ name: '', playbook_type: 'custom', content: '', description: '' })
const rules = { name: [{ required: true, message: '请输入名称', trigger: 'blur' }] }

const runDialogVisible = ref(false)
const runPlaybookId = ref(null)
const runPlaybookName = ref('')
const runLoading = ref(false)
const runForm = reactive({ ansible_host_id: null, credential_id: null, inventory_id: null, extra_vars: '' })
const ansibleHosts = ref([])
const credentials = ref([])
const inventories = ref([])

const outputVisible = ref(false)
const currentTask = ref(null)

const statusType = (s) => {
  if (s === 'success') return 'success'
  if (s === 'failed') return 'danger'
  if (s === 'running') return 'warning'
  return 'info'
}

const fetchData = async () => {
  const params = { page: page.value, search: searchText.value }
  if (typeFilter.value) params.type = typeFilter.value
  const res = await getPlaybooks(params)
  tableData.value = res.data.results
  total.value = res.data.count
}

const openDialog = (row) => {
  isEdit.value = !!row
  editId.value = row?.id || null
  Object.assign(form, {
    name: row?.name || '', playbook_type: row?.playbook_type || 'custom',
    content: row?.content || '', description: row?.description || '',
  })
  dialogVisible.value = true
}

const handleSubmit = async () => {
  await formRef.value.validate()
  submitLoading.value = true
  try {
    if (isEdit.value) await updatePlaybook(editId.value, { ...form })
    else await createPlaybook({ ...form })
    ElMessage.success(isEdit.value ? '更新成功' : '创建成功')
    dialogVisible.value = false
    fetchData()
  } finally { submitLoading.value = false }
}

const handleDelete = async (row) => {
  await ElMessageBox.confirm(`确认删除 ${row.name}？`, '删除确认', { type: 'warning' })
  await deletePlaybook(row.id)
  ElMessage.success('删除成功')
  fetchData()
}

const handleBatchDelete = async () => {
  await ElMessageBox.confirm(`确认删除选中的 ${selectedRows.value.length} 项？`, '批量删除', { type: 'warning' })
  await batchDeletePlaybooks(selectedRows.value.map(r => r.id))
  ElMessage.success('批量删除成功')
  fetchData()
}

const openRunDialog = async (row) => {
  runPlaybookId.value = row.id
  runPlaybookName.value = row.name
  Object.assign(runForm, { ansible_host_id: null, credential_id: null, inventory_id: null, extra_vars: '' })
  const [h, c, i] = await Promise.all([getAllAnsibleHosts(), getAllCredentials(), getAllInventories()])
  ansibleHosts.value = h.data
  credentials.value = c.data
  inventories.value = i.data
  runDialogVisible.value = true
}

const handleRun = async () => {
  if (!runForm.ansible_host_id || !runForm.credential_id || !runForm.inventory_id) {
    return ElMessage.warning('请选择节点、凭据和清单')
  }
  runLoading.value = true
  try {
    const res = await runPlaybookApi({ playbook_id: runPlaybookId.value, ...runForm })
    ElMessage.success('任务已提交')
    runDialogVisible.value = false
    // Auto-open output after delay
    setTimeout(async () => {
      const r = await getExecution(res.data.id)
      currentTask.value = r.data
      outputVisible.value = true
    }, 2000)
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '执行失败')
  } finally { runLoading.value = false }
}

const refreshOutput = async () => {
  if (!currentTask.value) return
  const res = await getExecution(currentTask.value.id)
  currentTask.value = res.data
}

onMounted(fetchData)
</script>

<style scoped>
.output-status { margin-bottom: 12px; }
.output-pre {
  background: #0a0616;
  color: #39FF14;
  padding: 16px;
  border-radius: 10px;
  border: 1.5px solid #2a1850;
  font-family: 'Fira Code', 'Consolas', monospace;
  font-size: 13px;
  max-height: 450px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
