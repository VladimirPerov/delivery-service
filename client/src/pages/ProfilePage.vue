<script setup>
import axios from 'axios';
import { onBeforeMount, ref, watch } from 'vue';
import ColumnFilters from '@/components/ColumnFilters.vue';
import Pagination from '@/components/Pagination.vue';
import UserFilter from '@/components/UserFilter.vue';
import { storeToRefs } from 'pinia';
import useProfileStore from '@/stores/profileStore';

const { isSuperuser, userName, role } = storeToRefs(useProfileStore());

const profiles = ref([]);
const filterFields = [
  { name: 'user__id', label: 'ID пользователя', type: 'number' },
  { name: 'name__icontains', label: 'Имя' },
  { name: 'phone__icontains', label: 'Телефон' },
  { name: 'bonus_points', label: 'Бонусные баллы', type: 'number' },
];
const filters = ref({});
const page = ref(1);
const total = ref(0);
const selectedUser = ref("");
const stats = ref(null);

async function fetchProfiles(newPage = page.value) {
    page.value = newPage;
    const activeFilters = filters.value;
    const params = { ...activeFilters, user: selectedUser.value, page: newPage };
    const [list, summary] = await Promise.all([
        axios.get('/api/profiles/', { params }),
        isSuperuser.value ? axios.get('/api/profiles/stats/', { params }) : null,
    ]);
    if (params.user !== selectedUser.value || newPage !== page.value || activeFilters !== filters.value) return;
    profiles.value = list.data.results;
    total.value = list.data.count;
    stats.value = summary?.data;
}

onBeforeMount(fetchProfiles);
watch([selectedUser, filters], () => fetchProfiles(1));
</script>

<template>
    <div class="container my-4">
        <h1 class="page-title">{{ isSuperuser ? 'Профили' : 'Мой профиль' }}</h1>
        <UserFilter v-if="isSuperuser" v-model="selectedUser" />
        <ColumnFilters v-if="isSuperuser" :fields="filterFields" :apply-filters="values => filters = values" />
        <p v-if="stats" class="text-muted">
            Всего профилей: {{ stats.total }} · Клиентов: {{ stats.clients }} · Курьеров: {{ stats.couriers }}
        </p>
        <div v-for="profile in profiles" :key="profile.id" class="card p-3 mb-3"
             :class="{ 'profile-card': !isSuperuser }">
            <template v-if="isSuperuser">
                <div>Пользователь: {{ profile.user }}</div>
                <div>Имя: {{ profile.name || 'Не указано' }}</div>
                <div>Телефон: {{ profile.phone || 'Не указан' }}</div>
                <div>Бонусные баллы: {{ profile.bonus_points }}</div>
            </template>
            <dl v-else class="row mb-0">
                <dt class="col-sm-5">Логин</dt>
                <dd class="col-sm-7">{{ userName }}</dd>
                <dt class="col-sm-5">Имя</dt>
                <dd class="col-sm-7">{{ profile.name || 'Не указано' }}</dd>
                <dt class="col-sm-5">Роль</dt>
                <dd class="col-sm-7">{{ role === 'courier' ? 'Курьер' : 'Клиент' }}</dd>
                <dt class="col-sm-5">Телефон</dt>
                <dd class="col-sm-7">{{ profile.phone || 'Не указан' }}</dd>
                <dt class="col-sm-5">Электронная почта</dt>
                <dd class="col-sm-7 text-break">{{ profile.email || 'Не указана' }}</dd>
                <dt class="col-sm-5">Дата регистрации</dt>
                <dd class="col-sm-7">{{ profile.date_joined ? new Date(profile.date_joined).toLocaleDateString('ru-RU') : 'Не указана' }}</dd>
                <template v-if="role === 'courier'">
                    <dt class="col-sm-5">Доступность</dt>
                    <dd class="col-sm-7 mb-0">{{ profile.is_available ? 'Доступен для доставок' : 'Недоступен для доставок' }}</dd>
                </template>
                <template v-else>
                    <dt class="col-sm-5">Бонусные баллы</dt>
                    <dd class="col-sm-7 mb-0">{{ profile.bonus_points }}</dd>
                </template>
            </dl>
        </div>
        <Pagination v-if="isSuperuser" :page="page" :total="total" @change="fetchProfiles" />
    </div>
</template>

<style scoped>
.profile-card {
    max-width: 38rem;
}
</style>
