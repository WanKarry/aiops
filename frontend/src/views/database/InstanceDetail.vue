<template>
  <div class="page-wrapper">
    <div class="page-header">
      <div>
        <h2 style="margin-bottom: 4px;">// {{ instance?.name || '...' }}</h2>
        <div style="color: #888; font-size: 13px;">{{ instance?.db_type?.toUpperCase() }} · {{ instance?.host }}:{{ instance?.port }}</div>
      </div>
      <div style="display: flex; gap: 8px; align-items: center;">
        <el-tag :type="statusInfo.running ? 'success' : 'danger'" size="small">
          {{ statusInfo.running ? '运行中' : '已停止' }}
        </el-tag>
        <el-button class="cp-btn" size="small" @click="handleRestart">重启</el-button>
        <el-button class="cp-btn" size="small" @click="$router.push('/database/instances')">返回列表</el-button>
      </div>
    </div>

    <!-- 状态概览 -->
    <div v-if="statusInfo.running" class="status-cards">
      <div class="s-card">
        <div class="s-val">{{ statusInfo.version }}</div>
        <div class="s-label">版本</div>
      </div>
      <div class="s-card">
        <div class="s-val">{{ formatUptime(statusInfo.uptime) }}</div>
        <div class="s-label">运行时间</div>
      </div>
      <div class="s-card">
        <div class="s-val">{{ statusInfo.threads_connected }} / {{ statusInfo.max_connections }}</div>
        <div class="s-label">连接数</div>
      </div>
      <div class="s-card">
        <div class="s-val">{{ statusInfo.slow_queries }}</div>
        <div class="s-label">慢查询</div>
      </div>
    </div>

    <el-tabs v-model="activeTab" class="cyber-tabs" @tab-change="onTabChange">
      <!-- 数据库列表 -->
      <el-tab-pane label="数据库" name="databases">
        <div style="margin-bottom: 12px; display: flex; gap: 8px;">
          <el-button class="cp-btn" @click="showCreateDbDialog = true">+ 新建数据库</el-button>
          <el-button class="cp-btn" size="small" @click="fetchDatabases">刷新</el-button>
        </div>
        <el-table :data="databases" class="cyber-table" stripe v-loading="dbLoading">
          <el-table-column prop="name" label="数据库名" min-width="200">
            <template #default="{ row }">
              <span class="db-link" @click="enterDatabase(row.name)">{{ row.name }}</span>
            </template>
          </el-table-column>
          <el-table-column label="表数量" width="100" prop="table_count" />
          <el-table-column label="大小" width="120">
            <template #default="{ row }">{{ formatSize(row.size_bytes) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button v-if="row.name !== 'mysql'" class="cp-btn cp-btn-pink" size="small" @click="handleDropDb(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>

        <el-dialog v-model="showCreateDbDialog" title="新建数据库" width="450px" class="cyber-dialog">
          <el-form :model="createDbForm" label-width="80px">
            <el-form-item label="数据库名">
              <el-input v-model="createDbForm.name" />
            </el-form-item>
            <el-form-item label="字符集">
              <el-select v-model="createDbForm.charset" style="width: 100%;">
                <el-option label="utf8mb4" value="utf8mb4" />
                <el-option label="utf8" value="utf8" />
                <el-option label="latin1" value="latin1" />
              </el-select>
            </el-form-item>
          </el-form>
          <template #footer>
            <el-button @click="showCreateDbDialog = false">取消</el-button>
            <el-button class="cp-btn" @click="handleCreateDb">创建</el-button>
          </template>
        </el-dialog>
      </el-tab-pane>

      <!-- 表管理 -->
      <el-tab-pane label="表管理" name="tables">
        <div style="margin-bottom: 12px; display: flex; gap: 8px; align-items: center;">
          <el-select v-model="currentDb" placeholder="选择数据库" style="width: 200px;" @change="fetchTables">
            <el-option v-for="db in databases" :key="db.name" :label="db.name" :value="db.name" />
          </el-select>
          <el-button class="cp-btn" size="small" :disabled="!currentDb" @click="showCreateTableDialog = true">+ 新建表</el-button>
        </div>
        <el-table v-if="currentDb" :data="tables" class="cyber-table" stripe v-loading="tableLoading">
          <el-table-column prop="name" label="表名" min-width="200">
            <template #default="{ row }">
              <span class="db-link" @click="viewTable(row.name)">{{ row.name }}</span>
            </template>
          </el-table-column>
          <el-table-column prop="engine" label="引擎" width="100" />
          <el-table-column prop="rows" label="行数" width="100" />
          <el-table-column label="数据大小" width="110">
            <template #default="{ row }">{{ formatSize(row.data_size) }}</template>
          </el-table-column>
          <el-table-column prop="comment" label="注释" min-width="150" />
          <el-table-column label="操作" width="160">
            <template #default="{ row }">
              <el-button class="cp-btn" size="small" @click="handleTruncate(row)">清空</el-button>
              <el-button class="cp-btn cp-btn-pink" size="small" @click="handleDropTable(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>

        <!-- 创建表对话框 -->
        <el-dialog v-model="showCreateTableDialog" title="新建表" width="700px" class="cyber-dialog">
          <el-form :model="createTableForm" label-width="80px">
            <el-form-item label="表名">
              <el-input v-model="createTableForm.name" />
            </el-form-item>
            <el-form-item label="引擎">
              <el-select v-model="createTableForm.engine">
                <el-option label="InnoDB" value="InnoDB" />
                <el-option label="MyISAM" value="MyISAM" />
              </el-select>
            </el-form-item>
            <el-form-item label="注释">
              <el-input v-model="createTableForm.comment" />
            </el-form-item>
            <el-form-item label="字段">
              <div v-for="(col, idx) in createTableForm.columns" :key="idx" style="display: flex; gap: 6px; margin-bottom: 6px; flex-wrap: wrap;">
                <el-input v-model="col.name" placeholder="字段名" style="width: 120px;" />
                <el-input v-model="col.type" placeholder="类型" style="width: 140px;" />
                <el-checkbox v-model="col.primary_key" label="PK" />
                <el-checkbox v-model="col.auto_increment" label="自增" />
                <el-checkbox v-model="col.nullable" label="可空" />
                <el-input v-model="col.comment" placeholder="注释" style="width: 120px;" />
                <el-button size="small" type="danger" @click="createTableForm.columns.splice(idx, 1)">-</el-button>
              </div>
              <el-button size="small" @click="addColumn">+ 添加字段</el-button>
            </el-form-item>
          </el-form>
          <template #footer>
            <el-button @click="showCreateTableDialog = false">取消</el-button>
            <el-button class="cp-btn" @click="handleCreateTable">创建</el-button>
          </template>
        </el-dialog>
      </el-tab-pane>

      <!-- 表详情（结构+数据） -->
      <el-tab-pane label="表详情" name="table_detail" :disabled="!viewingTable">
        <div v-if="viewingTable" style="margin-bottom: 12px;">
          <el-tag type="info">{{ currentDb }}.{{ viewingTable }}</el-tag>
          <el-button size="small" style="margin-left: 8px;" @click="viewingTable = ''; activeTab = 'tables'">返回</el-button>
        </div>
        <el-tabs v-if="viewingTable" v-model="tableDetailTab" type="border-card">
          <el-tab-pane label="结构" name="structure">
            <el-table :data="tableColumns" class="cyber-table" stripe size="small">
              <el-table-column prop="name" label="字段" width="160" />
              <el-table-column prop="type" label="类型" width="150" />
              <el-table-column label="空" width="60">
                <template #default="{ row }"><span>{{ row.nullable ? '是' : '否' }}</span></template>
              </el-table-column>
              <el-table-column prop="key" label="键" width="60" />
              <el-table-column prop="default" label="默认值" width="120" />
              <el-table-column prop="extra" label="额外" width="140" />
              <el-table-column prop="comment" label="注释" min-width="150" />
            </el-table>
          </el-tab-pane>
          <el-tab-pane label="数据" name="data">
            <el-table :data="tableRows" class="cyber-table" stripe size="small" max-height="400" v-loading="dataLoading">
              <el-table-column v-for="col in dataColumns" :key="col" :prop="col" :label="col" min-width="120" show-overflow-tooltip />
            </el-table>
            <div style="display: flex; justify-content: center; margin-top: 8px;">
              <el-pagination v-model:current-page="dataPage" :page-size="50" :total="dataTotal" layout="prev, pager, next" @current-change="fetchTableData" size="small" />
            </div>
          </el-tab-pane>
          <el-tab-pane label="索引" name="indexes">
            <el-table :data="tableIndexes" class="cyber-table" stripe size="small">
              <el-table-column prop="Key_name" label="索引名" width="200" />
              <el-table-column prop="Column_name" label="字段" width="150" />
              <el-table-column label="唯一" width="80">
                <template #default="{ row }">{{ row.Non_unique === 0 ? '是' : '否' }}</template>
              </el-table-column>
              <el-table-column prop="Index_type" label="类型" width="100" />
              <el-table-column prop="Cardinality" label="基数" width="100" />
            </el-table>
          </el-tab-pane>
        </el-tabs>
      </el-tab-pane>

      <!-- SQL 执行 -->
      <el-tab-pane label="SQL执行" name="sql">
        <div style="margin-bottom: 12px; display: flex; gap: 8px; align-items: center;">
          <el-select v-model="sqlDb" placeholder="选择数据库" style="width: 200px;">
            <el-option v-for="db in databases" :key="db.name" :label="db.name" :value="db.name" />
          </el-select>
          <el-button class="cp-btn" :disabled="!sqlDb || !sqlText.trim()" :loading="sqlLoading" @click="executeSql">执行</el-button>
        </div>
        <el-input v-model="sqlText" type="textarea" :rows="5" placeholder="输入SQL语句..." style="font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif;" />
        <div v-if="sqlResult" style="margin-top: 12px;">
          <div v-if="sqlResult.type === 'query'">
            <el-tag size="small" type="success">返回 {{ sqlResult.count }} 行</el-tag>
            <el-table :data="sqlResult.rows" class="cyber-table" stripe size="small" max-height="350" style="margin-top: 8px;">
              <el-table-column v-for="col in sqlResult.columns" :key="col" :prop="col" :label="col" min-width="120" show-overflow-tooltip />
            </el-table>
          </div>
          <div v-else-if="sqlResult.type === 'execute'">
            <el-tag size="small" type="success">影响行数: {{ sqlResult.affected_rows }}</el-tag>
          </div>
          <div v-else-if="sqlResult.error">
            <el-tag size="small" type="danger">错误: {{ sqlResult.error }}</el-tag>
          </div>
        </div>
      </el-tab-pane>

      <!-- 进程列表 -->
      <el-tab-pane label="进程" name="processlist">
        <el-button class="cp-btn" size="small" style="margin-bottom: 12px;" @click="fetchProcesslist">刷新</el-button>
        <el-table :data="processList" class="cyber-table" stripe size="small">
          <el-table-column prop="Id" label="ID" width="70" />
          <el-table-column prop="User" label="用户" width="100" />
          <el-table-column prop="Host" label="主机" width="180" />
          <el-table-column prop="db" label="数据库" width="120" />
          <el-table-column prop="Command" label="命令" width="100" />
          <el-table-column prop="Time" label="时间(s)" width="80" />
          <el-table-column prop="State" label="状态" min-width="150" show-overflow-tooltip />
          <el-table-column prop="Info" label="查询" min-width="250" show-overflow-tooltip />
        </el-table>
      </el-tab-pane>

      <!-- Binlog -->
      <el-tab-pane label="Binlog" name="binlog">
        <div style="margin-bottom: 12px; display: flex; gap: 8px; align-items: center; flex-wrap: wrap;">
          <el-button class="cp-btn" size="small" @click="fetchBinlogs">刷新</el-button>
          <el-button class="cp-btn" size="small" @click="handleFlushBinlog">刷新日志</el-button>
          <el-button class="cp-btn cp-btn-pink" size="small" @click="showPurgeDialog = true">清理旧日志</el-button>
        </div>

        <!-- Binlog 配置概览 -->
        <div v-if="binlogConf" class="status-cards" style="margin-bottom: 16px;">
          <div class="s-card">
            <div class="s-val">{{ binlogConf.log_bin }}</div>
            <div class="s-label">log_bin</div>
          </div>
          <div class="s-card">
            <div class="s-val">{{ binlogConf.binlog_format }}</div>
            <div class="s-label">binlog_format</div>
          </div>
          <div class="s-card">
            <div class="s-val">{{ binlogMasterStatus.file || '-' }}</div>
            <div class="s-label">当前文件</div>
          </div>
          <div class="s-card">
            <div class="s-val">{{ binlogMasterStatus.position || 0 }}</div>
            <div class="s-label">当前位置</div>
          </div>
          <div class="s-card">
            <div class="s-val">{{ formatSize(binlogTotalSize) }}</div>
            <div class="s-label">总大小</div>
          </div>
        </div>

        <!-- Binlog 文件列表 -->
        <el-table :data="binlogFiles" class="cyber-table" stripe size="small" v-loading="binlogLoading" @row-click="viewBinlogEvents">
          <el-table-column prop="log_name" label="文件名" min-width="200">
            <template #default="{ row }">
              <span class="db-link">{{ row.log_name }}</span>
            </template>
          </el-table-column>
          <el-table-column label="大小" width="120">
            <template #default="{ row }">{{ formatSize(row.file_size) }}</template>
          </el-table-column>
          <el-table-column prop="encrypted" label="加密" width="80" />
        </el-table>

        <!-- Binlog 事件查看 -->
        <div v-if="binlogViewFile" style="margin-top: 16px;">
          <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px;">
            <el-tag type="info">{{ binlogViewFile }}</el-tag>
            <el-button size="small" @click="binlogViewFile = ''">关闭</el-button>
            <el-button size="small" @click="loadMoreEvents">加载更多</el-button>
          </div>
          <el-table :data="binlogEvents" class="cyber-table" stripe size="small" max-height="400" v-loading="binlogEventsLoading">
            <el-table-column prop="pos" label="位置" width="100" />
            <el-table-column prop="event_type" label="事件类型" width="140" />
            <el-table-column prop="server_id" label="Server ID" width="100" />
            <el-table-column prop="end_log_pos" label="结束位置" width="100" />
            <el-table-column prop="info" label="信息" min-width="300" show-overflow-tooltip />
          </el-table>
        </div>

        <!-- 清理对话框 -->
        <el-dialog v-model="showPurgeDialog" title="清理 Binlog" width="450px" class="cyber-dialog">
          <el-form label-width="100px">
            <el-form-item label="清理方式">
              <el-radio-group v-model="purgeMode">
                <el-radio value="to">清理至指定文件</el-radio>
                <el-radio value="before">清理指定时间前</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-form-item v-if="purgeMode === 'to'" label="目标文件">
              <el-select v-model="purgeTarget" style="width: 100%;">
                <el-option v-for="f in binlogFiles" :key="f.log_name" :label="f.log_name" :value="f.log_name" />
              </el-select>
            </el-form-item>
            <el-form-item v-else label="截止时间">
              <el-input v-model="purgeTarget" placeholder="YYYY-MM-DD HH:MM:SS" />
            </el-form-item>
          </el-form>
          <template #footer>
            <el-button @click="showPurgeDialog = false">取消</el-button>
            <el-button class="cp-btn cp-btn-pink" @click="handlePurgeBinlog">执行清理</el-button>
          </template>
        </el-dialog>
      </el-tab-pane>

      <!-- 慢查询 -->
      <el-tab-pane label="慢查询" name="slow_query">
        <div style="margin-bottom: 12px; display: flex; gap: 8px; align-items: center; flex-wrap: wrap;">
          <el-button class="cp-btn" size="small" @click="fetchSlowQueries">刷新</el-button>
          <el-button class="cp-btn" size="small" @click="fetchSlowQueryLogFile">查看日志文件</el-button>
        </div>

        <!-- 慢查询配置 -->
        <div v-if="slowConf" class="status-cards" style="margin-bottom: 16px;">
          <div class="s-card" @click="handleToggleSlowLog" style="cursor: pointer; display: flex; align-items: center; justify-content: center;">
            <div class="s-val" :style="{ color: slowConf.slow_query_log === 'ON' ? '#39FF14' : '#FF00E5', fontSize: '28px', letterSpacing: '3px' }">
              {{ slowConf.slow_query_log }}
            </div>
          </div>
          <div class="s-card" @click="handleSetLongQueryTime" style="cursor: pointer;">
            <div class="s-val">{{ Number(slowConf.long_query_time).toFixed(2) }}s</div>
            <div class="s-label">阈值 (点击修改)</div>
          </div>
          <div class="s-card">
            <div class="s-val">{{ slowConf.slow_query_count }}</div>
            <div class="s-label">累计慢查询</div>
          </div>
          <div class="s-card">
            <div class="s-val">{{ slowConf.log_output }}</div>
            <div class="s-label">日志输出方式</div>
          </div>
        </div>

        <!-- 慢查询列表 -->
        <el-tabs v-model="slowQueryTab" type="border-card">
          <el-tab-pane label="查询记录" name="records">
            <div v-if="slowQuerySource === 'table'" style="margin-bottom: 8px;">
              <el-tag size="small" type="success">数据来源: mysql.slow_log 表</el-tag>
            </div>
            <div v-else-if="slowQuerySource === 'performance_schema'" style="margin-bottom: 8px;">
              <el-tag size="small" type="warning">数据来源: performance_schema (摘要统计)</el-tag>
            </div>

            <!-- slow_log 表数据 -->
            <el-table v-if="slowQuerySource === 'table'" :data="slowQueryList" class="cyber-table" stripe size="small" max-height="450" v-loading="slowLoading">
              <el-table-column prop="start_time" label="开始时间" width="170" />
              <el-table-column prop="user_host" label="用户/主机" width="180" show-overflow-tooltip />
              <el-table-column prop="query_time" label="执行时间" width="110" />
              <el-table-column prop="lock_time" label="锁定时间" width="110" />
              <el-table-column prop="rows_sent" label="返回行" width="80" />
              <el-table-column prop="rows_examined" label="扫描行" width="80" />
              <el-table-column prop="db" label="数据库" width="100" />
              <el-table-column prop="sql_text" label="SQL" min-width="300" show-overflow-tooltip />
            </el-table>

            <!-- performance_schema 摘要 -->
            <el-table v-else :data="slowQueryList" class="cyber-table" stripe size="small" max-height="450" v-loading="slowLoading">
              <el-table-column prop="schema" label="库" width="100" />
              <el-table-column prop="digest_text" label="SQL摘要" min-width="300" show-overflow-tooltip />
              <el-table-column prop="exec_count" label="执行次数" width="90" />
              <el-table-column label="平均耗时" width="100">
                <template #default="{ row }">{{ row.avg_time_ms?.toFixed(2) }}ms</template>
              </el-table-column>
              <el-table-column label="总耗时" width="110">
                <template #default="{ row }">{{ row.total_time_ms?.toFixed(2) }}ms</template>
              </el-table-column>
              <el-table-column prop="rows_sent" label="返回行" width="80" />
              <el-table-column prop="rows_examined" label="扫描行" width="80" />
              <el-table-column prop="last_seen" label="最后执行" width="170" show-overflow-tooltip />
            </el-table>
          </el-tab-pane>
          <el-tab-pane label="日志文件" name="logfile">
            <pre v-if="slowLogContent" class="log-viewer">{{ slowLogContent }}</pre>
            <div v-else style="color: #888; text-align: center; padding: 40px;">
              点击上方「查看日志文件」按钮加载 (需要 SSH 连接)
            </div>
          </el-tab-pane>
        </el-tabs>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { dbInstanceApi } from '@/api/database'

