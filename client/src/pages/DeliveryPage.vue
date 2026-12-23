<script setup>
import axios from 'axios';
import ColumnFilters from '@/components/ColumnFilters.vue';
import Pagination from '@/components/Pagination.vue';
import UserFilter from '@/components/UserFilter.vue';
import { onBeforeMount, ref, watch } from 'vue';
import { storeToRefs } from 'pinia';
import useProfileStore from '@/stores/profileStore';

const { isSuperuser } = storeToRefs(useProfileStore());

const statuses = {
  assigned: "Назначена",
  in_transit: "В пути",
  delivered: "Доставлена",
  failed: "Ошибка доставки"
};
const filterFields = [
  { name: 'id', label: 'Номер доставки', type: 'number' },
  { name: 'order__id', label: 'Номер заказа', type: 'number' },
  { name: 'delivery_status', label: 'Статус', options: statuses },
  { name: 'courier__username__icontains', label: 'Логин курьера' },
];
const filters = ref({});
const page = ref(1);
const total = ref(0);
const selectedUser = ref("");
const stats = ref(null);

const deliveries = ref([]);
const orders = ref([]);
const couriers = ref([]);
const unavailableCourier = ref(null);

const deliveryToAdd = ref({
  order: null,
  courier: null,
  delivery_status: 'assigned',
  assigned_at: null,
  arrival_time: null
});

const deliveryToEdit = ref({});

