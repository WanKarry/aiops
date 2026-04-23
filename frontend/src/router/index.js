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