const route = useRoute()
const router = useRouter()
const instanceId = route.params.id

const instance = ref(null)
const statusInfo = ref({ running: false })
const activeTab = ref('databases')

// 数据库列表
const databases = ref([])
const dbLoading = ref(false)
const showCreateDbDialog = ref(false)
const createDbForm = reactive({ name: '', charset: 'utf8mb4' })

// 表管理
const currentDb = ref('')
const tables = ref([])
const tableLoading = ref(false)
const showCreateTableDialog = ref(false)
const createTableForm = reactive({
  name: '', engine: 'InnoDB', comment: '',
  columns: [{ name: 'id', type: 'BIGINT', primary_key: true, auto_increment: true, nullable: false, comment: '' }],
})

// 表详情
const viewingTable = ref('')
const tableDetailTab = ref('structure')
const tableColumns = ref([])
const tableRows = ref([])
const dataColumns = ref([])
const dataPage = ref(1)
const dataTotal = ref(0)
const dataLoading = ref(false)
const tableIndexes = ref([])

// SQL 执行
const sqlDb = ref('')
const sqlText = ref('')
const sqlLoading = ref(false)
const sqlResult = ref(null)

// 进程
const processList = ref([])

// Binlog
const binlogFiles = ref([])
const binlogLoading = ref(false)
const binlogConf = ref(null)
const binlogMasterStatus = ref({})
const binlogViewFile = ref('')
const binlogEvents = ref([])
const binlogEventsLoading = ref(false)
const binlogEventsOffset = ref(0)
const showPurgeDialog = ref(false)
const purgeMode = ref('to')
const purgeTarget = ref('')

