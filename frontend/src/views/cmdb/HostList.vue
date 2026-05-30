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
      <el-table-column label="Zabbix" width="80" align="center">
        <template #default="{ row }">
          <el-tag v-if="row.zabbix_host_id" type="success" size="small">已关联</el-tag>
          <el-tag v-else type="info" size="small">未关联</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="400" fixed="right">
        <template #default="{ row }">
          <div style="display: flex; flex-wrap: nowrap; gap: 4px;">
            <el-button class="cp-btn cp-btn-purple" size="small" @click="openTerminal(row)">SSH</el-button>
            <el-button class="cp-btn" size="small" @click="handleTestSSH(row)">测试</el-button>
            <el-button class="cp-btn" size="small" @click="openDialog(row)">编辑</el-button>
            <el-button class="cp-btn" size="small" @click="openZabbixDialog(row)">监控</el-button>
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
          <el-col v-if="isEdit" :span="8">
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

    <!-- Zabbix 监控弹窗 -->
    <el-dialog v-model="zabbixDialogVisible" :title="`${zabbixCurrentHost?.hostname} - Zabbix 监控`" width="85%" top="3vh" destroy-on-close>
      <!-- 未关联时显示关联界面 -->
      <div v-if="!zabbixCurrentHost?.zabbix_host_id" style="margin-bottom: 16px;">
        <el-alert title="该主机尚未关联Zabbix，请搜索并关联" type="info" show-icon :closable="false" style="margin-bottom: 12px;" />
        <div style="display: flex; gap: 8px;">
          <el-button class="cp-btn" :loading="zabbixSearchLoading" @click="searchZabbixByIp">按IP自动匹配</el-button>
        </div>
        <el-table v-if="zabbixSearchResults.length" :data="zabbixSearchResults" stripe style="margin-top: 12px;" size="small">
          <el-table-column prop="hostid" label="Host ID" width="100" />
          <el-table-column prop="host" label="主机名" />
          <el-table-column prop="name" label="可见名称" />
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button class="cp-btn" size="small" @click="handleLinkZabbix(row)">关联</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 已关联时显示图形 -->
      <div v-else>
        <div style="display: flex; gap: 12px; align-items: center; margin-bottom: 16px;">
          <el-tag type="success">Zabbix Host ID: {{ zabbixCurrentHost.zabbix_host_id }}</el-tag>
          <el-select v-model="zabbixPeriod" style="width: 150px;" @change="loadZabbixGraphs">
            <el-option label="最近1小时" value="3600" />
            <el-option label="最近3小时" value="10800" />
            <el-option label="最近6小时" value="21600" />
            <el-option label="最近12小时" value="43200" />
            <el-option label="最近1天" value="86400" />
            <el-option label="最近7天" value="604800" />
          </el-select>
          <el-button class="cp-btn" @click="loadZabbixGraphs" :loading="zabbixGraphLoading">刷新</el-button>
          <el-button class="cp-btn cp-btn-pink" size="small" @click="handleUnlinkZabbix">取消关联</el-button>
        </div>
        <div v-if="zabbixGraphs.length === 0 && !zabbixGraphListLoading" style="color: #999; text-align: center; padding: 40px;">暂无图形</div>
        <div v-loading="zabbixGraphListLoading">
          <div v-for="g in zabbixGraphs" :key="g.graphid" style="background: rgba(10,6,22,0.8); border: 1px solid #2a1850; border-radius: 8px; padding: 16px; margin-bottom: 16px;">
            <h4 style="color: #eee; font-size: 14px; margin-bottom: 12px;">{{ g.name }}</h4>
            <div v-if="zabbixGraphImages[g.graphid]" style="text-align: center;">
              <img :src="zabbixGraphImages[g.graphid]" :alt="g.name" style="max-width: 100%; border-radius: 4px;" />
            </div>
            <div v-else style="text-align: center; color: #888; padding: 20px;">加载中...</div>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { hostApi, hostGroupApi, exportHosts, importHosts, downloadHostTemplate, testSSH } from '@/api/cmdb'
import { zabbixHostApi } from '@/api/zabbix'
import { useCrudTable } from '@/composables/useCrudTable'

