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