// 慢查询
const slowConf = ref(null)
const slowQueryList = ref([])
const slowQuerySource = ref('')
const slowLoading = ref(false)
const slowQueryTab = ref('records')
const slowLogContent = ref('')

const formatSize = (bytes) => {
  if (!bytes) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  let i = 0
  let size = bytes
  while (size >= 1024 && i < 3) { size /= 1024; i++ }
  return `${size.toFixed(i > 0 ? 1 : 0)} ${units[i]}`
}

const formatUptime = (seconds) => {
  if (!seconds) return '-'
  const d = Math.floor(seconds / 86400)
  const h = Math.floor((seconds % 86400) / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  if (d > 0) return `${d}天 ${h}小时`
  if (h > 0) return `${h}小时 ${m}分`
  return `${m}分钟`
}

const fetchInstance = async () => {
  try {
    const res = await dbInstanceApi.list({ page: 1, search: '' })
    instance.value = (res.data.results || []).find(i => i.id === parseInt(instanceId))
  } catch { /* ignore */ }
}

const fetchStatus = async () => {
  try {
    const res = await dbInstanceApi.status(instanceId)
    statusInfo.value = res.data
  } catch {
    statusInfo.value = { running: false }
  }
}

const fetchDatabases = async () => {
  dbLoading.value = true
  try {
    const res = await dbInstanceApi.databases(instanceId)
    databases.value = res.data.results || []
  } finally {
    dbLoading.value = false
  }
}

const handleCreateDb = async () => {
  if (!createDbForm.name) return ElMessage.warning('请输入数据库名')
  try {
    await dbInstanceApi.createDatabase(instanceId, { ...createDbForm })
    ElMessage.success('数据库创建成功')
    showCreateDbDialog.value = false
    createDbForm.name = ''
    fetchDatabases()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '创建失败')
  }
}