const router = useRouter()
const statusFilter = ref('')
const fileInputRef = ref(null)
const allGroups = ref([])

const crud = useCrudTable(hostApi, {
  itemLabel: '主机',
  labelField: 'hostname',
  extraParams: () => ({ status: statusFilter.value }),
})
const { tableData, total, page, searchText, dialogVisible, isEdit, formRef, submitLoading, selectedRows, onSelectionChange, fetchData, handleDelete, handleBatchDelete } = crud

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

const openDialog = async (row) => {
  Object.assign(form, {
    hostname: row?.hostname || '', ip_address: row?.ip_address || '', port: row?.port || 22,
    os_type: row?.os_type || 'Linux', cpu: row?.cpu || '', memory: row?.memory || '',
    disk: row?.disk || '', status: row?.status || 'offline', ssh_user: row?.ssh_user || 'root',
    ssh_password: '', ssh_key: '', description: row?.description || '', groups: row?.groups || [],
  })
  const res = await hostGroupApi.all()
  allGroups.value = res.data
  crud.openDialog(row)
}

const handleSubmit = () => crud.handleSubmit(form, {
  transformData: (data) => {
    if (crud.isEdit.value) {
      if (!data.ssh_password) delete data.ssh_password
      if (!data.ssh_key) delete data.ssh_key
    }
    return data
  },
})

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

// ─── Zabbix 监控 ───
const zabbixDialogVisible = ref(false)
const zabbixCurrentHost = ref(null)
const zabbixSearchResults = ref([])
const zabbixSearchLoading = ref(false)
const zabbixGraphs = ref([])
const zabbixGraphImages = ref({})
const zabbixGraphListLoading = ref(false)
const zabbixGraphLoading = ref(false)
const zabbixPeriod = ref('3600')

const openZabbixDialog = (row) => {
  zabbixCurrentHost.value = row
  zabbixDialogVisible.value = true
  zabbixSearchResults.value = []
  zabbixGraphs.value = []
  zabbixGraphImages.value = {}
  if (row.zabbix_host_id) {
    loadZabbixGraphs()
  }
}

const searchZabbixByIp = async () => {
  zabbixSearchLoading.value = true
  try {
    const res = await zabbixHostApi.search(zabbixCurrentHost.value.ip_address)
    zabbixSearchResults.value = res.data.results || []
    if (!zabbixSearchResults.value.length) {
      ElMessage.info('未找到匹配的Zabbix主机')
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '搜索失败')
  }
  zabbixSearchLoading.value = false
}

const handleLinkZabbix = async (zbxHost) => {
  try {
    await zabbixHostApi.linkHost(zabbixCurrentHost.value.id, zbxHost.hostid)
    zabbixCurrentHost.value.zabbix_host_id = zbxHost.hostid
    ElMessage.success('关联成功')
    fetchData()
    loadZabbixGraphs()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '关联失败')
  }
}

const handleUnlinkZabbix = async () => {
  try {
    await zabbixHostApi.unlinkHost(zabbixCurrentHost.value.id)
    zabbixCurrentHost.value.zabbix_host_id = ''
    zabbixGraphs.value = []
    zabbixGraphImages.value = {}
    ElMessage.success('已取消关联')
    fetchData()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '操作失败')
  }
}

const loadZabbixGraphs = async () => {
  const hostId = zabbixCurrentHost.value?.zabbix_host_id
  if (!hostId) return
  zabbixGraphListLoading.value = true
  zabbixGraphImages.value = {}
  try {
    const res = await zabbixHostApi.graphs(hostId)
    zabbixGraphs.value = res.data.results || []
    zabbixGraphLoading.value = true
    const promises = zabbixGraphs.value.map(async (g) => {
      try {
        const imgRes = await zabbixHostApi.graphImage(g.graphid, { period: zabbixPeriod.value, width: 900, height: 200 })
        zabbixGraphImages.value[g.graphid] = imgRes.data.image
      } catch { /* skip */ }
    })
    await Promise.all(promises)
    zabbixGraphLoading.value = false
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '获取图形失败')
  }
  zabbixGraphListLoading.value = false
}

onMounted(fetchData)
</script>
