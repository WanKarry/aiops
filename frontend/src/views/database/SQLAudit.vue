<template>
  <div class="sql-audit-page">
    <div class="page-header">
      <h2 class="glitch-text">SQL 审核</h2>
      <div style="display: flex; gap: 8px;">
        <el-button v-if="hasPerm('sql_audit_submit')" class="cp-btn" @click="showSubmitDialog">提交工单</el-button>
      </div>
    </div>

    <!-- 筛选 -->
    <div class="search-bar">
      <el-input v-model="searchText" placeholder="搜索标题/SQL/数据库..." style="width: 260px;" clearable @clear="fetchList" @keyup.enter="fetchList" />
      <el-select v-model="statusFilter" placeholder="状态筛选" clearable style="width: 140px;" @change="fetchList">
        <el-option label="待审核" value="pending" />
        <el-option label="已通过" value="approved" />
        <el-option label="已驳回" value="rejected" />
        <el-option label="已执行" value="executed" />
        <el-option label="执行失败" value="failed" />
      </el-select>
      <el-checkbox v-model="onlyMine" @change="fetchList" style="color: #aaa;">只看我的</el-checkbox>
      <el-button class="cp-btn" @click="fetchList">搜索</el-button>
    </div>

    <!-- 工单列表 -->
    <el-table :data="orders" stripe v-loading="loading" class="cp-card" style="width: 100%;">
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="title" label="标题" min-width="160" show-overflow-tooltip />
      <el-table-column prop="instance_name" label="实例" width="140" show-overflow-tooltip />
      <el-table-column prop="database" label="数据库" width="120" />
      <el-table-column prop="status_display" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)" size="small">{{ row.status_display }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="submitter_name" label="提交人" width="100" />
      <el-table-column prop="reviewer_name" label="审核人" width="100">
        <template #default="{ row }">{{ row.reviewer_name || '-' }}</template>
      </el-table-column>
      <el-table-column prop="created_at" label="提交时间" width="170">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="260" fixed="right">
        <template #default="{ row }">
          <el-button class="cp-btn" size="small" @click="viewDetail(row)">详情</el-button>
          <el-button v-if="row.status === 'pending' && hasPerm('sql_audit_review')" class="cp-btn cp-btn-purple" size="small" @click="handleApprove(row)">通过</el-button>
          <el-button v-if="row.status === 'pending' && hasPerm('sql_audit_review')" class="cp-btn cp-btn-pink" size="small" @click="handleReject(row)">驳回</el-button>
          <el-button v-if="row.status === 'approved' && hasPerm('sql_audit_execute')" class="cp-btn" size="small" @click="handleExecute(row)">执行</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div style="margin-top: 16px; display: flex; justify-content: flex-end;">
      <el-pagination
        v-model:current-page="page"
        :page-size="20"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="fetchList"
      />
    </div>

    <!-- 提交工单 Dialog -->
    <el-dialog v-model="submitVisible" title="提交SQL审核工单" width="640px" :close-on-click-modal="false">
      <el-form :model="submitForm" label-width="90px" :rules="submitRules" ref="submitFormRef">
        <el-form-item label="工单标题" prop="title">
          <el-input v-model="submitForm.title" placeholder="简要描述本次变更" />
        </el-form-item>
        <el-form-item label="目标实例" prop="instance">
          <el-select v-model="submitForm.instance" placeholder="选择数据库实例" style="width: 100%;" filterable @change="onInstanceChange">
            <el-option v-for="inst in instances" :key="inst.id" :label="`${inst.name} (${inst.host}:${inst.port})`" :value="inst.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="目标数据库" prop="database">
          <el-select v-model="submitForm.database" placeholder="选择数据库" style="width: 100%;" filterable :loading="dbLoading">
            <el-option v-for="db in databases" :key="db" :label="db" :value="db" />
          </el-select>
        </el-form-item>
        <el-form-item label="SQL语句" prop="sql_content">
          <el-input v-model="submitForm.sql_content" type="textarea" :rows="8" placeholder="输入需要审核的SQL语句..." style="font-family: 'Fira Code', 'Consolas', monospace;" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="submitVisible = false">取消</el-button>
        <el-button class="cp-btn" :loading="submitLoading" @click="doSubmit">提交</el-button>
      </template>
    </el-dialog>

    <!-- 详情 Dialog -->
    <el-dialog v-model="detailVisible" title="工单详情" width="700px">
      <div v-if="currentOrder" class="order-detail">
        <div class="detail-grid">
          <div class="d-item"><span class="d-label">工单ID</span><span class="d-val">#{{ currentOrder.id }}</span></div>
          <div class="d-item"><span class="d-label">标题</span><span class="d-val">{{ currentOrder.title }}</span></div>
          <div class="d-item"><span class="d-label">目标实例</span><span class="d-val">{{ currentOrder.instance_name }}</span></div>
          <div class="d-item"><span class="d-label">目标数据库</span><span class="d-val">{{ currentOrder.database }}</span></div>
          <div class="d-item"><span class="d-label">状态</span><span class="d-val"><el-tag :type="statusTagType(currentOrder.status)" size="small">{{ currentOrder.status_display }}</el-tag></span></div>
          <div class="d-item"><span class="d-label">提交人</span><span class="d-val">{{ currentOrder.submitter_name }}</span></div>
          <div class="d-item"><span class="d-label">审核人</span><span class="d-val">{{ currentOrder.reviewer_name || '-' }}</span></div>
          <div class="d-item"><span class="d-label">提交时间</span><span class="d-val">{{ formatTime(currentOrder.created_at) }}</span></div>
          <div class="d-item" v-if="currentOrder.review_time"><span class="d-label">审核时间</span><span class="d-val">{{ formatTime(currentOrder.review_time) }}</span></div>
          <div class="d-item" v-if="currentOrder.execute_time"><span class="d-label">执行时间</span><span class="d-val">{{ formatTime(currentOrder.execute_time) }}</span></div>
        </div>

        <div class="d-section">
          <div class="d-section-title neon-glow-blue">SQL 内容</div>
          <pre class="sql-block">{{ currentOrder.sql_content }}</pre>
        </div>

        <div class="d-section" v-if="currentOrder.review_comment">
          <div class="d-section-title neon-glow-pink">审核意见</div>
          <div class="review-comment">{{ currentOrder.review_comment }}</div>
        </div>

        <div class="d-section" v-if="currentOrder.execute_result">
          <div class="d-section-title neon-glow-purple">执行结果</div>
          <pre class="sql-block">{{ currentOrder.execute_result }}</pre>
        </div>
      </div>
      <template #footer>
        <div style="display: flex; gap: 8px; justify-content: flex-end;">
          <el-button v-if="currentOrder?.status === 'pending' && hasPerm('sql_audit_review')" class="cp-btn cp-btn-purple" @click="handleApprove(currentOrder)">通过</el-button>
          <el-button v-if="currentOrder?.status === 'pending' && hasPerm('sql_audit_review')" class="cp-btn cp-btn-pink" @click="handleReject(currentOrder)">驳回</el-button>
          <el-button v-if="currentOrder?.status === 'approved' && hasPerm('sql_audit_execute')" class="cp-btn" @click="handleExecute(currentOrder)">执行</el-button>
          <el-button @click="detailVisible = false">关闭</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { sqlAuditApi, dbInstanceApi } from '@/api/database'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const hasPerm = authStore.hasPerm

