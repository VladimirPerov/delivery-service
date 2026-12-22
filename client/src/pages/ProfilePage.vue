<script setup>
import axios from 'axios';
import bootstrap from 'bootstrap/dist/js/bootstrap.js';
import { onBeforeMount, ref, watch } from 'vue';
import ColumnFilters from '@/components/ColumnFilters.vue';
import Pagination from '@/components/Pagination.vue';
import UserFilter from '@/components/UserFilter.vue';
import { storeToRefs } from 'pinia';
import useProfileStore from '@/stores/profileStore';

const { isSuperuser } = storeToRefs(useProfileStore());

const profiles = ref([]);
const profileToEdit = ref({});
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

function onProfileEditClick(profile) {
    profileToEdit.value = { ...profile };
}

async function onUpdateProfile() {
    try {
        await axios.patch(`/api/profiles/${profileToEdit.value.id}/`, profileToEdit.value);
    } catch {
        alert("Не удалось сохранить профиль");
        return;
    }
    bootstrap.Modal.getInstance('#editProfileModal')?.hide();
    alert("Профиль изменён");
    await fetchProfiles();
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
            <dl class="row mb-0">
                <dt class="col-sm-5">Логин</dt>
                <dd class="col-sm-7 text-break">{{ profile.username || 'Не указан' }}</dd>
                <dt class="col-sm-5">Имя</dt>
                <dd class="col-sm-7">{{ profile.name || 'Не указано' }}</dd>
                <dt class="col-sm-5">Роль</dt>
                <dd class="col-sm-7">{{ profile.role_name }}</dd>
                <dt class="col-sm-5">Телефон</dt>
                <dd class="col-sm-7">{{ profile.phone || 'Не указан' }}</dd>
                <dt class="col-sm-5">Электронная почта</dt>
                <dd class="col-sm-7 text-break">{{ profile.email || 'Не указана' }}</dd>
                <dt class="col-sm-5">Дата регистрации</dt>
                <dd class="col-sm-7">{{ profile.date_joined ? new Date(profile.date_joined).toLocaleDateString('ru-RU') : 'Не указана' }}</dd>
                <template v-if="profile.role === 2">
                    <dt class="col-sm-5">Доступность</dt>
                    <dd class="col-sm-7 mb-0">{{ profile.is_available ? 'Доступен для доставок' : 'Недоступен для доставок' }}</dd>
                </template>
                <template v-if="isSuperuser || profile.role !== 2">
                    <dt class="col-sm-5">Бонусные баллы</dt>
                    <dd class="col-sm-7 mb-0">{{ profile.bonus_points }}</dd>
                </template>
            </dl>
            <button type="button" class="btn btn-outline-success btn-sm align-self-start mt-3"
                    @click="onProfileEditClick(profile)" data-bs-toggle="modal" data-bs-target="#editProfileModal">
                Изменить
            </button>
        </div>
        <Pagination v-if="isSuperuser" :page="page" :total="total" @change="fetchProfiles" />

        <div class="modal fade" id="editProfileModal" tabindex="-1" aria-labelledby="editProfileTitle">
            <div class="modal-dialog">
                <form class="modal-content" @submit.prevent="onUpdateProfile">
                    <div class="modal-header">
                        <h2 class="modal-title fs-5" id="editProfileTitle">Редактировать профиль {{ profileToEdit.username }}</h2>
                        <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Закрыть"></button>
                    </div>
                    <div class="modal-body">
                        <label class="form-label" for="editName">Имя</label>
                        <input id="editName" class="form-control mb-3" v-model="profileToEdit.name" maxlength="150">

                        <label class="form-label" for="editPhone">Телефон</label>
                        <input id="editPhone" type="tel" class="form-control mb-3" v-model="profileToEdit.phone" maxlength="20">

                        <label class="form-label" for="editEmail">Электронная почта</label>
                        <input id="editEmail" type="email" class="form-control mb-3" v-model="profileToEdit.email"
                               maxlength="254" :disabled="!profileToEdit.user">

                        <template v-if="isSuperuser">
                            <label class="form-label" for="editRole">Роль</label>
                            <select id="editRole" class="form-select mb-3" v-model="profileToEdit.role">
                                <option :value="0">Неопределённый</option>
                                <option :value="1">Клиент</option>
                                <option :value="2">Курьер</option>
                            </select>

                            <label class="form-label" for="editBonus">Бонусные баллы</label>
                            <input id="editBonus" type="number" class="form-control mb-3"
                                   v-model="profileToEdit.bonus_points" min="0" required>
                        </template>

                        <div v-if="profileToEdit.role === 2" class="form-check">
                            <input id="editAvailable" type="checkbox" class="form-check-input" v-model="profileToEdit.is_available">
                            <label class="form-check-label" for="editAvailable">Доступен для доставок</label>
                        </div>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
                        <button type="submit" class="btn btn-primary">Сохранить</button>
                    </div>
                </form>
            </div>
        </div>
    </div>
</template>

<style scoped>
.profile-card {
    max-width: 38rem;
}
</style>