const handleDropDb = (row) => {
  ElMessageBox.confirm(`确定删除数据库 "${row.name}" ？此操作不可恢复！`, '危险操作', { type: 'error' })
    .then(async () => {
      await dbInstanceApi.dropDatabase(instanceId, { name: row.name })
      ElMessage.success('数据库已删除')
      fetchDatabases()
    }).catch(() => {})
}

const enterDatabase = (dbName) => {
  currentDb.value = dbName
  activeTab.value = 'tables'
  fetchTables()
}

const fetchTables = async () => {
  if (!currentDb.value) return
  tableLoading.value = true
  try {
    const res = await dbInstanceApi.tables(instanceId, currentDb.value)
    tables.value = res.data.results || []
  } finally {
    tableLoading.value = false
  }
}

const addColumn = () => {
  createTableForm.columns.push({ name: '', type: 'VARCHAR(255)', primary_key: false, auto_increment: false, nullable: true, comment: '' })
}

const handleCreateTable = async () => {
  if (!createTableForm.name) return ElMessage.warning('请输入表名')
  if (!createTableForm.columns.length) return ElMessage.warning('请添加至少一个字段')
  try {
    await dbInstanceApi.createTable(instanceId, currentDb.value, { ...createTableForm })
    ElMessage.success('表创建成功')
    showCreateTableDialog.value = false
    createTableForm.name = ''
    createTableForm.columns = [{ name: 'id', type: 'BIGINT', primary_key: true, auto_increment: true, nullable: false, comment: '' }]
    fetchTables()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '创建失败')
  }
}

