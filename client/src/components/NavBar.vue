<script setup>
import useProfileStore from '@/stores/profileStore';
import useCartStore from '@/stores/cartStore';
import { storeToRefs } from 'pinia';
import { useRouter } from 'vue-router';


const profileStore = useProfileStore();
const cart = useCartStore();
const router = useRouter();
const {
    isAuthenticated,
    userName,
    role
} = storeToRefs(profileStore)

const adminLinks = [
    { path: '/categories', label: 'Категории' },
    { path: '/products', label: 'Товары' },
    { path: '/profiles', label: 'Профили' },
    { path: '/orders', label: 'Заказы' },
    { path: '/order-items', label: 'Позиции заказов' },
    { path: '/deliveries', label: 'Доставки' },
    { path: '/payments', label: 'Платежи' },
];

async function onLogoutButtonClick() {
    await profileStore.logout();
    await router.replace('/login');
}
</script>

<template>
    <nav class="navbar navbar-expand-lg bg-body-tertiary mb-4">
        <div class="container-fluid">
            <router-link class="navbar-brand" to="/">Доставка</router-link>
            <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav"
                aria-controls="navbarNav" aria-expanded="false" aria-label="Toggle navigation">
                <span class="navbar-toggler-icon"></span>
            </button>
            <div class="collapse navbar-collapse justify-content-between" id="navbarNav">
                <ul class="navbar-nav">
                    <li class="nav-item">
                        <router-link class="nav-link" to="/">Главная</router-link>
                    </li>
                    <template v-if="isAuthenticated">
                        <li v-if="role === 'admin'" class="nav-item dropdown">
                            <button class="nav-link dropdown-toggle" type="button" data-bs-toggle="dropdown"
                                aria-expanded="false">Управление</button>
                            <ul class="dropdown-menu">
                                <li v-for="link in adminLinks" :key="link.path">
                                    <router-link class="dropdown-item" :to="link.path">{{ link.label }}</router-link>
                                </li>
                                <li><a class="dropdown-item" href="/admin/" target="_blank">Админка Django</a></li>
                            </ul>
                        </li>
                        <template v-if="role === 'client'">
                            <li class="nav-item"><router-link class="nav-link" to="/products">Каталог</router-link></li>
                            <li class="nav-item">
                                <router-link class="nav-link" to="/cart">Корзина ({{ cart.count }})</router-link>
                            </li>
                            <li class="nav-item"><router-link class="nav-link" to="/orders">Мои заказы</router-link></li>
                        </template>
                        <li v-if="role === 'courier'" class="nav-item">
                            <router-link class="nav-link" to="/deliveries">Мои доставки</router-link>
                        </li>
                        <li v-if="role !== 'admin'" class="nav-item">
                            <router-link class="nav-link" to="/profiles">Мой профиль</router-link>
                        </li>
                        <li v-if="role !== 'client'" class="nav-item">
                            <router-link class="nav-link" to="/totp">TOTP</router-link>
                        </li>
                    </template>
                </ul>

                <div class="d-flex align-items-center gap-3">
                    <template v-if="isAuthenticated">
                        <span class="navbar-text">Авторизован: <strong>{{ userName }}</strong></span>
                        <button class="btn btn-outline-danger btn-sm" @click="onLogoutButtonClick">
                            Выйти
                        </button>
                    </template>
                    <template v-else>
                        <router-link class="btn btn-outline-primary btn-sm" to="/login">Войти</router-link>
                    </template>
                </div>
            </div>
        </div>
    </nav>
</template>
