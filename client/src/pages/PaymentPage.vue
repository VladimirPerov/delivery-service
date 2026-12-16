<script setup>
import axios from 'axios';
import ColumnFilters from '@/components/ColumnFilters.vue';
import Pagination from '@/components/Pagination.vue';
import UserFilter from '@/components/UserFilter.vue';
import { onBeforeMount, ref, watch } from 'vue';

const statuses = {
  pending: "Ожидает оплаты",
  paid: "Оплачен",
  failed: "Ошибка оплаты",
  refunded: "Возвращен"
};
const methods = {
  cash: "Наличные",
  card: "Банковская карта",
  sbp: "Система быстрых платежей"
};
const filterFields = [
  { name: 'id', label: 'Номер платежа', type: 'number' },
  { name: 'order__id', label: 'Номер заказа', type: 'number' },
  { name: 'amount', label: 'Сумма, ₽', type: 'number', step: '0.01' },
  { name: 'payment_method', label: 'Способ оплаты', options: methods },
  { name: 'status', label: 'Статус', options: statuses },
  { name: 'payment_date', label: 'Дата оплаты', type: 'date' },
];
const filters = ref({});
const page = ref(1);
const total = ref(0);
const selectedUser = ref("");
const stats = ref(null);

const payments = ref([]);
const orders = ref([]);

const paymentToAdd = ref({
  order: null,
  payment_method: 'card',
  amount: '0.00',
  status: 'pending'
});

const paymentToEdit = ref({});

function applyFilters(values) {
  if (values.payment_date) {
    const start = new Date(values.payment_date + 'T00:00:00');
    const end = new Date(start);
    end.setDate(end.getDate() + 1);
    values.payment_date__gte = start.toISOString();
    values.payment_date__lt = end.toISOString();
    delete values.payment_date;
  }
  filters.value = values;
}

async function fetchPayments(newPage = page.value) {
    page.value = newPage;
    const activeFilters = filters.value;
    const params = { ...activeFilters, user: selectedUser.value, page: newPage };
    const [list, summary] = await Promise.all([
        axios.get("/api/payments/", { params }),
        axios.get("/api/payments/stats/", { params }),
    ]);
    if (params.user !== selectedUser.value || newPage !== page.value || activeFilters !== filters.value) return;
    payments.value = list.data.results;
    total.value = list.data.count;
    stats.value = summary.data;
}

async function fetchOrders() {
  const r = await axios.get("/api/orders/");
  orders.value = r.data;
}

async function onPaymentAdd() {
  await axios.post("/api/payments/", paymentToAdd.value);
  alert("Платёж добавлен");
  paymentToAdd.value = {
    order: null,
    payment_method: 'card',
    amount: '0.00',
    status: 'pending'
  };
  await fetchPayments();
}

function onPaymentEditClick(payment) {
  paymentToEdit.value = { ...payment };
}

async function onUpdatePayment() {
  await axios.put(`/api/payments/${paymentToEdit.value.id}/`, paymentToEdit.value);
  alert("Платёж изменён");
  await fetchPayments(Object.keys(filters.value).length ? 1 : page.value);
}

async function onRemoveClick(payment) {
  if (!confirm(`Удалить платёж №${payment.id}?`)) return;
  await axios.delete(`/api/payments/${payment.id}/`);
  if (payments.value.length === 1 && page.value > 1) page.value--;
  await fetchPayments();
}

function formatDate(dateStr) {
  if (!dateStr) return '';
  const d = new Date(dateStr);
  return isNaN(d.getTime()) ? dateStr : d.toLocaleString();
}

onBeforeMount(async () => {
  await Promise.all([
    fetchPayments(),
    fetchOrders()
  ]);
});
watch([selectedUser, filters], () => fetchPayments(1));
</script>

