// router.js

import Vue from 'vue';
import VueRouter from 'vue-router';

const originalPush = VueRouter.prototype.push;
VueRouter.prototype.push = function push(location) {
  return originalPush.call(this, location).catch(err => err);
};

Vue.use(VueRouter);

const routes = [
  {
    path: '/',
    redirect: () => {
      const role = sessionStorage.getItem('user_role');
      const hasLogin = !!sessionStorage.getItem('user_id');
      if (hasLogin) {
        return Number(role) === 0 ? '/adminhome' : '/userhome/welcome';
      }
      return '/login';
    }
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('@/pages/login/index.vue')
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/pages/register/index.vue')
  },

  // ⭐用户主界面
  {
    path: '/userhome',
    component: () => import('@/pages/userPages/index.vue'),
    children: [
      { path: '', redirect: 'welcome' },

      { path: 'welcome', name: 'welcome', component: () => import('@/pages/userPages/Welcome.vue') },
      { path: 'carbonMap', name: 'carbonMap', component: () => import('@/components/userComponent/carbonMap/index.vue') },
      { path: 'carbonSink', name: 'carbonSink', component: () => import('@/components/userComponent/carbonSink/index.vue') },
      { path: 'calculate', name: 'calculate', component: () => import('@/components/userComponent/calculate/index.vue') },
      { path: 'xtree', name: 'xtree', component: () => import('@/components/userComponent/xtree/index.vue') },
      { path: 'carbonKnowledge', name: 'carbonKnowledge', component: () => import('@/components/userComponent/carbonKnowledge/index.vue') },
      { path: 'carbonTrade', name: 'carbonTrade', component: () => import('@/components/userComponent/carbonTrade/index.vue') },



      // ⭐⭐ 知识探索与智能问答
      {
        path: 'knowledge',
        component: () => import('@/components/userComponent/knowledge/index.vue'),
        children: [
          { path: '', redirect: 'entity' },
          { path: 'entity', name: 'entity', component: () => import('@/components/userComponent/knowledge/entity/index.vue') },
          { path: 'entity/cropsGraph', component: () => import('@/components/userComponent/knowledge/entity/cropsGraph/index.vue') },
          { path: 'entity/knowledgeGraph', component: () => import('@/components/userComponent/knowledge/entity/knowledgeGraph/index.vue') },
          { path: 'entity/carbonGraph', component: () => import('@/components/userComponent/knowledge/entity/carbonGraph/index.vue') },
          { path: 'relation', name: 'relation', component: () => import('@/components/userComponent/knowledge/relation/index.vue') },
          { path: 'path', name: 'path', component: () => import('@/components/userComponent/knowledge/path/index.vue') },
          { path: 'qa', name: 'qa', component: () => import('@/components/userComponent/knowledge/qa/index.vue') },
          { path: 'graph', name: 'graph', component: () => import('@/components/userComponent/knowledge/graph/index.vue') }
        ]
      }
    ]
  },

  // ⭐ Agent 智能对话系统
  { path: '/agent', name: 'agent', component: () => import('@/pages/agent/index.vue') },

  {
    path: '/adminhome',
    component: () => import('@/pages/adminPages/index.vue'),
    children: [
      { path: '', redirect: 'catalogue' },
      { path: 'catalogue', component: () => import('@/components/adminComponent/catalogue/index.vue') },
      { path: 'crops', component: () => import('@/components/adminComponent/crops/index.vue') },
      { path: 'knowledge', component: () => import('@/components/adminComponent/knowledge/index.vue') },
      { path: 'carbon', component: () => import('@/components/adminComponent/carbon/index.vue') },
      { path: 'user', component: () => import('@/components/adminComponent/userlist/index.vue') }
    ]
  }
];

const router = new VueRouter({
  routes
});

const whiteList = ['/login', '/register'];

router.beforeEach((to, _from, next) => {
  const userId = sessionStorage.getItem('user_id');
  const role = Number(sessionStorage.getItem('user_role'));

  if (!userId && !whiteList.includes(to.path)) {
    return next('/login');
  }

  if (userId && to.path === '/login') {
    return next(role === 0 ? '/adminhome' : '/userhome/welcome');
  }

  next();
});

export default router;