<script setup>
import axios from 'axios';
import { ref } from 'vue';
import QrcodeVue from 'qrcode.vue';

const totp_url = ref('');

const key = ref('');
const status = ref('');

async function onGenerateClick() {
    try {
        const r = await axios.post('/api/profile/refresh-totp/');
        totp_url.value = r.data.url;
        status.value = '';
    } catch (error) {
        if (error.response?.status !== 403) throw error;
        status.value = 'Сначала подтвердите код из приложения.';
    }
}

async function checkKey() {
    const r = await axios.post('/api/profile/validate-totp/', {
        key: key.value
    });
    status.value = r.data.status;
}
</script>

<template>
    <div style="display: grid; gap: 8px;">
        <button @click="onGenerateClick" class="btn btn-primary">Сгенерировать код</button>
        <QrcodeVue v-if="totp_url" :size="300" :value="totp_url" />

        <form class="row" style="gap: 4px;" @submit.prevent="checkKey">
            <input class="form-control col" type="text" aria-label="Одноразовый код" v-model="key" required>
            <button class="btn btn-success col-auto">Проверить</button>
        </form>
        {{ status }}
    </div>
</template>