<template>
  <div class="container my-4">
    <h1 class="page-title">Управление платежами</h1>
    <UserFilter v-model="selectedUser" />

    <form @submit.prevent.stop="onPaymentAdd" class="card p-3 mb-4 shadow-sm">
      <h5 class="mb-3">Добавить новый платеж</h5>
      <div class="row g-3">
        <div class="col-md-6">
          <div class="form-floating">
            <select class="form-select" v-model="paymentToAdd.order" required id="newOrder">
              <option :value="null" disabled>Выберите заказ</option>
              <option :value="o.id" v-for="o in orders" :key="o.id">
                Заказ #{{ o.id }}
              </option>
            </select>
            <label for="newOrder">Заказ</label>
          </div>
        </div>

        <div class="col-md-6">
          <div class="form-floating">
            <input 
              type="number" 
              step="0.01" 
              class="form-control" 
              v-model="paymentToAdd.amount" 
              required 
              id="newAmount" 
              placeholder="Сумма" 
            />
            <label for="newAmount">Сумма платежа</label>
          </div>
        </div>

        <div class="col-md-6">
          <div class="form-floating">
            <select class="form-select" v-model="paymentToAdd.payment_method" id="newMethod">
              <option value="card">Банковская карта</option>
              <option value="cash">Наличные</option>
              <option value="sbp">Система быстрых платежей</option>
            </select>
            <label for="newMethod">Способ оплаты</label>
          </div>
        </div>

        <div class="col-md-6">
          <div class="form-floating">
            <select class="form-select" v-model="paymentToAdd.status" id="newStatus">
              <option value="pending">Ожидает оплаты</option>
              <option value="paid">Оплачен</option>
              <option value="failed">Ошибка оплаты</option>
              <option value="refunded">Возвращен</option>
            </select>
            <label for="newStatus">Статус оплаты</label>
          </div>
        </div>

        <div class="col-12">
          <button class="btn btn-primary w-100">Добавить платеж</button>
        </div>
      </div>
    </form>

    <ColumnFilters :fields="filterFields" :apply-filters="applyFilters" />
    <div class="card shadow-sm">
      <div v-if="stats" class="card-header">
        Всего платежей: {{ stats.total }} · Сумма оплаченных: {{ Number(stats.paid_amount).toFixed(2) }} ₽
      </div>
      <div class="card-body">
        <div v-if="payments.length === 0" class="text-center text-muted py-3">
          Платежи не найдены.
        </div>
        <div 
          v-for="item in payments" 
          :key="item.id" 
          class="d-flex justify-content-between align-items-center border-bottom py-2"
        >
          <div>
            <strong>Платеж #{{ item.id }}</strong> (Заказ #{{ item.order }}) — 
            <strong>{{ item.amount }} руб.</strong>
            <span class="badge bg-secondary ms-2">{{ methods[item.payment_method] || item.payment_method }}</span>
            <span class="badge bg-info text-dark ms-2">{{ statuses[item.status] || item.status }}</span>
            <div class="text-muted small" v-if="item.payment_date">
              Дата оплаты: {{ formatDate(item.payment_date) }}
            </div>
          </div>
          <div class="btn-group">
            <button
              class="btn btn-outline-success btn-sm"
              @click="onPaymentEditClick(item)"
              data-bs-toggle="modal"
              data-bs-target="#editPaymentModal">
              Изменить
            </button>
            <button class="btn btn-outline-danger btn-sm" @click="onRemoveClick(item)">
              Удалить
            </button>
          </div>
        </div>
      </div>
    </div>

    <Pagination :page="page" :total="total" @change="fetchPayments" />

    <div class="modal fade" id="editPaymentModal" tabindex="-1">
      <div class="modal-dialog">
        <div class="modal-content">
          <div class="modal-header">
            <h1 class="modal-title fs-5">Редактировать платеж</h1>
            <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
          </div>
          <div class="modal-body">
            <div class="mb-3">
              <div class="form-floating">
                <select class="form-select" v-model="paymentToEdit.order" id="editOrder">
                  <option :value="o.id" v-for="o in orders" :key="o.id">
                    Заказ #{{ o.id }}
                  </option>
                </select>
                <label for="editOrder">Заказ</label>
              </div>
            </div>

            <div class="mb-3">
              <div class="form-floating">
                <input 
                  type="number" 
                  step="0.01" 
                  class="form-control" 
                  v-model="paymentToEdit.amount" 
                  id="editAmount" 
                  placeholder="Сумма" 
                />
                <label for="editAmount">Сумма платежа</label>
              </div>
            </div>

            <div class="mb-3">
              <div class="form-floating">
                <select class="form-select" v-model="paymentToEdit.payment_method" id="editMethod">
                  <option value="card">Банковская карта</option>
                  <option value="cash">Наличные</option>
                  <option value="sbp">Система быстрых платежей</option>
                </select>
                <label for="editMethod">Способ оплаты</label>
              </div>
            </div>

            <div class="mb-3">
              <div class="form-floating">
                <select class="form-select" v-model="paymentToEdit.status" id="editStatus">
                  <option value="pending">Ожидает оплаты</option>
                  <option value="paid">Оплачен</option>
                  <option value="failed">Ошибка оплаты</option>
                  <option value="refunded">Возвращен</option>
                </select>
                <label for="editStatus">Статус оплаты</label>
              </div>
            </div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Закрыть</button>
            <button data-bs-dismiss="modal" type="button" class="btn btn-primary" @click="onUpdatePayment">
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
