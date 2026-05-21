<template>
  <div>
    <div class="page-header">
      <h2 class="glitch-text">{{ jobName }}</h2>
      <div style="display: flex; gap: 8px;">
        <el-button class="cp-btn" @click="$router.push('/jenkins/jobs')">返回列表</el-button>
        <el-button class="cp-btn cp-btn-purple" @click="handleBuild" :disabled="!job?.buildable">
          {{ hasParams ? '参数化构建' : '构建' }}
        </el-button>
        <el-button v-if="job?.buildable" class="cp-btn cp-btn-pink" @click="handleDisable">禁用</el-button>
        <el-button v-if="job && !job.buildable" class="cp-btn" @click="handleEnable">启用</el-button>
      </div>
    </div>

    <!-- Job 概览 -->
    <div v-if="job" class="status-cards" style="margin-bottom: 20px;">
      <div class="s-card">
        <div class="s-val" :style="{ color: statusColor }">{{ statusText }}</div>
        <div class="s-label">状态</div>
      </div>
      <div class="s-card">
        <div class="s-val">{{ job.healthReport?.[0]?.score ?? '-' }}%</div>
        <div class="s-label">健康度</div>
      </div>
      <div class="s-card">
        <div class="s-val">{{ job.lastBuild?.number ?? '-' }}</div>
        <div class="s-label">最近构建</div>
      </div>
      <div class="s-card">
        <div class="s-val">{{ job.nextBuildNumber ?? '-' }}</div>
        <div class="s-label">下次构建号</div>
      </div>
    </div>

    <!-- 构建历史 -->
    <div class="cp-card" style="padding: 16px; margin-bottom: 20px;">
      <h3 style="color: #eee; margin-bottom: 12px; font-family: var(--cp-font-title);">构建历史</h3>
      <el-table :data="builds" stripe v-loading="loading" style="width: 100%;">
        <el-table-column prop="number" label="#" width="80" />
        <el-table-column label="结果" width="110">
          <template #default="{ row }">
            <el-tag :type="resultTagType(row.result)" size="small">{{ row.result || '运行中' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="时间" width="170">
          <template #default="{ row }">{{ formatTime(row.timestamp) }}</template>
        </el-table-column>
        <el-table-column label="耗时" width="110">
          <template #default="{ row }">{{ formatDuration(row.duration) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="200">
          <template #default="{ row }">
            <el-button class="cp-btn" size="small" @click="viewConsole(row.number)">控制台</el-button>
            <el-button v-if="!row.result" class="cp-btn cp-btn-pink" size="small" @click="handleStop(row.number)">停止</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 参数化构建 Dialog -->
    <el-dialog v-model="paramDialogVisible" title="参数化构建" width="500px">
      <el-form :model="buildParams" label-width="120px">
        <el-form-item v-for="p in paramDefs" :key="p.name" :label="p.name">
          <el-select v-if="p.choices && p.choices.length" v-model="buildParams[p.name]" style="width: 100%;">
            <el-option v-for="c in p.choices" :key="c" :label="c" :value="c" />
          </el-select>
          <el-input v-else v-model="buildParams[p.name]" :placeholder="p.description || ''" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="paramDialogVisible = false">取消</el-button>
        <el-button class="cp-btn" @click="doBuildWithParams">构建</el-button>
      </template>
    </el-dialog>

    <!-- 控制台 Dialog -->
    <el-dialog v-model="consoleVisible" :title="`构建 #${consoleBuildNum} 控制台`" width="85%" top="5vh">
      <pre class="console-output" v-loading="consoleLoading">{{ consoleText }}</pre>
      <template #footer>
        <el-button class="cp-btn" @click="refreshConsole">刷新</el-button>
        <el-button @click="consoleVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { jenkinsJobApi } from '@/api/jenkins'

const route = useRoute()
const jobName = decodeURIComponent(route.params.name)

const job = ref(null)
const builds = ref([])
const loading = ref(false)

const paramDialogVisible = ref(false)
const buildParams = ref({})
const paramDefs = ref([])
const hasParams = computed(() => paramDefs.value.length > 0)

const consoleVisible = ref(false)
const consoleLoading = ref(false)
const consoleText = ref('')
const consoleBuildNum = ref(null)

const fetchJob = async () => {
  loading.value = true
  try {
    const res = await jenkinsJobApi.detail(jobName)
    job.value = res.data
    builds.value = res.data.builds || []
    // 解析参数定义
    const props = res.data.property || []
    const paramProp = props.find(p => p.parameterDefinitions)
    if (paramProp) {
      paramDefs.value = paramProp.parameterDefinitions.map(pd => ({
        name: pd.name,
        type: pd.type,
        description: pd.description || '',
        defaultValue: pd.defaultParameterValue?.value || '',
        choices: pd.choices || [],
      }))
    } else {
      paramDefs.value = []
    }
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '获取Job详情失败')
  }
  loading.value = false
}

const handleBuild = () => {
  if (hasParams.value) {
    // 初始化参数默认值
    const defaults = {}
    paramDefs.value.forEach(p => { defaults[p.name] = p.defaultValue || '' })
    buildParams.value = defaults
    paramDialogVisible.value = true
  } else {
    ElMessageBox.confirm(`确定触发构建「${jobName}」？`, '确认', { type: 'info' })
      .then(async () => {
        try {
          await jenkinsJobApi.build(jobName)
          ElMessage.success('已触发构建')
          setTimeout(fetchJob, 2000)
        } catch (e) {
          ElMessage.error(e.response?.data?.error || '触发失败')
        }
      }).catch(() => {})
  }
}

const doBuildWithParams = async () => {
  try {
    await jenkinsJobApi.buildWithParams(jobName, buildParams.value)
    ElMessage.success('已触发参数化构建')
    paramDialogVisible.value = false
    setTimeout(fetchJob, 2000)
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '触发失败')
  }
}

