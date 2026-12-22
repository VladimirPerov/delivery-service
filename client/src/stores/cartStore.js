import axios from 'axios';
import { defineStore } from 'pinia';
import { computed, ref } from 'vue';

export default defineStore('cart', () => {
    const items = ref([]);
    const total = computed(() => {
        let sum = 0;
        for (const item of items.value) {
            sum += Number(item.price) * item.quantity;
        }
        return sum;
    });

    async function loadCart() {
        try {
            const r = await axios.get('/api/orders/cart/');
            items.value = r.data;
        } catch {
            alert('Не удалось загрузить корзину');
        }
    }

    async function saveCart() {
        const data = items.value.map(item => ({ product: item.id, quantity: item.quantity }));

        try {
            await axios.post('/api/orders/cart/', data);
        } catch {
            alert('Не удалось сохранить корзину');
        }
    }

    function add(product) {
        const stock = Math.floor(Number(product.stock_quantity));
        if (stock < 1) return;
        const item = items.value.find(row => row.id === product.id);
        if (item) {
            item.stock = stock;
            changeQuantity(item, 1);
        } else {
            items.value.push({ id: product.id, name: product.name, price: product.price, stock, quantity: 1 });
            saveCart();
        }
    }

    function changeQuantity(item, change) {
        const quantity = item.quantity + change;
        if (quantity === 0) {
            items.value = items.value.filter(row => row.id !== item.id);
        } else if (quantity <= item.stock || change < 0) {
            item.quantity = quantity;
        } else {
            return;
        }
        saveCart();
    }

    function clear() {
        items.value = [];
    }

    return { items, total, add, changeQuantity, clear, loadCart };
});
