<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'

// Which Land Uses the filter "Aktive" shows, on the Overview, Planning and field balance.
const props = defineProps<{ farmId: string, canEdit: boolean }>()

const { t } = useI18n()
const api = useApi()
const toast = useToast()

const { data: landUses, refresh } = await useAsyncData(
  () => `active-land-uses-${props.farmId}`,
  async () => (await api.GET('/api/farms/{farm_id}/active-land-uses', {
    params: { path: { farm_id: props.farmId } }
  })).data ?? [],
  { watch: [() => props.farmId] }
)

async function set(landUse: Schemas['ActiveLandUseOut'], active: boolean) {
  const { response } = await api.PUT('/api/farms/{farm_id}/active-land-uses/{code}', {
    params: { path: { farm_id: props.farmId, code: landUse.code } },
    body: { active }
  })
  if (!response.ok) toast.add({ title: t('app.inlineEdit.failed'), color: 'error', icon: 'i-lucide-circle-alert' })
  await refresh()
}
</script>

<template>
  <UCard data-testid="active-land-uses">
    <h2 class="text-lg font-semibold text-highlighted">
      {{ t('app.farm.activeLandUses.title') }}
    </h2>
    <p class="mt-1 mb-4 text-sm text-muted">
      {{ t('app.farm.activeLandUses.lead') }}
    </p>
    <p
      v-if="!landUses?.length"
      class="text-sm text-muted"
    >
      {{ t('app.farm.activeLandUses.empty') }}
    </p>
    <ul
      v-else
      class="grid gap-x-4 gap-y-1.5 sm:grid-cols-2 lg:grid-cols-3"
    >
      <li
        v-for="landUse in landUses"
        :key="landUse.code"
      >
        <UCheckbox
          :model-value="landUse.active"
          :disabled="!canEdit"
          :label="landUseLabel(landUse.name)"
          @update:model-value="set(landUse, $event === true)"
        />
      </li>
    </ul>
  </UCard>
</template>
