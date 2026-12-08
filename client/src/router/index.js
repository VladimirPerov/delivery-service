import { createRouter, createWebHistory } from 'vue-router'

import LoginPage from '@/pages/LoginPage.vue'
import RegisterPage from '@/pages/RegisterPage.vue'
import TOTPPage from '@/pages/TOTPPage.vue'
import MainPage from '@/pages/MainPage.vue'

import CategoryPage from '@/pages/CategoryPage.vue'
import ProductPage from '@/pages/ProductPage.vue'
import ProfilePage from '@/pages/ProfilePage.vue'
import OrderPage from '@/pages/OrderPage.vue'
import OrderItemPage from '@/pages/OrderItemPage.vue'
import DeliveryPage from '@/pages/DeliveryPage.vue'
import PaymentPage from '@/pages/PaymentPage.vue'
import CartPage from '@/pages/CartPage.vue'
import useProfileStore from '@/stores/profileStore'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  linkActiveClass: 'active',
  linkExactActiveClass: 'active-exact',
  routes: [
    {
      path: "/",
      component: MainPage
    },
    {
      path: "/login",
      component: LoginPage
    },
    {
      path: "/register",
      component: RegisterPage
    },
    {
      path: "/totp",
      component: TOTPPage,
      meta: { roles: ['admin', 'courier'] }
    },
    { 
      path: '/categories', 
      component: CategoryPage,
      meta: { roles: ['admin'] }
    },
    { 
      path: '/products', 
      component: ProductPage,
      meta: { roles: ['admin', 'client'] }
    },
    { 
      path: '/profiles', 
      component: ProfilePage,
      meta: { roles: ['admin', 'client', 'courier'] }
    },
    { 
      path: '/orders', 
      component: OrderPage,
      meta: { roles: ['admin', 'client'] }
    },
    { 
      path: '/order-items', 
      component: OrderItemPage,
      meta: { roles: ['admin'] }
    },
    { 
      path: '/deliveries', 
      component: DeliveryPage,
      meta: { roles: ['admin', 'courier'] }
    },
    { 
      path: '/payments', 
      component: PaymentPage,
      meta: { roles: ['admin'] }
    },
    {
      path: '/cart',
      component: CartPage,
      meta: { roles: ['client'] }
    },
  ],
})

router.beforeEach(async (to) => {
  const profile = useProfileStore()
  const allowedRoles = to.meta.roles
  if (!profile.loaded) {
    try {
      await profile.fetchMe()
    } catch {
      if (allowedRoles) return '/login'
    }
  }
  if (!allowedRoles) return
  if (!profile.isAuthenticated) return '/login'
  if (!allowedRoles.includes(profile.role)) return profile.homePage
})

export default router
