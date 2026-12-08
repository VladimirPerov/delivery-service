<script setup>
import axios from 'axios';
import { ref } from 'vue';
import QrcodeVue from 'qrcode.vue';

const totp_url = ref('');

const key = ref('');
const status = ref('');

async function onGenerateClick() {
    const r = await axios.post('/api/profile/refresh-totp/');
    totp_url.value = r.data.url;
    status.value = '';
}

async function checkKey() {
    const r = await axios.post('/api/profile/validate-totp/', {
        key: key.value
    });
    status.value = r.data.status;
}
</script>

<template>
    <div class="container py-4">
        <section class="card mx-auto align-items-center gap-3 p-3 p-sm-4 totp-card">
            <h1 class="page-title mb-0 text-center">Двухфакторное подтверждение</h1>
            <button type="button" class="btn btn-primary" @click="onGenerateClick">Сгенерировать код</button>
            <QrcodeVue v-if="totp_url" :size="240" :value="totp_url" class="totp-qr" />

            <form class="text-center" @submit.prevent="checkKey">
                <label for="totp-code" class="form-label">Код из приложения</label>
                <div class="d-flex flex-wrap justify-content-center gap-2">
                    <input id="totp-code" class="form-control totp-input" type="text" v-model="key" required>
                    <button class="btn btn-success">Проверить</button>
                </div>
            </form>
            <p v-if="status" class="mb-0 text-center" role="status">{{ status }}</p>
        </section>
    </div>
</template>

<style scoped>
.totp-card {
    max-width: 28rem;
}

.totp-input {
    max-width: 9rem;
}

.totp-qr {
    max-width: 100%;
    height: auto;
}
</style>