const handleStop = async (buildNumber) => {
  try {
    await jenkinsJobApi.stopBuild(jobName, buildNumber)
    ElMessage.success('已停止构建')
    setTimeout(fetchJob, 1500)
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '停止失败')
  }
}

const handleEnable = async () => {
  await jenkinsJobApi.enable(jobName)
  ElMessage.success('已启用')
  fetchJob()
}

const handleDisable = async () => {
  await jenkinsJobApi.disable(jobName)
  ElMessage.success('已禁用')
  fetchJob()
}

const viewConsole = async (buildNumber) => {
  consoleBuildNum.value = buildNumber
  consoleVisible.value = true
  consoleLoading.value = true
  consoleText.value = ''
  try {
    const res = await jenkinsJobApi.consoleOutput(jobName, buildNumber)
    consoleText.value = res.data.output || '(无输出)'
  } catch (e) {
    consoleText.value = '加载失败: ' + (e.response?.data?.error || e.message)
  }
  consoleLoading.value = false
}

const refreshConsole = async () => {
  if (!consoleBuildNum.value) return
  consoleLoading.value = true
  try {
    const res = await jenkinsJobApi.consoleOutput(jobName, consoleBuildNum.value)
    consoleText.value = res.data.output || '(无输出)'
  } catch {}
  consoleLoading.value = false
}

const statusColor = computed(() => {
  const c = job.value?.color || ''
  if (c.includes('green') || c.includes('blue')) return '#39FF14'
  if (c.includes('red')) return '#FF4D4F'
  if (c.includes('yellow')) return '#E6A23C'
  return '#888'
})

const statusText = computed(() => {
  const c = job.value?.color || ''
  if (c.includes('anime')) return '构建中'
  if (c.includes('green') || c === 'blue') return '正常'
  if (c.includes('red')) return '失败'
  if (c.includes('yellow')) return '不稳定'
  if (c === 'disabled') return '禁用'
  if (c === 'notbuilt') return '未构建'
  return c || '-'
})

const resultTagType = (result) => {
  if (!result) return 'warning'
  if (result === 'SUCCESS') return 'success'
  if (result === 'FAILURE') return 'danger'
  if (result === 'UNSTABLE') return 'warning'
  if (result === 'ABORTED') return 'info'
  return ''
}

const formatTime = (ts) => ts ? new Date(ts).toLocaleString('zh-CN') : '-'

const formatDuration = (ms) => {
  if (!ms) return '-'
  const s = Math.floor(ms / 1000)
  if (s < 60) return `${s}s`
  const m = Math.floor(s / 60)
  return `${m}m ${s % 60}s`
}

onMounted(fetchJob)
</script>

<style scoped>
.console-output {
  background: #0a0616;
  border: 1px solid #2a1850;
  border-radius: 8px;
  padding: 16px;
  color: #39FF14;
  font-family: 'Fira Code', 'Consolas', monospace;
  font-size: 12px;
  line-height: 1.5;
  max-height: 65vh;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
  margin: 0;
}
</style>