const handleDropTable = (row) => {
  ElMessageBox.confirm(`确定删除表 "${row.name}" ？`, '确认删除', { type: 'error' })
    .then(async () => {
      await dbInstanceApi.dropTable(instanceId, currentDb.value, row.name)
      ElMessage.success('表已删除')
      fetchTables()
    }).catch(() => {})
}

const handleTruncate = (row) => {
  ElMessageBox.confirm(`确定清空表 "${row.name}" 所有数据？`, '确认清空', { type: 'warning' })
    .then(async () => {
      await dbInstanceApi.truncateTable(instanceId, currentDb.value, row.name)
      ElMessage.success('表已清空')
    }).catch(() => {})
}

const viewTable = async (tableName) => {
  viewingTable.value = tableName
  activeTab.value = 'table_detail'
  tableDetailTab.value = 'structure'
  // 获取结构
  const res = await dbInstanceApi.tableStructure(instanceId, currentDb.value, tableName)
  tableColumns.value = res.data.results || []
  // 获取数据
  dataPage.value = 1
  fetchTableData()
  // 获取索引
  const idxRes = await dbInstanceApi.tableIndexes(instanceId, currentDb.value, tableName)
  tableIndexes.value = idxRes.data.results || []
}

const fetchTableData = async () => {
  dataLoading.value = true
  try {
    const res = await dbInstanceApi.tableData(instanceId, currentDb.value, viewingTable.value, { page: dataPage.value, page_size: 50 })
    tableRows.value = res.data.results || []
    dataTotal.value = res.data.count || 0
    dataColumns.value = tableRows.value.length ? Object.keys(tableRows.value[0]) : []
  } finally {
    dataLoading.value = false
  }
}

