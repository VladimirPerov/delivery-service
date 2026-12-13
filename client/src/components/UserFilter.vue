<script setup>
import axios from 'axios';
import { ref, onBeforeMount } from 'vue';

const selectedUser = defineModel();
const users = ref([]);

onBeforeMount(async () => {
    const r = await axios.get('/api/users/');
    users.value = r.data;
});
</script>

<template>
    <div class="mb-3">
        <label class="form-label">
            Пользователь
            <select class="form-select" v-model="selectedUser">
                <option value="">Все пользователи</option>
                <option v-for="user in users" :key="user.id" :value="String(user.id)">{{ user.username }}</option>
            </select>
        </label>
    </div>
</template>
