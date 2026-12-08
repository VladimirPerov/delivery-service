<script setup>
import useProfileStore from '@/stores/profileStore';

import { ref } from 'vue';
import { useRouter } from 'vue-router';

const profileStore = useProfileStore();
const router = useRouter();

const username = ref("")
const password = ref("")
const error = ref('');

async function onLoginClick() {
    error.value = '';
    try {
        await profileStore.login(username.value, password.value);
        await router.replace(profileStore.homePage);
    } catch {
        error.value = 'Не удалось войти. Проверьте логин и пароль.';
    }
}

</script>


<template>
    <div class="d-flex justify-content-center p-4">
        <form style="width: 350px" @submit.prevent.stop="onLoginClick">
            <h1 class="page-title">Вход</h1>
            <div class="mb-3">
                <label class="form-label">Логин</label>
                <input v-model="username" required type="text" class="form-control" >
            </div>
            <div class="mb-3">
                <label class="form-label">Пароль</label>
                <input v-model="password" required type="password" class="form-control">
            </div>
            <button class="btn btn-primary">Войти</button>
            <router-link class="ms-3" to="/register">Зарегистрироваться</router-link>
            <p v-if="error" class="text-danger mt-2" role="alert">{{ error }}</p>
        </form>
    </div>
</template>

<style>
</style>