const executeSql = async () => {
  if (!sqlDb.value || !sqlText.value.trim()) return
  sqlLoading.value = true
  sqlResult.value = null
  try {
    const res = await dbInstanceApi.executeSql(instanceId, sqlDb.value, { sql: sqlText.value })
    sqlResult.value = res.data
  } catch (e) {
    sqlResult.value = { error: e.response?.data?.error || '执行失败' }
  } finally {
    sqlLoading.value = false
  }
}

const fetchProcesslist = async () => {
  try {
    const res = await dbInstanceApi.processlist(instanceId)
    processList.value = res.data.results || []
  } catch (e) {
    ElMessage.error('获取进程列表失败')
  }
}

const handleRestart = () => {
  ElMessageBox.confirm('确定重启数据库实例？', '确认操作', { type: 'warning' })
    .then(async () => {
      try {
        await dbInstanceApi.restart(instanceId)
        ElMessage.success('重启命令已发送')
        setTimeout(fetchStatus, 3000)
      } catch (e) {
        ElMessage.error(e.response?.data?.message || '重启失败')
      }
    }).catch(() => {})
}

// ── Binlog ──
const binlogTotalSize = computed(() => binlogFiles.value.reduce((sum, f) => sum + f.file_size, 0))

const fetchBinlogs = async () => {
  binlogLoading.value = true
  try {
    const [filesRes, confRes, statusRes] = await Promise.all([
      dbInstanceApi.binlogs(instanceId),
      dbInstanceApi.binlogConfig(instanceId),
      dbInstanceApi.binlogStatus(instanceId),
    ])
    binlogFiles.value = filesRes.data.results || []
    binlogConf.value = confRes.data
    binlogMasterStatus.value = statusRes.data
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '获取 Binlog 信息失败')
  } finally {
    binlogLoading.value = false
  }
}

