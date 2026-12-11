<script setup>
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import useProfileStore from '@/stores/profileStore';

const profileStore = useProfileStore();
const router = useRouter();
const username = ref('');
const password = ref('');
const error = ref('');
const submitting = ref(false);

async function onRegisterClick() {
    if (submitting.value) return;
    submitting.value = true;
    error.value = '';
    try {
        await profileStore.register(username.value, password.value);
        await router.replace(profileStore.homePage);
    } catch (requestError) {
        const response = requestError.response;
        const data = response?.data;
        const fallback = response
            ? `Не удалось зарегистрироваться (HTTP ${response.status}).`
            : 'Сервер недоступен. Проверьте, запущен ли Django.';
        error.value = data?.username?.[0] || data?.password?.[0] || data?.detail || fallback;
    } finally {
        submitting.value = false;
    }
}
</script>

<template>
    <div class="d-flex justify-content-center p-4">
        <form style="width: 350px" @submit.prevent="onRegisterClick">
            <h1 class="page-title">Регистрация</h1>
            <div class="mb-3">
                <label for="register-username" class="form-label">Логин</label>
                <input id="register-username" v-model="username" type="text" class="form-control"
                       autocomplete="username" maxlength="150" required>
            </div>
            <div class="mb-3">
                <label for="register-password" class="form-label">Пароль</label>
                <input id="register-password" v-model="password" type="password" class="form-control"
                       autocomplete="new-password" required>
            </div>
            <button class="btn btn-primary" :disabled="submitting">Зарегистрироваться</button>
            <p v-if="error" class="text-danger mt-2" role="alert">{{ error }}</p>
            <p class="mt-3 mb-0"><router-link to="/login">Уже есть аккаунт? Войти</router-link></p>
        </form>
    </div>
</template>
