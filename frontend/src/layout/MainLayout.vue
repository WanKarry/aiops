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
        <el-sub-menu index="user-mgmt">
          <template #title>
            <el-icon><User /></el-icon>
            <span>用户管理</span>
          </template>
          <el-menu-item index="/users">
            <el-icon><UserFilled /></el-icon>
            <span>用户管理</span>
          </el-menu-item>
          <el-menu-item index="/usergroups">
            <el-icon><Avatar /></el-icon>
            <span>用户组管理</span>
          </el-menu-item>
        </el-sub-menu>

        <el-sub-menu index="cmdb-mgmt">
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

        <el-menu-item index="/terminal">
          <el-icon><Promotion /></el-icon>
          <span>SSH终端</span>
        </el-menu-item>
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
  overflow: hidden;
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
  font-weight: 500;
  font-size: 14px;
  letter-spacing: 2px;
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
    linear-gradient(rgba(0, 240, 255, 0.10) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 0, 229, 0.08) 1px, transparent 1px);
  background-size: 40px 40px;
  animation: gridPulse 3s ease-in-out infinite;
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
