<script setup>
import NavBar from './components/NavBar.vue'
import useProfileStore from './stores/profileStore'
import { storeToRefs } from 'pinia'

const profileStore = useProfileStore();
const { isAuthenticated, userName } = storeToRefs(profileStore);
const publicPages = ['/', '/login', '/register'];
</script>

<template>
  <nav-bar></nav-bar>
  <div>
    <router-view v-if="isAuthenticated || publicPages.includes($route.matched[0]?.path)" :key="userName"></router-view>
    <div v-else class="container">
      Для просмотра данных <router-link to="/login">войдите в приложение</router-link>.
    </div>
  </div>
</template>
<style>
body {
  --accent: #216747;
  --accent-hover: #194f36;
  --bs-link-color-rgb: 33, 103, 71;
  --bs-link-hover-color-rgb: 25, 79, 54;
  background-color: #f5f8f6;
}

.site-nav {
  background-color: #fff;
  border-bottom: 1px solid #dce8df;
}

.site-nav .container-fluid {
  max-width: 1320px;
}

.site-nav .navbar-brand {
  color: var(--accent);
  font-weight: 750;
}

.site-nav .nav-link {
  border-radius: .5rem;
  padding-inline: .65rem;
}

.site-nav .nav-link.active, .site-nav .dropdown-item.active {
  background-color: #e2f1e7;
  color: var(--accent);
}

.btn-primary, .btn-outline-primary {
  --bs-btn-border-color: var(--accent);
  --bs-btn-hover-bg: var(--accent-hover);
  --bs-btn-hover-border-color: var(--accent-hover);
  --bs-btn-active-bg: var(--accent-hover);
  --bs-btn-active-border-color: var(--accent-hover);
  --bs-btn-disabled-border-color: var(--accent);
  --bs-btn-focus-shadow-rgb: 33, 103, 71;
}

.btn-primary {
  --bs-btn-bg: var(--accent);
  --bs-btn-disabled-bg: var(--accent);
}

.btn-outline-primary {
  --bs-btn-color: var(--accent);
  --bs-btn-disabled-color: var(--accent);
}

.pagination {
  --bs-pagination-active-bg: var(--accent);
  --bs-pagination-active-border-color: var(--accent);
}

.card {
  --bs-card-border-color: #dce8df;
  --bs-card-border-radius: .9rem;
  --bs-card-cap-bg: #f2f7f3;
}

.catalog-grid .card {
  box-shadow: 0 .2rem .7rem rgb(24 71 47 / 7%);
}

.page-title {
  color: var(--accent-hover);
  font-size: 2rem;
  font-weight: 700;
}
</style>