const viewBinlogEvents = async (row) => {
  binlogViewFile.value = row.log_name
  binlogEventsOffset.value = 0
  binlogEvents.value = []
  binlogEventsLoading.value = true
  try {
    const res = await dbInstanceApi.binlogEvents(instanceId, { log_name: row.log_name, offset: 0, limit: 100 })
    binlogEvents.value = res.data.results || []
    binlogEventsOffset.value = binlogEvents.value.length
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '获取事件失败')
  } finally {
    binlogEventsLoading.value = false
  }
}

const loadMoreEvents = async () => {
  binlogEventsLoading.value = true
  try {
    const res = await dbInstanceApi.binlogEvents(instanceId, {
      log_name: binlogViewFile.value, offset: binlogEventsOffset.value, limit: 100
    })
    const newEvents = res.data.results || []
    binlogEvents.value.push(...newEvents)
    binlogEventsOffset.value += newEvents.length
    if (!newEvents.length) ElMessage.info('没有更多事件了')
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '加载失败')
  } finally {
    binlogEventsLoading.value = false
  }
}

const handleFlushBinlog = () => {
  ElMessageBox.confirm('确定刷新 Binlog？将创建新的 binlog 文件', '确认操作', { type: 'warning' })
    .then(async () => {
      await dbInstanceApi.flushBinlogs(instanceId)
      ElMessage.success('Binlog 已刷新')
      fetchBinlogs()
    }).catch(() => {})
}

