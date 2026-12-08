<script setup>
import axios from 'axios';
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import useCartStore from '@/stores/cartStore';

const cart = useCartStore();
const router = useRouter();
const address = ref('');
const comment = ref('');
const error = ref('');
const submitting = ref(false);

async function checkout() {
    if (submitting.value || !cart.items.length) return;
    submitting.value = true;
    error.value = '';
    try {
        await axios.post('/api/orders/checkout/', {
            delivery_adress: address.value.trim(),
            comment: comment.value.trim(),
            items: cart.items.map(item => ({ product: item.id, quantity: item.quantity })),
        });
        cart.clear();
        await router.push('/orders');
    } catch (requestError) {
        const data = requestError.response?.data;
        const message = data?.items || data?.delivery_adress?.[0] || data?.detail;
        error.value = typeof message === 'string' ? message : 'Не удалось оформить заказ. Попробуйте ещё раз.';
    } finally {
        submitting.value = false;
    }
}
</script>

<template>
    <div class="container my-4">
        <h1 class="page-title">Корзина</h1>
        <template v-if="!cart.items.length">
            <p>Корзина пуста.</p>
            <router-link class="btn btn-primary" to="/products">В каталог</router-link>
        </template>
        <div v-else class="card p-3">
            <div v-for="item in cart.items" :key="item.id"
                 class="d-flex flex-wrap justify-content-between align-items-center gap-2 border-bottom py-2">
                <div>
                    <strong>{{ item.name }}</strong>
                    <div class="text-muted">{{ item.price }} ₽</div>
                </div>
                <div class="d-flex align-items-center gap-2">
                    <button class="btn btn-outline-secondary" type="button" aria-label="Уменьшить количество"
                            :disabled="submitting" @click="cart.changeQuantity(item, -1)">−</button>
                    <span>{{ item.quantity }}</span>
                    <button class="btn btn-outline-secondary" type="button" aria-label="Увеличить количество"
                            :disabled="submitting || item.quantity >= item.stock"
                            @click="cart.changeQuantity(item, 1)">+</button>
                </div>
            </div>
            <form class="mt-3" @submit.prevent="checkout">
                <p><strong>Итого: {{ cart.total.toFixed(2) }} ₽</strong> · Оплата при получении</p>
                <label class="form-label" for="delivery-address">Адрес доставки</label>
                <input id="delivery-address" v-model="address" class="form-control mb-3" required>
                <label class="form-label" for="order-comment">Комментарий</label>
                <textarea id="order-comment" v-model="comment" class="form-control mb-3" rows="2"></textarea>
                <p v-if="error" class="text-danger" role="alert">{{ error }}</p>
                <button class="btn btn-primary" :disabled="submitting">Оформить заказ</button>
            </form>
        </div>
    </div>
</template>
