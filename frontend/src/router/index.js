import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/Register.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/',
    component: () => import('@/layout/MainLayout.vue'),
    redirect: '/cmdb/hosts',
    meta: { requiresAuth: true },
    children: [
      {
        path: 'users',
        name: 'UserManagement',
        component: () => import('@/views/users/UserList.vue'),
        meta: { title: '用户管理' },
      },
      {
        path: 'usergroups',
        name: 'UserGroupManagement',
        component: () => import('@/views/users/UserGroupList.vue'),
        meta: { title: '用户组管理' },
      },
      {
        path: 'roles',
        name: 'RoleManagement',
        component: () => import('@/views/users/RoleList.vue'),
        meta: { title: '角色管理' },
      },
      {
        path: 'cmdb/hosts',
        name: 'HostManagement',
        component: () => import('@/views/cmdb/HostList.vue'),
        meta: { title: '主机管理' },
      },
      {
        path: 'cmdb/hostgroups',
        name: 'HostGroupManagement',
        component: () => import('@/views/cmdb/HostGroupList.vue'),
        meta: { title: '主机组管理' },
      },
      {
        path: 'terminal/:hostId?',
        name: 'Terminal',
        component: () => import('@/views/terminal/Terminal.vue'),
        meta: { title: 'SSH终端' },
      },
      {
        path: 'ansible/hosts',
        name: 'AnsibleHosts',
        component: () => import('@/views/ansible/AnsibleHostList.vue'),
        meta: { title: 'Ansible节点' },
      },
      {
        path: 'ansible/credentials',
        name: 'AnsibleCredentials',
        component: () => import('@/views/ansible/CredentialList.vue'),
        meta: { title: '凭据管理' },
      },
      {
        path: 'ansible/inventories',
        name: 'AnsibleInventories',
        component: () => import('@/views/ansible/InventoryList.vue'),
        meta: { title: '主机清单' },
      },
      {
        path: 'ansible/adhoc',
        name: 'AnsibleAdHoc',
        component: () => import('@/views/ansible/AdHoc.vue'),
        meta: { title: 'Ad-Hoc执行' },
      },
      {
        path: 'ansible/playbooks',
        name: 'AnsiblePlaybooks',
        component: () => import('@/views/ansible/PlaybookList.vue'),
        meta: { title: 'Playbook管理' },
      },
      {
        path: 'ansible/history',
        name: 'AnsibleHistory',
        component: () => import('@/views/ansible/TaskHistory.vue'),
        meta: { title: '执行历史' },
      },
      {
        path: 'database/instances',
        name: 'DatabaseInstances',
        component: () => import('@/views/database/InstanceList.vue'),
        meta: { title: '数据库实例' },
      },
      {
        path: 'database/instances/:id',
        name: 'DatabaseInstanceDetail',
        component: () => import('@/views/database/InstanceDetail.vue'),
        meta: { title: '数据库管理' },
      },
      {
        path: 'database/sql-audit',
        name: 'SQLAudit',
        component: () => import('@/views/database/SQLAudit.vue'),
        meta: { title: 'SQL审核' },
      },
      {
        path: 'jenkins/jobs',
        name: 'JenkinsJobs',
        component: () => import('@/views/jenkins/JobList.vue'),
        meta: { title: 'Jenkins项目' },
      },
      {
        path: 'jenkins/jobs/:name',
        name: 'JenkinsJobDetail',
        component: () => import('@/views/jenkins/JobDetail.vue'),
        meta: { title: '项目详情' },
      },
      {
        path: 'jenkins/settings',
        name: 'JenkinsSettings',
        component: () => import('@/views/jenkins/JenkinsSettings.vue'),
        meta: { title: 'Jenkins配置' },
      },
      {
        path: 'zabbix/monitor',
        name: 'ZabbixMonitor',
        component: () => import('@/views/zabbix/ZabbixMonitor.vue'),
        meta: { title: 'Zabbix监控' },
      },
      {
        path: 'zabbix/settings',
        name: 'ZabbixSettings',
        component: () => import('@/views/zabbix/ZabbixSettings.vue'),
        meta: { title: 'Zabbix配置' },
      },
      {
        path: 'docker/containers',
        name: 'DockerContainers',
        component: () => import('@/views/docker/DockerContainers.vue'),
        meta: { title: 'Docker容器' },
      },
      {
        path: 'docker/images',
        name: 'DockerImages',
        component: () => import('@/views/docker/DockerImages.vue'),
        meta: { title: 'Docker镜像' },
      },
      {
        path: 'docker/settings',
        name: 'DockerSettings',
        component: () => import('@/views/docker/DockerSettings.vue'),
        meta: { title: 'Docker配置' },
      },
      {
        path: 'es/cluster',
        name: 'ESCluster',
        component: () => import('@/views/elasticsearch/ESCluster.vue'),
        meta: { title: 'ES集群管理' },
      },
      {
        path: 'es/kibana',
        name: 'KibanaView',
        component: () => import('@/views/elasticsearch/KibanaView.vue'),
        meta: { title: 'Kibana可视化' },
      },
      {
        path: 'es/settings',
        name: 'ESSettings',
        component: () => import('@/views/elasticsearch/ESSettings.vue'),
        meta: { title: 'ES配置' },
      },
      {
        path: 'gitlab/settings',
        name: 'GitLabSettings',
        component: () => import('@/views/gitlab/GitLabSettings.vue'),
        meta: { title: 'GitLab配置' },
      },
      {
        path: 'gitlab/projects',
        name: 'GitLabProjects',
        component: () => import('@/views/gitlab/ProjectList.vue'),
        meta: { title: '项目管理' },
      },
      {
        path: 'gitlab/projects/:id',
        name: 'GitLabProjectDetail',
        component: () => import('@/views/gitlab/ProjectDetail.vue'),
        meta: { title: '项目详情' },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('access_token')
  if (to.meta.requiresAuth !== false && !token) {
    next('/login')
  } else {
    next()
  }
})

export default router
