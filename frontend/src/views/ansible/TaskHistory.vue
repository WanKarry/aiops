<template>
  <div class="page-wrapper">
    <div class="page-header">
      <h2>// TASK HISTORY</h2>
      <div style="display: flex; gap: 8px;">
        <el-button class="cp-btn cp-btn-pink" :disabled="!selectedRows.length" @click="handleBatchDelete">
          批量删除 ({{ selectedRows.length }})
        </el-button>
      </div>
    </div>

    <div class="search-bar">
      <el-select v-model="taskTypeFilter" placeholder="全部类型" clearable style="width: 140px;" @change="fetchData">
        <el-option label="Ad-Hoc" value="adhoc" />
        <el-option label="Playbook" value="playbook" />
      </el-select>
      <el-select v-model="statusFilter" placeholder="全部状态" clearable style="width: 140px;" @change="fetchData">
        <el-option label="等待中" value="pending" />
        <el-option label="执行中" value="running" />
        <el-option label="成功" value="success" />
        <el-option label="失败" value="failed" />
      </el-select>
    </div>

    <el-table :data="tableData" class="cp-card" stripe @selection-change="onSelectionChange">
      <el-table-column type="selection" width="50" />
      <el-table-column label="类型" width="100">
        <template #default="{ row }">
          <el-tag :type="row.task_type === 'playbook' ? 'warning' : ''" size="small">{{ row.task_type_display }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ row.status_display }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="ansible_host_name" label="Ansible节点" width="130" show-overflow-tooltip />
      <el-table-column prop="credential_name" label="凭据" width="120" show-overflow-tooltip />
      <el-table-column prop="inventory_name" label="清单" width="120" show-overflow-tooltip />
      <el-table-column prop="module" label="模块" width="90" />
      <el-table-column prop="args" label="参数/Playbook" min-width="180" show-overflow-tooltip>
        <template #default="{ row }">
          {{ row.task_type === 'adhoc' ? row.args : row.playbook_name }}
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="170">
        <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
      </el-table-column>
      <el-table-column label="操作" width="80" fixed="right">
        <template #default="{ row }">
          <el-button class="cp-btn" size="small" @click="viewOutput(row)">查看</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div style="margin-top: 20px; display: flex; justify-content: flex-end;">
      <el-pagination v-model:current-page="page" :page-size="20" :total="total" layout="total, prev, pager, next" @current-change="fetchData" />
    </div>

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
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getExecutions, getExecution, batchDeleteExecutions } from '@/api/ansible'

const tableData = ref([])
const page = ref(1)
const total = ref(0)
const taskTypeFilter = ref('')
const statusFilter = ref('')
const selectedRows = ref([])
const onSelectionChange = (rows) => { selectedRows.value = rows }
const outputVisible = ref(false)
const currentTask = ref(null)

const statusType = (s) => {
  if (s === 'success') return 'success'
  if (s === 'failed') return 'danger'
  if (s === 'running') return 'warning'
  return 'info'
}

const fetchData = async () => {
  const params = { page: page.value }
  if (taskTypeFilter.value) params.task_type = taskTypeFilter.value
  if (statusFilter.value) params.status = statusFilter.value
  const res = await getExecutions(params)
  tableData.value = res.data.results
  total.value = res.data.count
}

const viewOutput = async (row) => {
  const res = await getExecution(row.id)
  currentTask.value = res.data
  outputVisible.value = true
}

const refreshOutput = async () => {
  if (!currentTask.value) return
  const res = await getExecution(currentTask.value.id)
  currentTask.value = res.data
}

const handleBatchDelete = async () => {
  await ElMessageBox.confirm(`确认删除选中的 ${selectedRows.value.length} 条记录？`, '批量删除', { type: 'warning' })
  await batchDeleteExecutions(selectedRows.value.map(r => r.id))
  ElMessage.success('批量删除成功')
  fetchData()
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
