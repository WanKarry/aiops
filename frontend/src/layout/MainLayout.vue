<template>
  <el-container class="layout-container">
    <!-- Sidebar -->
    <el-aside :width="isCollapse ? '64px' : '220px'" class="layout-aside">
      <div class="logo-area" @click="isCollapse = !isCollapse">
        <span class="logo-text glitch-text neon-glow-blue" v-show="!isCollapse">AIOPS</span>
        <span class="logo-text glitch-text neon-glow-blue" v-show="isCollapse">A</span>
      </div>
      <el-menu
        :default-active="currentRoute"
        :collapse="isCollapse"
        background-color="#0e0822"
        text-color="#ddd"
        active-text-color="#00F0FF"
        router
        class="cyber-menu"
      >
        <el-sub-menu v-if="hasPerm('user_view') || hasPerm('usergroup_view') || hasPerm('role_view')" index="user-mgmt">
          <template #title>
            <el-icon><User /></el-icon>
            <span>用户管理</span>
          </template>
          <el-menu-item v-if="hasPerm('user_view')" index="/users">
            <el-icon><UserFilled /></el-icon>
            <span>用户管理</span>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('usergroup_view')" index="/usergroups">
            <el-icon><Avatar /></el-icon>
            <span>用户组管理</span>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('role_view')" index="/roles">
            <el-icon><Lock /></el-icon>
            <span>角色管理</span>
          </el-menu-item>
        </el-sub-menu>

        <el-sub-menu v-if="hasPerm('cmdb_view')" index="cmdb-mgmt">
          <template #title>
            <el-icon><Monitor /></el-icon>
            <span>CMDB资产管理</span>
          </template>
          <el-menu-item index="/cmdb/hosts">
            <el-icon><Platform /></el-icon>
            <span>主机管理</span>
          </el-menu-item>
          <el-menu-item index="/cmdb/hostgroups">
            <el-icon><Grid /></el-icon>
            <span>主机组管理</span>
          </el-menu-item>
        </el-sub-menu>

        <el-menu-item v-if="hasPerm('terminal_use')" index="/terminal">
          <el-icon><Promotion /></el-icon>
          <span>SSH终端</span>
        </el-menu-item>

        <el-sub-menu v-if="hasPerm('ansible_view')" index="ansible-mgmt">
          <template #title>
            <el-icon><Setting /></el-icon>
            <span>Ansible管理</span>
          </template>
          <el-menu-item index="/ansible/hosts">
            <el-icon><Connection /></el-icon>
            <span>Ansible节点</span>
          </el-menu-item>
          <el-menu-item index="/ansible/credentials">
            <el-icon><Key /></el-icon>
            <span>凭据管理</span>
          </el-menu-item>
          <el-menu-item index="/ansible/inventories">
            <el-icon><Document /></el-icon>
            <span>主机清单</span>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('ansible_execute')" index="/ansible/adhoc">
            <el-icon><Cpu /></el-icon>
            <span>Ad-Hoc执行</span>
          </el-menu-item>
          <el-menu-item index="/ansible/playbooks">
            <el-icon><Notebook /></el-icon>
            <span>Playbook管理</span>
          </el-menu-item>
          <el-menu-item index="/ansible/history">
            <el-icon><Timer /></el-icon>
            <span>执行历史</span>
          </el-menu-item>
        </el-sub-menu>

        <el-sub-menu v-if="hasPerm('db_view') || hasPerm('sql_audit_view')" index="db-mgmt">
          <template #title>
            <el-icon><Memo /></el-icon>
            <span>数据库管理</span>
          </template>
          <el-menu-item v-if="hasPerm('db_view')" index="/database/instances">
            <el-icon><Memo /></el-icon>
            <span>数据库实例</span>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('sql_audit_view')" index="/database/sql-audit">
            <el-icon><Document /></el-icon>
            <span>SQL审核</span>
          </el-menu-item>
        </el-sub-menu>

        <el-sub-menu v-if="hasPerm('gitlab_view')" index="gitlab-mgmt">
          <template #title>
            <el-icon><Coin /></el-icon>
            <span>GitLab管理</span>
          </template>
          <el-menu-item index="/gitlab/projects">
            <el-icon><Files /></el-icon>
            <span>项目管理</span>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('gitlab_edit')" index="/gitlab/settings">
            <el-icon><Setting /></el-icon>
            <span>GitLab配置</span>
          </el-menu-item>
        </el-sub-menu>

        <el-sub-menu v-if="hasPerm('jenkins_view')" index="jenkins-mgmt">
          <template #title>
            <el-icon><Cpu /></el-icon>
            <span>Jenkins管理</span>
          </template>
          <el-menu-item index="/jenkins/jobs">
            <el-icon><DataBoard /></el-icon>
            <span>项目列表</span>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('jenkins_edit')" index="/jenkins/settings">
            <el-icon><Setting /></el-icon>
            <span>Jenkins配置</span>
          </el-menu-item>
        </el-sub-menu>

        <el-sub-menu v-if="hasPerm('zabbix_view')" index="zabbix-mgmt">
          <template #title>
            <el-icon><Odometer /></el-icon>
            <span>Zabbix监控</span>
          </template>
          <el-menu-item index="/zabbix/monitor">
            <el-icon><TrendCharts /></el-icon>
            <span>主机监控</span>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('zabbix_edit')" index="/zabbix/settings">
            <el-icon><Setting /></el-icon>
            <span>Zabbix配置</span>
          </el-menu-item>
        </el-sub-menu>

        <el-sub-menu v-if="hasPerm('docker_view')" index="docker-mgmt">
          <template #title>
            <el-icon><Box /></el-icon>
            <span>Docker管理</span>
          </template>
          <el-menu-item index="/docker/containers">
            <el-icon><Monitor /></el-icon>
            <span>容器管理</span>
          </el-menu-item>
          <el-menu-item index="/docker/images">
            <el-icon><Files /></el-icon>
            <span>镜像管理</span>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('docker_edit')" index="/docker/settings">
            <el-icon><Setting /></el-icon>
            <span>Docker配置</span>
          </el-menu-item>
        </el-sub-menu>

        <el-sub-menu v-if="hasPerm('es_view')" index="es-mgmt">
          <template #title>
            <el-icon><Search /></el-icon>
            <span>ES管理</span>
          </template>
          <el-menu-item index="/es/cluster">
            <el-icon><DataBoard /></el-icon>
            <span>集群管理</span>
          </el-menu-item>
          <el-menu-item index="/es/kibana">
            <el-icon><PieChart /></el-icon>
            <span>Kibana可视化</span>
          </el-menu-item>
          <el-menu-item v-if="hasPerm('es_edit')" index="/es/settings">
            <el-icon><Setting /></el-icon>
            <span>ES配置</span>
          </el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>

    <!-- Main Content -->
    <el-container class="layout-main">
      <el-header class="layout-header">
        <div class="header-left">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item>
              <span class="neon-glow-purple" style="font-size: 12px;">AIOPS</span>
            </el-breadcrumb-item>
            <el-breadcrumb-item v-if="$route.meta.title">
              <span style="color: #aaa;">{{ $route.meta.title }}</span>
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <span class="user-name neon-glow-blue">{{ authStore.user?.username || 'User' }}</span>
          <el-button class="cp-btn cp-btn-pink" size="small" @click="handleLogout">
            LOGOUT
          </el-button>
        </div>
      </el-header>

      <el-main ref="contentRef" class="layout-content">
        <router-view v-slot="{ Component }">
          <keep-alive include="TerminalPage">
            <component :is="Component" />
          </keep-alive>
        </router-view>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useFloatingOrbs } from '@/composables/useFloatingOrbs'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const hasPerm = authStore.hasPerm