const handlePurgeBinlog = async () => {
  if (!purgeTarget.value) return ElMessage.warning('请指定清理目标')
  try {
    const data = purgeMode.value === 'to'
      ? { purge_to: purgeTarget.value }
      : { purge_before: purgeTarget.value }
    await dbInstanceApi.purgeBinlogs(instanceId, data)
    ElMessage.success('Binlog 清理完成')
    showPurgeDialog.value = false
    purgeTarget.value = ''
    fetchBinlogs()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '清理失败')
  }
}

// ── 慢查询 ──
const fetchSlowQueryConfig = async () => {
  try {
    const res = await dbInstanceApi.slowQueryConfig(instanceId)
    slowConf.value = res.data
  } catch { /* ignore */ }
}

const fetchSlowQueries = async () => {
  slowLoading.value = true
  try {
    await fetchSlowQueryConfig()
    const res = await dbInstanceApi.slowQueries(instanceId, { limit: 50 })
    slowQuerySource.value = res.data.source || ''
    slowQueryList.value = res.data.results || []
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '获取慢查询记录失败')
  } finally {
    slowLoading.value = false
  }
}

const handleToggleSlowLog = () => {
  const isOn = slowConf.value?.slow_query_log === 'ON'
  const label = isOn ? '关闭' : '开启'
  ElMessageBox.confirm(`确定${label}慢查询日志？`, '确认操作', { type: 'warning' })
    .then(async () => {
      await dbInstanceApi.slowQueryToggle(instanceId, { enable: !isOn })
      ElMessage.success(`慢查询日志已${label}`)
      fetchSlowQueryConfig()
    }).catch(() => {})
}

const handleSetLongQueryTime = () => {
  ElMessageBox.prompt('设置慢查询阈值 (秒)', '修改阈值', {
    inputValue: String(parseFloat(Number(slowConf.value?.long_query_time || 10).toFixed(2))),
    inputPattern: /^\d+(\.\d{1,2})?$/,
    inputErrorMessage: '请输入有效数字',
  }).then(async ({ value }) => {
    await dbInstanceApi.slowQuerySetTime(instanceId, { long_query_time: parseFloat(value) })
    ElMessage.success(`阈值已设为 ${value}s`)
    fetchSlowQueryConfig()
  }).catch(() => {})
}

const fetchSlowQueryLogFile = async () => {
  try {
    const res = await dbInstanceApi.slowQueryLogFile(instanceId, { lines: 300 })
    slowLogContent.value = res.data.content || '日志为空'
    slowQueryTab.value = 'logfile'
    ElMessage.success(`已加载 ${res.data.log_file}`)
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '读取日志文件失败 (需要SSH连接)')
  }
}

const onTabChange = (tab) => {
  if (tab === 'databases') fetchDatabases()
  else if (tab === 'tables' && currentDb.value) fetchTables()
  else if (tab === 'processlist') fetchProcesslist()
  else if (tab === 'binlog') fetchBinlogs()
  else if (tab === 'slow_query') fetchSlowQueries()
}

onMounted(async () => {
  await fetchInstance()
  await fetchStatus()
  fetchDatabases()
})
</script>

<style scoped>
.page-wrapper { min-height: 100%; }
.status-cards { display: flex; gap: 16px; margin-bottom: 20px; flex-wrap: wrap; }
.s-card {
  background: rgba(0, 240, 255, 0.05);
  border: 1px solid rgba(0, 240, 255, 0.2);
  border-radius: 10px; padding: 16px 24px; min-width: 140px; text-align: center;
}
.s-val { color: #00F0FF; font-size: 18px; font-weight: 700; font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif; }
.s-label { color: #888; font-size: 12px; margin-top: 4px; font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif; }
.db-link { color: #00F0FF; cursor: pointer; font-weight: 600; }
.db-link:hover { text-decoration: underline; }
.log-viewer {
  background: #0a0616;
  border: 1px solid #2a1850;
  border-radius: 8px;
  padding: 16px;
  color: #39FF14;
  font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif;
  font-size: 12px;
  line-height: 1.6;
  max-height: 500px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
