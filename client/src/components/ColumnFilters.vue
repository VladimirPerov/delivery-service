<script setup>
const props = defineProps({ fields: Array, applyFilters: Function });

function apply(form) {
  if (!form.checkValidity()) return;
  const filters = {};
  for (const [name, value] of new FormData(form)) {
    if (value.trim()) filters[name] = value.trim();
  }
  props.applyFilters(filters);
}
</script>

<template>
  <form class="row g-2 align-items-end mb-3" aria-label="Фильтры списка"
        @input="apply($event.currentTarget)" @submit.prevent @reset="props.applyFilters({})">
    <label v-for="field in fields" :key="field.name" class="col-sm-6 col-lg-3">
      {{ field.label }}
      <select v-if="field.options" :name="field.name" class="form-select">
        <option value="">Все</option>
        <option v-for="(label, value) in field.options" :key="value" :value="value">{{ label }}</option>
      </select>
      <input v-else :name="field.name" :type="field.type || 'text'" :step="field.step"
             class="form-control" />
    </label>
    <div class="col-auto">
      <button type="reset" class="btn btn-outline-secondary">Сбросить</button>
    </div>
  </form>
</template>