const orders = ref([])
const loading = ref(false)
const page = ref(1)
const total = ref(0)
const searchText = ref('')
const statusFilter = ref('')
const onlyMine = ref(false)

const submitVisible = ref(false)
const submitLoading = ref(false)
const submitFormRef = ref(null)
const submitForm = ref({ title: '', instance: null, database: '', sql_content: '' })
const submitRules = {
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
  instance: [{ required: true, message: '请选择实例', trigger: 'change' }],
  database: [{ required: true, message: '请选择数据库', trigger: 'change' }],
  sql_content: [{ required: true, message: '请输入SQL语句', trigger: 'blur' }],
}

const instances = ref([])
const databases = ref([])
const dbLoading = ref(false)

const detailVisible = ref(false)
const currentOrder = ref(null)

const fetchList = async () => {
  loading.value = true
  try {
    const params = { page: page.value }
    if (searchText.value) params.search = searchText.value
    if (statusFilter.value) params.status = statusFilter.value
    if (onlyMine.value) params.mine = '1'
    const res = await sqlAuditApi.list(params)
    orders.value = res.data.results
    total.value = res.data.count
  } catch { /* handled by interceptor */ }
  loading.value = false
}

const fetchInstances = async () => {
  try {
    const res = await dbInstanceApi.all()
    instances.value = res.data
  } catch { /* ignore */ }
}