const isCollapse = ref(false)
const contentRef = ref(null)
useFloatingOrbs(contentRef)

const currentRoute = computed(() => route.path)

onMounted(() => {
  authStore.fetchProfile()
})

const handleLogout = () => {
  authStore.logout()
  router.push('/login')
}
</script>

<style scoped>
.layout-container {
  height: 100vh;
  background: #0a0616;
}

.layout-aside {
  background:
    radial-gradient(circle at 50% 100%, rgba(0, 240, 255, 0.25) 0%, transparent 50%),
    radial-gradient(circle at 50% 0%, rgba(255, 0, 229, 0.20) 0%, transparent 40%),
    radial-gradient(circle at 30% 50%, rgba(180, 0, 255, 0.12) 0%, transparent 50%),
    linear-gradient(180deg, #10082a 0%, #0a0616 100%);
  border-right: 1px solid rgba(0, 240, 255, 0.2);
  transition: width 0.3s cubic-bezier(0.68, -0.55, 0.265, 1.55);
  overflow-x: hidden;
  overflow-y: auto;
}

.logo-area {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  border-bottom: 1px solid rgba(0, 240, 255, 0.15);
  position: relative;
}

.logo-text {
  font-size: 28px;
  letter-spacing: 6px;
}

.cyber-menu {
  border-right: none !important;
}

.cyber-menu :deep(.el-menu-item),
.cyber-menu :deep(.el-sub-menu__title) {
  border-radius: 0 10px 10px 0;
  margin: 2px 8px 2px 0;
  transition: all 0.35s var(--cp-bounce) !important;
  font-weight: 600 !important;
  font-size: 14px !important;
  letter-spacing: 0.5px !important;
}

.cyber-menu :deep(.el-menu-item:hover),
.cyber-menu :deep(.el-sub-menu__title:hover) {
  background: linear-gradient(90deg, rgba(0, 240, 255, 0.12), transparent) !important;
  transform: translateX(4px);
  border-left: 3px solid var(--cp-neon-blue);
}

.cyber-menu :deep(.el-menu-item.is-active) {
  background: linear-gradient(90deg, rgba(0, 240, 255, 0.18), transparent) !important;
  border-left: 3px solid var(--cp-neon-blue);
  box-shadow: inset 0 0 20px rgba(0, 240, 255, 0.06);
}

.layout-header {
  background: linear-gradient(90deg, #10082a 0%, #1a0c30 50%, #10082a 100%);
  border-bottom: 1px solid rgba(255, 0, 229, 0.2);
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 60px;
  padding: 0 20px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 15px;
}

.user-name {
  font-family: var(--cp-font-title);
  font-weight: 550;
  font-size: 16px;
  letter-spacing: 1px;
}

.layout-content {
  padding: 24px;
  overflow-y: auto;
  position: relative;
  background: #0a0616 !important;
}

.layout-content::after {
  content: '';
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-image:
    linear-gradient(rgba(0, 240, 255, 0.15) 1px, transparent 2px),
    linear-gradient(90deg, rgba(255, 0, 229, 0.12) 1px, transparent 2px);
  background-size: 40px 40px;
  animation: gridPulse 4s ease-in-out infinite;
  pointer-events: none;
  z-index: 0;
}

.layout-content > :deep(*) {
  position: relative;
  z-index: 1;
}

@keyframes gridPulse {
  0%, 100% { opacity: 0.5; }
  50% { opacity: 1; }
}
</style>