function formatDateForInput(datetimeStr) {
  if (!datetimeStr) return '';
  const date = new Date(datetimeStr);
  if (isNaN(date.getTime())) return datetimeStr;
  const pad = (n) => (n < 10 ? '0' + n : n);
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

async function fetchDeliveries(newPage = page.value) {
  page.value = newPage;
  const activeFilters = filters.value;
  const params = { ...activeFilters, user: selectedUser.value, page: newPage };
  const [list, summary] = await Promise.all([
    axios.get("/api/deliveries/", { params }),
    isSuperuser.value ? axios.get("/api/deliveries/stats/", { params }) : null,
  ]);
  if (params.user !== selectedUser.value || newPage !== page.value || activeFilters !== filters.value) return;
  deliveries.value = list.data.results;
  total.value = list.data.count;
  stats.value = summary?.data;
}

async function fetchOrders() {
  const r = await axios.get("/api/orders/");
  orders.value = r.data;
}

async function fetchCouriers() {
  const r = await axios.get("/api/users/", { params: { profile__role: 2, profile__is_available: true } });
  couriers.value = r.data;
}

async function onDeliveryAdd() {
  const payload = {
    ...deliveryToAdd.value,
    assigned_at: deliveryToAdd.value.assigned_at ? new Date(deliveryToAdd.value.assigned_at).toISOString() : null,
    arrival_time: deliveryToAdd.value.arrival_time ? new Date(deliveryToAdd.value.arrival_time).toISOString() : null
  };
  try {
    await axios.post("/api/deliveries/", payload);
  } catch {
    alert("Не удалось добавить доставку");
    return;
  }
  alert("Доставка добавлена");
  deliveryToAdd.value = {
    order: null,
    courier: null,
    delivery_status: 'assigned',
    assigned_at: null,
    arrival_time: null
  };
  await fetchDeliveries();
}

function onDeliveryEditClick(delivery) {
  unavailableCourier.value = null;
  if (delivery.courier && !couriers.value.some(c => c.id === delivery.courier)) {
    unavailableCourier.value = delivery;
  }
  deliveryToEdit.value = {
    ...delivery,
    assigned_at: formatDateForInput(delivery.assigned_at),
    arrival_time: formatDateForInput(delivery.arrival_time)
  };
}

async function onUpdateDelivery() {
  const payload = isSuperuser.value ? {
    ...deliveryToEdit.value,
    assigned_at: deliveryToEdit.value.assigned_at ? new Date(deliveryToEdit.value.assigned_at).toISOString() : null,
    arrival_time: deliveryToEdit.value.arrival_time ? new Date(deliveryToEdit.value.arrival_time).toISOString() : null
  } : { delivery_status: deliveryToEdit.value.delivery_status };
  try {
    await axios.patch(`/api/deliveries/${deliveryToEdit.value.id}/`, payload);
  } catch (error) {
    if (error.response?.status === 403) {
      alert(error.response.data.detail);
    } else {
      alert("Не удалось изменить доставку");
    }
    return;
  }
  alert("Доставка изменена");
  await fetchDeliveries(Object.keys(filters.value).length ? 1 : page.value);
}

async function onRemoveClick(delivery) {
  if (!confirm(`Удалить доставку №${delivery.id}?`)) return;
  await axios.delete(`/api/deliveries/${delivery.id}/`);
  if (deliveries.value.length === 1 && page.value > 1) page.value--;
  await fetchDeliveries();
}

onBeforeMount(async () => {
  await Promise.all([
    fetchDeliveries(),
    isSuperuser.value ? fetchOrders() : null,
    isSuperuser.value ? fetchCouriers() : null
  ]);
});
watch([selectedUser, filters], () => fetchDeliveries(1));
</script>

<template>
  <div class="container my-4">
    <h1 class="page-title">{{ isSuperuser ? 'Управление доставками' : 'Мои доставки' }}</h1>
    <UserFilter v-if="isSuperuser" v-model="selectedUser" />
    <router-link v-else class="btn btn-outline-secondary mb-3" to="/totp">Подтвердить код TOTP</router-link>

    <form v-if="isSuperuser" @submit.prevent.stop="onDeliveryAdd" class="card p-3 mb-4 shadow-sm">
      <h5 class="mb-3">Добавить новую доставку</h5>
      <div class="row g-3">
        <div class="col-md-6">
          <div class="form-floating">
            <select class="form-select" v-model="deliveryToAdd.order" id="newOrder">
              <option :value="null">Без заказа</option>
              <option :value="o.id" v-for="o in orders" :key="o.id">
                Заказ #{{ o.id }}
              </option>
            </select>
            <label for="newOrder">Заказ</label>
          </div>
        </div>

        <div class="col-md-6">
          <div class="form-floating">
            <select class="form-select" v-model="deliveryToAdd.courier" id="newCourier">
              <option :value="null">Не назначен</option>
              <option :value="c.id" v-for="c in couriers" :key="c.id">
                {{ c.username || `Пользователь #${c.id}` }}
              </option>
            </select>
            <label for="newCourier">Курьер</label>
          </div>
        </div>

        <div class="col-md-4">
          <div class="form-floating">
            <select class="form-select" v-model="deliveryToAdd.delivery_status" id="newStatus">
              <option value="assigned">Назначена</option>
              <option value="in_transit">В пути</option>
              <option value="delivered">Доставлена</option>
              <option value="failed">Ошибка доставки</option>
            </select>
            <label for="newStatus">Статус доставки</label>
          </div>
        </div>

        <div class="col-md-4">
          <div class="form-floating">
            <input 
              type="datetime-local" 
              class="form-control" 
              v-model="deliveryToAdd.assigned_at" 
              id="newAssignedAt" 
            />
            <label for="newAssignedAt">Время назначения</label>
          </div>
        </div>

        <div class="col-md-4">
          <div class="form-floating">
            <input 
              type="datetime-local" 
              class="form-control" 
              v-model="deliveryToAdd.arrival_time" 
              id="newArrivalTime" 
            />
            <label for="newArrivalTime">Время вручения</label>
          </div>
        </div>

        <div class="col-12">
          <button class="btn btn-primary w-100">Добавить доставку</button>
        </div>
      </div>
    </form>

    <ColumnFilters v-if="isSuperuser" :fields="filterFields" :apply-filters="values => filters = values" />
    <div class="card shadow-sm">
      <div v-if="stats" class="card-header">
        Всего доставок: {{ stats.total }} · В пути: {{ stats.in_transit }} · Доставлено: {{ stats.delivered }}
      </div>
      <div class="card-body">
        <div v-if="deliveries.length === 0" class="text-center text-muted py-3">
          Доставки не найдены.
        </div>
        <div 
          v-for="item in deliveries" 
          :key="item.id" 
          class="d-flex flex-wrap gap-2 justify-content-between align-items-start border-bottom py-2"
        >
          <div>
            <strong>Доставка #{{ item.id }}</strong> 
            <span v-if="item.order"> (Заказ #{{ item.order }})</span> — 
            <span class="badge bg-info text-dark">{{ statuses[item.delivery_status] || item.delivery_status }}</span>
            <div v-if="isSuperuser" class="text-muted small">
              Курьер: {{ item.courier_username || 'Не назначен' }}
            </div>
            <div v-if="item.delivery_adress" class="text-muted small">Адрес: {{ item.delivery_adress }}</div>
            <div v-if="item.client_phone" class="text-muted small">Телефон: {{ item.client_phone }}</div>
            <div v-if="item.comment" class="small text-break">Комментарий: {{ item.comment }}</div>
            <div v-if="item.assigned_at" class="text-muted small">
              Время назначения: {{ new Date(item.assigned_at).toLocaleString('ru-RU') }}
            </div>
            <div v-if="item.arrival_time" class="text-muted small">
              Время вручения: {{ new Date(item.arrival_time).toLocaleString('ru-RU') }}
            </div>
            <details v-if="item.order" class="mt-2">
              <summary>Состав заказа</summary>
              <p v-if="!item.order_lines.length" class="text-muted mb-0">В заказе пока нет товаров.</p>
              <ul v-else class="mb-0">
                <li v-for="line in item.order_lines" :key="line.id">
                  {{ line.name }} × {{ line.quantity }} <span class="text-muted">({{ line.price_at_time }} ₽ за ед.)</span>
                </li>
              </ul>
            </details>
          </div>
          <div class="btn-group">
            <button
              class="btn btn-outline-success btn-sm"
              @click="onDeliveryEditClick(item)"
              data-bs-toggle="modal"
              data-bs-target="#editDeliveryModal">
              {{ isSuperuser ? 'Изменить' : 'Изменить статус' }}
            </button>
            <button v-if="isSuperuser" class="btn btn-outline-danger btn-sm" @click="onRemoveClick(item)">
              Удалить
            </button>
          </div>
        </div>
      </div>
    </div>

    <Pagination :page="page" :total="total" @change="fetchDeliveries" />

    <div class="modal fade" id="editDeliveryModal" tabindex="-1">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h1 class="modal-title fs-5">{{ isSuperuser ? 'Редактировать доставку' : 'Изменить статус доставки' }}</h1>
            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <div class="modal-body">
            <div v-if="isSuperuser" class="mb-3">
              <div class="form-floating">
                <select class="form-select" v-model="deliveryToEdit.order" id="editOrder">
                  <option :value="null">Без заказа</option>
                  <option :value="o.id" v-for="o in orders" :key="o.id">
                    Заказ #{{ o.id }}
                  </option>
                </select>
                <label for="editOrder">Заказ</label>
              </div>
            </div>

            <div v-if="isSuperuser" class="mb-3">
              <div class="form-floating">
                <select class="form-select" v-model="deliveryToEdit.courier" id="editCourier">
                  <option :value="null">Не назначен</option>
                  <option v-if="unavailableCourier" :value="unavailableCourier.courier" disabled>
                    {{ unavailableCourier.courier_username }} (недоступен)
                  </option>
                  <option :value="c.id" v-for="c in couriers" :key="c.id">
                    {{ c.username || `Пользователь #${c.id}` }}
                  </option>
                </select>
                <label for="editCourier">Курьер</label>
              </div>
            </div>

            <div class="mb-3">
              <div class="form-floating">
                <select class="form-select" v-model="deliveryToEdit.delivery_status" id="editStatus">
                  <option value="assigned">Назначена</option>
                  <option value="in_transit">В пути</option>
                  <option value="delivered">Доставлена</option>
                  <option value="failed">Ошибка доставки</option>
                </select>
                <label for="editStatus">Статус доставки</label>
              </div>
            </div>

            <div v-if="isSuperuser" class="mb-3">
              <div class="form-floating">
                <input 
                  type="datetime-local" 
                  class="form-control" 
                  v-model="deliveryToEdit.assigned_at" 
                  id="editAssignedAt" 
                />
                <label for="editAssignedAt">Время назначения</label>
              </div>
            </div>

            <div v-if="isSuperuser" class="mb-3">
              <div class="form-floating">
                <input 
                  type="datetime-local" 
                  class="form-control" 
                  v-model="deliveryToEdit.arrival_time" 
                  id="editArrivalTime" 
                />
                <label for="editArrivalTime">Время вручения</label>
              </div>
            </div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
            <button data-bs-dismiss="modal" type="button" class="btn btn-primary" @click="onUpdateDelivery">
              Сохранить
            </button>
          </div>
        </div>
      </div>
    </div>

  </div>
</template>

<style>
</style>