const onInstanceChange = async (instId) => {
  submitForm.value.database = ''
  databases.value = []
  if (!instId) return
  dbLoading.value = true
  try {
    const res = await dbInstanceApi.databases(instId)
    const list = res.data.results || res.data
    databases.value = (Array.isArray(list) ? list : []).map(d => d.name || d.Database || d)
  } catch { /* ignore */ }
  dbLoading.value = false
}

const showSubmitDialog = () => {
  submitForm.value = { title: '', instance: null, database: '', sql_content: '' }
  databases.value = []
  submitVisible.value = true
}

const doSubmit = async () => {
  await submitFormRef.value.validate()
  submitLoading.value = true
  try {
    await sqlAuditApi.create(submitForm.value)
    ElMessage.success('工单已提交，等待审核')
    submitVisible.value = false
    fetchList()
  } catch { /* handled */ }
  submitLoading.value = false
}

const viewDetail = (row) => {
  currentOrder.value = row
  detailVisible.value = true
}

const handleApprove = (row) => {
  ElMessageBox.prompt('审核意见（可选）', '通过审核', {
    inputValue: '',
    confirmButtonText: '通过',
  }).then(async ({ value }) => {
    await sqlAuditApi.approve(row.id, { comment: value || '' })
    ElMessage.success('已通过')
    fetchList()
    if (detailVisible.value) detailVisible.value = false
  }).catch(() => {})
}

const handleReject = (row) => {
  ElMessageBox.prompt('请填写驳回原因', '驳回工单', {
    inputValue: '',
    confirmButtonText: '驳回',
    inputValidator: (v) => !!v?.trim() || '必须填写驳回原因',
  }).then(async ({ value }) => {
    await sqlAuditApi.reject(row.id, { comment: value })
    ElMessage.success('已驳回')
    fetchList()
    if (detailVisible.value) detailVisible.value = false
  }).catch(() => {})
}

const handleExecute = (row) => {
  ElMessageBox.confirm(`确认执行工单 #${row.id}「${row.title}」的SQL？执行后不可撤销。`, '确认执行', {
    type: 'warning',
    confirmButtonText: '执行',
  }).then(async () => {
    try {
      const res = await sqlAuditApi.execute(row.id)
      ElMessage.success('执行成功')
      if (res.data.result) {
        currentOrder.value = { ...row, status: 'executed', status_display: '已执行', execute_result: res.data.result, execute_time: new Date().toISOString() }
        detailVisible.value = true
      }
      fetchList()
    } catch (e) {
      ElMessage.error(e.response?.data?.error || '执行失败')
      fetchList()
    }
  }).catch(() => {})
}

const statusTagType = (status) => {
  const map = { pending: 'warning', approved: 'success', rejected: 'danger', executed: 'info', failed: 'danger' }
  return map[status] || ''
}

const formatTime = (t) => {
  if (!t) return '-'
  return new Date(t).toLocaleString('zh-CN')
}

onMounted(() => {
  fetchList()
  fetchInstances()
})
</script>

<style scoped>
.sql-audit-page {
  padding: 0;
}

.order-detail {
  color: #ccc;
}

.detail-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 24px;
  margin-bottom: 20px;
}

.d-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.d-label {
  color: #888;
  font-size: 13px;
  min-width: 70px;
  flex-shrink: 0;
}

.d-val {
  color: #eee;
  font-size: 13px;
  font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif;
}

.d-section {
  margin-top: 16px;
}

.d-section-title {
  font-family: var(--cp-font-title);
  font-size: 14px;
  font-weight: 600;
  letter-spacing: 1px;
  margin-bottom: 8px;
}

.sql-block {
  background: #0a0616;
  border: 1px solid #2a1850;
  border-radius: 8px;
  padding: 14px;
  color: #39FF14;
  font-family: 'Fira Code', 'Consolas', monospace;
  font-size: 13px;
  line-height: 1.6;
  max-height: 300px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
  margin: 0;
}

.review-comment {
  background: #0a0616;
  border: 1px solid #2a1850;
  border-radius: 8px;
  padding: 12px;
  color: #FF00E5;
  font-size: 13px;
  font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif;
}
</style>
