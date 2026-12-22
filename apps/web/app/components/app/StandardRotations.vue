<script setup lang="ts">
import type { Schemas } from '@cropstar/api-client'

// A Farm's Standard Rotations: Admins name, order and edit them and pick the default.
const props = defineProps<{ farmId: string, canEdit: boolean }>()

type Rotation = Schemas['StandardRotationOut']
interface Draft { id: string | null, name: string, codes: string[] }

const { t, te } = useI18n()
const api = useApi()
const toast = useToast()

const { data: rotations, refresh } = useAsyncData(
  () => `standard-rotations-${props.farmId}`,
  async () => (await api.GET('/api/farms/{farm_id}/standard-rotations', { params: { path: { farm_id: props.farmId } } })).data ?? []
)
const { data: landUses } = useAsyncData(
  () => `rotation-land-uses-${props.farmId}`,
  async () => (await api.GET('/api/farms/{farm_id}/land-uses', { params: { path: { farm_id: props.farmId } } })).data ?? []
)
const draft = ref<Draft | null>(null)
const busy = ref(false)

/** "Fruchtfolge 2", the first number not yet taken. */
function newName(): string {
  const taken = new Set((rotations.value ?? []).map(r => r.name))
  let n = 1
  while (taken.has(t('app.rotations.defaultName', { n }))) n++
  return t('app.rotations.defaultName', { n })
}

function edit(rotation: Rotation | null) {
  draft.value = rotation
    ? { id: rotation.id, name: rotation.name, codes: rotation.land_uses.map(l => l.code) }
    : { id: null, name: newName(), codes: [] }
}

function failed(error: unknown) {
  const code = (error as { detail?: unknown } | undefined)?.detail
  const key = typeof code === 'string' ? `app.rotations.errors.${code}` : ''
  toast.add({ title: key && te(key) ? t(key) : t('app.errors.unknown'), color: 'error', icon: 'i-lucide-circle-alert' })
}

async function save(name: string, codes: string[]) {
  const current = draft.value
  if (!current) return
  busy.value = true
  const body = { name, land_use_codes: codes }
  const path = { farm_id: props.farmId }
  const { data, error } = current.id
    ? await api.PATCH('/api/farms/{farm_id}/standard-rotations/{rotation_id}', { params: { path: { ...path, rotation_id: current.id } }, body })
    : await api.POST('/api/farms/{farm_id}/standard-rotations', { params: { path }, body: { ...body, is_default: false } })
  busy.value = false
  if (!data) return failed(error)
  draft.value = null
  await refresh()
}

async function makeDefault(rotation: Rotation) {
  const { data, error } = await api.PATCH('/api/farms/{farm_id}/standard-rotations/{rotation_id}', {
    params: { path: { farm_id: props.farmId, rotation_id: rotation.id } },
    body: { is_default: true }
  })
  if (!data) return failed(error)
  await refresh()
}

async function remove(rotation: Rotation) {
  if (!window.confirm(t('app.rotations.confirmDelete', { name: rotation.name }))) return
  const { error } = await api.DELETE('/api/farms/{farm_id}/standard-rotations/{rotation_id}', {
    params: { path: { farm_id: props.farmId, rotation_id: rotation.id } }
  })
  if (error) return failed(error)
  await refresh()
}

async function reorder(index: number, by: number) {
  const ids = (rotations.value ?? []).map(r => r.id)
  const [id] = ids.splice(index, 1)
  ids.splice(index + by, 0, id!)
  const { data, error } = await api.PUT('/api/farms/{farm_id}/standard-rotations/order', {
    params: { path: { farm_id: props.farmId } },
    body: { ids }
  })
  if (!data) return failed(error)
  rotations.value = data
}
</script>

<template>
  <div data-testid="standard-rotations">
    <p
      v-if="!rotations?.length && !draft"
      class="text-sm text-muted"
    >
      {{ t('app.rotations.none') }}
    </p>
    <ul class="divide-y divide-default">
      <li
        v-for="(rotation, index) in rotations ?? []"
        :key="rotation.id"
        class="flex flex-wrap items-center gap-x-3 gap-y-1 py-2"
        data-testid="standard-rotation"
      >
        <div class="min-w-0 flex-1">
          <p class="flex items-center gap-2 font-medium text-highlighted">
            {{ rotation.name }}
            <UBadge
              v-if="rotation.is_default"
              size="sm"
              variant="subtle"
              :label="t('app.rotations.default')"
              data-testid="rotation-default"
            />
          </p>
          <p class="text-sm text-muted">
            {{ rotation.land_uses.map(l => landUseLabel(l.name)).join(' → ') }} ↺
          </p>
        </div>
        <div
          v-if="canEdit"
          class="flex items-center gap-1"
        >
          <UButton
            v-if="!rotation.is_default"
            size="xs"
            color="neutral"
            variant="ghost"
            icon="i-lucide-star"
            :label="t('app.rotations.makeDefault')"
            @click="makeDefault(rotation)"
          />
          <UButton
            size="xs"
            color="neutral"
            variant="ghost"
            icon="i-lucide-arrow-up"
            :disabled="index === 0"
            :aria-label="t('app.rotations.up')"
            @click="reorder(index, -1)"
          />
          <UButton
            size="xs"
            color="neutral"
            variant="ghost"
            icon="i-lucide-arrow-down"
            :disabled="index === (rotations?.length ?? 0) - 1"
            :aria-label="t('app.rotations.down')"
            @click="reorder(index, 1)"
          />
          <UButton
            size="xs"
            color="neutral"
            variant="ghost"
            icon="i-lucide-pencil"
            :aria-label="t('app.rotations.edit')"
            @click="edit(rotation)"
          />
          <UButton
            size="xs"
            color="neutral"
            variant="ghost"
            icon="i-lucide-trash-2"
            :aria-label="t('app.rotations.delete')"
            @click="remove(rotation)"
          />
        </div>
      </li>
    </ul>

    <AppRotationEditor
      v-if="draft"
      :key="draft.id ?? 'new'"
      class="mt-3"
      :farm-id="farmId"
      :name="draft.name"
      :codes="draft.codes"
      :land-uses="landUses ?? []"
      :busy="busy"
      @save="save"
      @cancel="draft = null"
    />

    <UButton
      v-if="canEdit && !draft"
      class="mt-3"
      size="sm"
      color="neutral"
      variant="outline"
      icon="i-lucide-plus"
      :label="t('app.rotations.add')"
      data-testid="add-rotation"
      @click="edit(null)"
    />
  </div>
</template>
