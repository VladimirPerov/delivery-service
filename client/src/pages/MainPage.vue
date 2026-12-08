<script setup>
import axios from 'axios';
import { onBeforeMount, ref } from 'vue';
import useProfileStore from '@/stores/profileStore';
import useCartStore from '@/stores/cartStore';

const profile = useProfileStore();
const cart = useCartStore();
const order = ref(null);
const delivery = ref(null);
const count = ref(0);
const loading = ref(false);
const error = ref(false);

const deliveryStatuses = {
    assigned: 'Назначена',
    in_transit: 'В пути',
    delivered: 'Доставлена',
    failed: 'Ошибка доставки',
};

onBeforeMount(async () => {
    if (!profile.isAuthenticated) return;
    loading.value = true;
    try {
        if (profile.role === 'client') {
            const { data } = await axios.get('/api/orders/', { params: { page: 1 } });
            order.value = data.results[0] ?? null;
        } else if (profile.role === 'courier') {
            const { data } = await axios.get('/api/deliveries/', {
                params: { page: 1, delivery_status: 'in_transit' },
            });
            delivery.value = data.results[0] ?? null;
            if (!delivery.value) {
                const { data } = await axios.get('/api/deliveries/stats/', {
                    params: { delivery_status: 'assigned' },
                });
                count.value = data.total;
            }
        } else if (profile.isSuperuser) {
            const { data } = await axios.get('/api/orders/stats/', { params: { status: 'created' } });
            count.value = data.total;
        }
    } catch {
        error.value = true;
    } finally {
        loading.value = false;
    }
});
</script>

<template>
    <div class="container my-4">
        <h1 class="page-title">Главная страница</h1>
        <template v-if="profile.isAuthenticated">
            <section class="card shadow-sm mt-3">
                <div class="card-body">
                    <p v-if="loading" class="mb-0" role="status">Загрузка…</p>
                    <p v-else-if="error" class="mb-0 text-danger" role="alert">Не удалось загрузить данные.</p>
                    <template v-else-if="profile.role === 'client'">
                        <h2 class="h5">Последний заказ</h2>
                        <template v-if="order">
                            <p class="mb-1">Заказ №{{ order.id }} · {{ order.total_price }} ₽</p>
                            <p v-if="order.status === 'cancelled'" class="mb-2">Заказ отменён</p>
                            <p v-else class="mb-2">
                                Доставка: {{ deliveryStatuses[order.delivery_status] || 'Ожидает назначения' }}
                            </p>
                            <router-link to="/orders">Мои заказы</router-link>
                        </template>
                        <p v-else class="mb-0">У вас пока нет заказов.</p>
                    </template>
                    <template v-else-if="profile.role === 'courier'">
                        <h2 class="h5">Доставки в работе</h2>
                        <template v-if="delivery">
                            <p class="mb-1">Доставка №{{ delivery.id }} · В пути</p>
                            <p v-if="delivery.delivery_adress" class="mb-0">{{ delivery.delivery_adress }}</p>
                        </template>
                        <p v-else class="mb-0">Назначено доставок: {{ count }}</p>
                    </template>
                    <template v-else>
                        <h2 class="h5">Новые заказы</h2>
                        <p class="mb-0">Со статусом «Создан»: {{ count }}</p>
                    </template>
                </div>
            </section>
            <div class="d-flex flex-wrap gap-2 mt-3">
                <router-link class="btn btn-primary" :to="profile.homePage">
                    {{ profile.isSuperuser ? 'Управление заказами' : profile.role === 'courier' ? 'Мои доставки' : 'Открыть каталог' }}
                </router-link>
                <router-link v-if="profile.role === 'client' && cart.count" class="btn btn-outline-primary" to="/cart">
                    В корзину ({{ cart.count }})
                </router-link>
            </div>
        </template>
        <router-link v-else class="btn btn-primary" to="/login">Войти</router-link>
    </div>
</template>

<style>
</style>
