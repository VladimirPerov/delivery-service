import { defineStore } from 'pinia';
import { computed, ref } from 'vue';

export default defineStore('cart', () => {
    const items = ref([]);
    const count = computed(() => items.value.reduce((sum, item) => sum + item.quantity, 0));
    const total = computed(() => items.value.reduce((sum, item) => sum + Number(item.price) * item.quantity, 0));

    function add(product) {
        const stock = Math.floor(Number(product.stock_quantity));
        if (stock < 1) return;
        const item = items.value.find(row => row.id === product.id);
        if (item) {
            item.stock = stock;
            changeQuantity(item, 1);
        } else {
            items.value.push({ id: product.id, name: product.name, price: product.price, stock, quantity: 1 });
        }
    }

    function changeQuantity(item, change) {
        const quantity = item.quantity + change;
        if (quantity === 0) {
            items.value = items.value.filter(row => row.id !== item.id);
        } else if (quantity <= item.stock || change < 0) {
            item.quantity = quantity;
        }
    }

    function clear() {
        items.value = [];
    }

    return { items, count, total, add, changeQuantity, clear };
});
