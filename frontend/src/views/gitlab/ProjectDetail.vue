<template>
  <div class="page-wrapper" v-loading="projectLoading">
    <div class="page-header" v-if="project">
      <div>
        <h2 style="margin-bottom: 4px;">// {{ project.path_with_namespace }}</h2>
        <div style="color: #888; font-size: 13px;">{{ project.description || '暂无描述' }}</div>
      </div>
      <div style="display: flex; gap: 8px; align-items: center;">
        <el-tag type="info" size="small">{{ project.default_branch || 'main' }}</el-tag>
        <el-tag type="success" size="small">★ {{ project.star_count }}</el-tag>
        <el-button class="cp-btn" size="small" @click="$router.push('/gitlab/projects')">返回列表</el-button>
      </div>
    </div>

    <el-tabs v-model="activeTab" class="cyber-tabs" @tab-change="onTabChange">
      <!-- 文件浏览 -->
      <el-tab-pane label="文件" name="files">
        <div style="margin-bottom: 12px; display: flex; align-items: center; gap: 8px;">
          <el-select v-model="fileBranch" placeholder="分支" style="width: 180px;" @change="fetchTree">
            <el-option v-for="b in fileBranches" :key="b.name" :label="b.name" :value="b.name" />
          </el-select>
          <span style="color: #888; font-size: 13px;">/{{ currentPath || '' }}</span>
          <el-button v-if="currentPath" size="small" @click="goUpDir">上级目录</el-button>
        </div>
        <el-table :data="treeItems" class="cyber-table" stripe v-loading="treeLoading">
          <el-table-column label="名称" min-width="300">
            <template #default="{ row }">
              <span style="cursor: pointer; color: #00F0FF;" @click="handleTreeClick(row)">
                <el-icon v-if="row.type === 'tree'" style="margin-right: 4px;"><Folder /></el-icon>
                <el-icon v-else style="margin-right: 4px;"><Document /></el-icon>
                {{ row.name }}
              </span>
            </template>
          </el-table-column>
          <el-table-column prop="type" label="类型" width="100">
            <template #default="{ row }">
              <el-tag :type="row.type === 'tree' ? 'warning' : 'info'" size="small">
                {{ row.type === 'tree' ? '目录' : '文件' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>

        <el-dialog v-model="fileDialogVisible" :title="viewingFile" width="70%" class="cyber-dialog">
          <pre class="file-content">{{ fileContent }}</pre>
        </el-dialog>
      </el-tab-pane>

      <!-- 分支 -->
      <el-tab-pane label="分支" name="branches">
        <div style="margin-bottom: 12px; display: flex; gap: 8px;">
          <el-input v-model="branchSearch" placeholder="搜索分支..." style="width: 250px;" clearable @input="fetchBranches" />
          <el-button class="cp-btn" @click="showBranchDialog = true">+ 新建分支</el-button>
        </div>
        <el-table :data="branches" class="cyber-table" stripe>
          <el-table-column prop="name" label="分支名" min-width="250">
            <template #default="{ row }">
              <span>{{ row.name }}</span>
              <el-tag v-if="row.default" type="success" size="small" style="margin-left: 8px;">默认</el-tag>
              <el-tag v-if="row.protected" type="warning" size="small" style="margin-left: 4px;">保护</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="最新提交" min-width="300">
            <template #default="{ row }">
              <div style="font-size: 12px; color: #aaa;">{{ row.commit?.short_id }} - {{ row.commit?.title }}</div>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="100">
            <template #default="{ row }">
              <el-button v-if="!row.default && !row.protected" class="cp-btn cp-btn-pink" size="small" @click="handleDeleteBranch(row)">删除</el-button>
            </template>
          </el-table-column>
        </el-table>

        <el-dialog v-model="showBranchDialog" title="新建分支" width="450px" class="cyber-dialog">
          <el-form :model="branchForm" label-width="80px">
            <el-form-item label="分支名">
              <el-input v-model="branchForm.branch" placeholder="feature/xxx" />
            </el-form-item>
            <el-form-item label="源分支">
              <el-input v-model="branchForm.ref" placeholder="main" />
            </el-form-item>
          </el-form>
          <template #footer>
            <el-button @click="showBranchDialog = false">取消</el-button>
            <el-button class="cp-btn" @click="handleCreateBranch">创建</el-button>
          </template>
        </el-dialog>
      </el-tab-pane>

      <!-- 提交 -->
      <el-tab-pane label="提交" name="commits">
        <div style="margin-bottom: 12px;">
          <el-select v-model="commitBranch" placeholder="分支" style="width: 200px;" clearable @change="fetchCommits">
            <el-option v-for="b in fileBranches" :key="b.name" :label="b.name" :value="b.name" />
          </el-select>
        </div>
        <el-table :data="commits" class="cyber-table" stripe>
          <el-table-column label="提交" min-width="400">
            <template #default="{ row }">
              <div>
                <span style="color: #00F0FF; font-family: monospace;">{{ row.short_id }}</span>
                <span style="margin-left: 10px;">{{ row.title }}</span>
              </div>
              <div style="font-size: 12px; color: #888; margin-top: 2px;">
                {{ row.author_name }} · {{ formatTime(row.committed_date) }}
              </div>
            </template>
          </el-table-column>
        </el-table>
        <div style="display: flex; justify-content: center; margin-top: 12px;">
          <el-pagination v-model:current-page="commitPage" :page-size="20" :total="commitTotal" layout="prev, pager, next" @current-change="fetchCommits" />
        </div>
      </el-tab-pane>

      <!-- 合并请求 -->
      <el-tab-pane label="合并请求" name="merge_requests">
        <div style="margin-bottom: 12px; display: flex; gap: 8px;">
          <el-select v-model="mrState" style="width: 130px;" @change="fetchMergeRequests">
            <el-option label="打开" value="opened" />
            <el-option label="已合并" value="merged" />
            <el-option label="已关闭" value="closed" />
            <el-option label="全部" value="all" />
          </el-select>
          <el-button class="cp-btn" @click="showMRDialog = true">+ 新建MR</el-button>
        </div>
        <el-table :data="mergeRequests" class="cyber-table" stripe>
          <el-table-column label="合并请求" min-width="400">
            <template #default="{ row }">
              <div>
                <span style="color: #00F0FF;">!{{ row.iid }}</span>
                <span style="margin-left: 8px; font-weight: 600;">{{ row.title }}</span>
              </div>
              <div style="font-size: 12px; color: #888; margin-top: 2px;">
                {{ row.author?.name }} · {{ row.source_branch }} → {{ row.target_branch }}
              </div>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="120">
            <template #default="{ row }">
              <el-tag :type="mrStatusType(row.state)" size="small">{{ mrStatusLabel(row.state) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="更新时间" width="180">
            <template #default="{ row }">{{ formatTime(row.updated_at) }}</template>
          </el-table-column>
        </el-table>

        <el-dialog v-model="showMRDialog" title="新建合并请求" width="500px" class="cyber-dialog">
          <el-form :model="mrForm" label-width="100px">
            <el-form-item label="标题">
              <el-input v-model="mrForm.title" />
            </el-form-item>
            <el-form-item label="源分支">
              <el-select v-model="mrForm.source_branch" style="width: 100%;">
                <el-option v-for="b in fileBranches" :key="b.name" :label="b.name" :value="b.name" />
              </el-select>
            </el-form-item>
            <el-form-item label="目标分支">
              <el-select v-model="mrForm.target_branch" style="width: 100%;">
                <el-option v-for="b in fileBranches" :key="b.name" :label="b.name" :value="b.name" />
              </el-select>
            </el-form-item>
            <el-form-item label="描述">
              <el-input v-model="mrForm.description" type="textarea" :rows="3" />
            </el-form-item>
          </el-form>
          <template #footer>
            <el-button @click="showMRDialog = false">取消</el-button>
            <el-button class="cp-btn" @click="handleCreateMR">创建</el-button>
          </template>
        </el-dialog>
      </el-tab-pane>

      <!-- 流水线 -->
      <el-tab-pane label="流水线" name="pipelines">
        <el-table :data="pipelines" class="cyber-table" stripe>
          <el-table-column label="ID" width="100">
            <template #default="{ row }">
              <span style="color: #00F0FF; font-family: monospace;">#{{ row.id }}</span>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="120">
            <template #default="{ row }">
              <el-tag :type="pipelineStatusType(row.status)" size="small">{{ row.status }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="ref" label="分支" width="180">
            <template #default="{ row }">
              <el-tag size="small" type="info">{{ row.ref }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="触发" width="150" prop="source" />
          <el-table-column label="创建时间" min-width="180">
            <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
          </el-table-column>
        </el-table>
        <div style="display: flex; justify-content: center; margin-top: 12px;">
          <el-pagination v-model:current-page="pipelinePage" :page-size="20" :total="pipelineTotal" layout="prev, pager, next" @current-change="fetchPipelines" />
        </div>
      </el-tab-pane>

      <!-- 成员 -->
      <el-tab-pane label="成员" name="members">
        <el-table :data="members" class="cyber-table" stripe>
          <el-table-column label="用户" min-width="250">
            <template #default="{ row }">
              <div style="display: flex; align-items: center; gap: 8px;">
                <el-avatar :src="row.avatar_url" :size="28" />
                <div>
                  <div style="font-weight: 600;">{{ row.name }}</div>
                  <div style="font-size: 12px; color: #888;">@{{ row.username }}</div>
                </div>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="角色" width="150">
            <template #default="{ row }">
              <el-tag size="small">{{ accessLevelLabel(row.access_level) }}</el-tag>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { gitlabProjectApi } from '@/api/gitlab'
import { formatTime } from '@/utils/formatters'

const route = useRoute()
const projectId = route.params.id

const project = ref(null)
const projectLoading = ref(false)
const activeTab = ref('files')

// 文件浏览
const fileBranch = ref('')
const fileBranches = ref([])
const currentPath = ref('')
const treeItems = ref([])
const treeLoading = ref(false)
const fileDialogVisible = ref(false)
const viewingFile = ref('')
const fileContent = ref('')

// 分支
const branches = ref([])
const branchSearch = ref('')
const showBranchDialog = ref(false)
const branchForm = reactive({ branch: '', ref: 'main' })

// 提交
const commits = ref([])
const commitPage = ref(1)
const commitTotal = ref(0)
const commitBranch = ref('')

// 合并请求
const mergeRequests = ref([])
const mrState = ref('opened')
const showMRDialog = ref(false)
const mrForm = reactive({ title: '', source_branch: '', target_branch: 'main', description: '' })

// 流水线
const pipelines = ref([])
const pipelinePage = ref(1)
const pipelineTotal = ref(0)

// 成员
const members = ref([])

const mrStatusType = (s) => {
  if (s === 'opened') return 'success'
  if (s === 'merged') return 'primary'
  return 'info'
}
const mrStatusLabel = (s) => {
  if (s === 'opened') return '打开'
  if (s === 'merged') return '已合并'
  if (s === 'closed') return '已关闭'
  return s
}
const pipelineStatusType = (s) => {
  if (s === 'success') return 'success'
  if (s === 'failed') return 'danger'
  if (s === 'running') return 'warning'
  if (s === 'pending') return 'info'
  return 'info'
}
const accessLevelLabel = (level) => {
  const map = { 10: 'Guest', 20: 'Reporter', 30: 'Developer', 40: 'Maintainer', 50: 'Owner' }
  return map[level] || `Level ${level}`
}

const fetchProject = async () => {
  projectLoading.value = true
  try {
    const res = await gitlabProjectApi.detail(projectId)
    project.value = res.data
    fileBranch.value = res.data.default_branch || 'main'
    branchForm.ref = res.data.default_branch || 'main'
    mrForm.target_branch = res.data.default_branch || 'main'
  } finally {
    projectLoading.value = false
  }
}

const fetchBranchList = async () => {
  try {
    const res = await gitlabProjectApi.branches(projectId, { per_page: 100 })
    fileBranches.value = res.data.results || []
  } catch { /* ignore */ }
}

const fetchTree = async () => {
  treeLoading.value = true
  try {
    const res = await gitlabProjectApi.repoTree(projectId, { ref: fileBranch.value, path: currentPath.value })
    const items = res.data.results || []
    items.sort((a, b) => {
      if (a.type === b.type) return a.name.localeCompare(b.name)
      return a.type === 'tree' ? -1 : 1
    })
    treeItems.value = items
  } catch {
    treeItems.value = []
  } finally {
    treeLoading.value = false
  }
}

const handleTreeClick = async (item) => {
  if (item.type === 'tree') {
    currentPath.value = item.path
    fetchTree()
  } else {
    try {
      const res = await gitlabProjectApi.fileContent(projectId, { path: item.path, ref: fileBranch.value })
      viewingFile.value = item.path
      fileContent.value = atob(res.data.content || '')
      fileDialogVisible.value = true
    } catch {
      ElMessage.error('无法读取文件内容')
    }
  }
}

const goUpDir = () => {
  const parts = currentPath.value.split('/')
  parts.pop()
  currentPath.value = parts.join('/')
  fetchTree()
}

const fetchBranches = async () => {
  const params = {}
  if (branchSearch.value) params.search = branchSearch.value
  const res = await gitlabProjectApi.branches(projectId, params)
  branches.value = res.data.results || []
}

const handleCreateBranch = async () => {
  if (!branchForm.branch) return ElMessage.warning('请输入分支名')
  try {
    await gitlabProjectApi.createBranch(projectId, { ...branchForm })
    ElMessage.success('分支创建成功')
    showBranchDialog.value = false
    branchForm.branch = ''
    fetchBranches()
    fetchBranchList()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '创建失败')
  }
}

const handleDeleteBranch = (row) => {
  ElMessageBox.confirm(`确定删除分支 "${row.name}" ?`, '确认删除', { type: 'warning' })
    .then(async () => {
      await gitlabProjectApi.deleteBranch(projectId, row.name)
      ElMessage.success('分支已删除')
      fetchBranches()
      fetchBranchList()
    }).catch(() => {})
}

const fetchCommits = async () => {
  const params = { page: commitPage.value }
  if (commitBranch.value) params.ref = commitBranch.value
  const res = await gitlabProjectApi.commits(projectId, params)
  commits.value = res.data.results || []
  commitTotal.value = res.data.count || 0
}

const fetchMergeRequests = async () => {
  const res = await gitlabProjectApi.mergeRequests(projectId, { state: mrState.value })
  mergeRequests.value = res.data.results || []
}

const handleCreateMR = async () => {
  if (!mrForm.title || !mrForm.source_branch) return ElMessage.warning('请填写标题和源分支')
  try {
    await gitlabProjectApi.createMergeRequest(projectId, { ...mrForm })
    ElMessage.success('合并请求创建成功')
    showMRDialog.value = false
    Object.assign(mrForm, { title: '', source_branch: '', description: '' })
    fetchMergeRequests()
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '创建失败')
  }
}

const fetchPipelines = async () => {
  const res = await gitlabProjectApi.pipelines(projectId, { page: pipelinePage.value })
  pipelines.value = res.data.results || []
  pipelineTotal.value = res.data.count || 0
}

const fetchMembers = async () => {
  const res = await gitlabProjectApi.members(projectId)
  members.value = res.data.results || []
}

const onTabChange = (tab) => {
  if (tab === 'files') fetchTree()
  else if (tab === 'branches') fetchBranches()
  else if (tab === 'commits') fetchCommits()
  else if (tab === 'merge_requests') fetchMergeRequests()
  else if (tab === 'pipelines') fetchPipelines()
  else if (tab === 'members') fetchMembers()
}

onMounted(async () => {
  await fetchProject()
  await fetchBranchList()
  fetchTree()
})
</script>

<style scoped>
.page-wrapper { min-height: 100%; }
.file-content {
  background: #0a0616;
  color: #00F0FF;
  padding: 16px;
  border-radius: 10px;
  border: 1.5px solid #2a1850;
  font-family: 'Courier New', monospace;
  font-size: 13px;
  max-height: 60vh;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
