// The one list of pages. The main menu is built from the routes that have a
// `label`, so adding a page to the template is one new line here and the menu
// follows. `show` limits a menu entry to people who are logged out ('guest')
// or logged in ('user'); `requiresLogin` sends everyone else to the log in page.
import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '@/views/HomeView.vue'
import HealthView from '@/views/HealthView.vue'
import FlowView from '@/views/FlowView.vue'
import LoginView from '@/views/LoginView.vue'
import RegisterView from '@/views/RegisterView.vue'
import VerifyEmailView from '@/views/VerifyEmailView.vue'
import AccountView from '@/views/AccountView.vue'
import { loadSession, session } from '@/stores/session.js'

const routes = [
  { path: '/', name: 'home', component: HomeView, meta: { label: 'Home' } },
  {
    path: '/login',
    name: 'login',
    component: LoginView,
    meta: { label: 'Log in', show: 'guest' },
  },
  {
    path: '/register',
    name: 'register',
    component: RegisterView,
    meta: { label: 'Register', show: 'guest' },
  },
  // The page the emailed link opens. No menu entry: nobody browses to it.
  { path: '/account/verify-email/:key', name: 'verify-email', component: VerifyEmailView },
  {
    path: '/account',
    name: 'account',
    component: AccountView,
    meta: { label: 'Account', show: 'user', requiresLogin: true },
  },
  { path: '/health', name: 'health', component: HealthView, meta: { label: 'Health' } },
  // spadetrack's Flow view: the code map, with a stored trace laid over it.
  { path: '/flow', name: 'flow', component: FlowView, meta: { label: 'Flow' } },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

export const menuItems = routes
  .filter((route) => route.meta && route.meta.label)
  .map((route) => ({ name: route.name, path: route.path, label: route.meta.label, show: route.meta.show }))

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// Runs before every page change. The first time, it asks Django who is logged
// in, so a refresh on /account keeps you there instead of bouncing you out.
router.beforeEach(async (to) => {
  if (!session.ready) {
    try {
      await loadSession()
    } catch {
      session.ready = true // back end down: carry on as logged out
    }
  }
  if (to.meta.requiresLogin && !session.user) {
    return { name: 'login', query: { next: to.fullPath } }
  }
})

export default router
