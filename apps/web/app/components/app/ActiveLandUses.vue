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
    <details class="group">
      <summary class="flex cursor-pointer list-none items-center gap-1 font-semibold text-highlighted">
        <UIcon
          name="i-lucide-chevron-right"
          class="size-4 transition-transform group-open:rotate-90"
        />
        {{ t('app.farm.activeLandUses.title') }}
        <AppInfoHint :text="t('app.farm.activeLandUses.lead')" />
      </summary>
      <p
        v-if="!landUses?.length"
        class="mt-3 text-sm text-muted"
      >
        {{ t('app.farm.activeLandUses.empty') }}
      </p>
      <ul
        v-else
        class="mt-3 grid grid-cols-2 gap-x-3 gap-y-1.5"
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
    </details>
  </UCard>
</template>
