<script setup lang="ts">
import { z } from 'zod'
import type { FormSubmitEvent } from '@nuxt/ui'
import type { Schemas } from '@cropstar/api-client'

definePageMeta({ layout: 'app' })

type Role = Schemas['Role']
const ROLES: Role[] = ['admin', 'worker', 'advisor']

const { t, locale } = useI18n()
const api = useApi()
const toast = useToast()
const localePath = useLocalePath()
const { me, farm, refresh: refreshMe } = useAuth()
const { day, moment } = useFormat()

useSeoMeta({ title: () => t('app.farm.title') })

const path = computed(() => ({ farm_id: farm.value?.id ?? '' }))

const { data: details, refresh: refreshDetails } = await useAsyncData('farm', async () => {
  if (!farm.value) return null
  return (await api.GET('/api/farms/{farm_id}', { params: { path: path.value } })).data ?? null
}, { watch: [() => farm.value?.id] })

const isAdmin = computed(() => details.value?.role === 'admin')

const { data: members, refresh: refreshMembers } = await useAsyncData('farm-members', async () => {
  if (!farm.value) return []
  return (await api.GET('/api/farms/{farm_id}/members', { params: { path: path.value } })).data ?? []
}, { watch: [() => farm.value?.id] })

const { data: invitations, refresh: refreshInvitations } = await useAsyncData('farm-invitations', async () => {
  if (!farm.value || !isAdmin.value) return []
  return (await api.GET('/api/farms/{farm_id}/invitations', { params: { path: path.value } })).data ?? []
}, { watch: [() => farm.value?.id, isAdmin] })

const { data: config } = await useAsyncData('auth-config', async () => (await api.GET('/api/auth/config')).data)

function failed(error: unknown) {
  const code = apiErrorCode(error) === 'unknown'
    ? String((error as { detail?: unknown } | undefined)?.detail ?? 'unknown')
    : apiErrorCode(error)
  toast.add({ title: t(`app.farm.errors.${code}`, t('app.errors.unknown')), color: 'error', icon: 'i-lucide-circle-alert' })
}

// ── Master data ──────────────────────────────────────────────────────────
const masterSchema = z.object({
  name: z.string().trim().min(1).max(200),
  ama_farm_number: z.string().trim().regex(/^[0-9]*$/, t('app.farm.amaNumberDigits')).max(20),
  holder_name: z.string().trim().max(200),
  street: z.string().trim().max(200),
  postcode: z.string().trim().max(10),
  town: z.string().trim().max(100)
})
const master = reactive({ name: '', ama_farm_number: '', holder_name: '', street: '', postcode: '', town: '' })
watch(details, (value) => {
  master.name = value?.name ?? ''
  master.ama_farm_number = value?.ama_farm_number ?? ''
  master.holder_name = value?.holder_name ?? ''
  master.street = value?.street ?? ''
  master.postcode = value?.postcode ?? ''
  master.town = value?.town ?? ''
}, { immediate: true })
const savingMaster = ref(false)

async function saveMaster(event: FormSubmitEvent<z.output<typeof masterSchema>>) {
  savingMaster.value = true
  const { data, error } = await api.PATCH('/api/farms/{farm_id}', {
    params: { path: path.value },
    body: isAdmin.value
      ? {
          name: event.data.name,
          ama_farm_number: event.data.ama_farm_number || null,
          holder_name: event.data.holder_name || null,
          street: event.data.street || null,
          postcode: event.data.postcode || null,
          town: event.data.town || null
        }
      : { name: event.data.name }
  })
  savingMaster.value = false
  if (!data) return failed(error)
  details.value = data
  await refreshMe()
  toast.add({ title: t('app.tasks.saved'), color: 'success', icon: 'i-lucide-check' })
}

// ── Members ──────────────────────────────────────────────────────────────
const roleItems = computed(() => ROLES.map(role => ({ label: t(`app.roles.${role}`), value: role })))

async function changeRole(userId: string, role: Role) {
  const { data, error } = await api.PATCH('/api/farms/{farm_id}/members/{user_id}', {
    params: { path: { ...path.value, user_id: userId } },
    body: { role }
  })
  if (!data) failed(error)
  await Promise.all([refreshMembers(), refreshDetails(), refreshMe()])
}

const removing = ref<Schemas['MemberOut'] | null>(null)

async function removeMember() {
  if (!removing.value) return
  const leaving = removing.value.user.id === me.value?.user.id
  const { response, error } = await api.DELETE('/api/farms/{farm_id}/members/{user_id}', {
    params: { path: { ...path.value, user_id: removing.value.user.id } }
  })
  removing.value = null
  if (response.status !== 204) return failed(error)
  if (leaving) {
    await refreshMe()
    toast.add({ title: t('app.farm.left'), color: 'neutral', icon: 'i-lucide-log-out' })
    await navigateTo(localePath('/app'))
    return
  }
  await refreshMembers()
}

// ── Invitations ──────────────────────────────────────────────────────────
const invite = reactive({ role: 'worker' as Role, valid_days: 7 as 1 | 7 | 30, email: '' })
const validityItems = computed(() => ([1, 7, 30] as const).map(days => ({ label: t('app.farm.validDays', days), value: days })))
const creatingInvite = ref(false)
const createdLink = ref<string | null>(null)

async function createInvitation() {
  creatingInvite.value = true
  const { data, error } = await api.POST('/api/farms/{farm_id}/invitations', {
    params: { path: path.value },
    body: {
      role: invite.role,
      valid_days: invite.valid_days,
      email: invite.email.trim() || null,
      locale: locale.value === 'en' ? 'en' : 'de'
    }
  })
  creatingInvite.value = false
  if (!data) return failed(error)
  createdLink.value = data.url
  invite.email = ''
  if (data.emailed) toast.add({ title: t('app.farm.inviteEmailed'), color: 'success', icon: 'i-lucide-mail-check' })
  await refreshInvitations()
}

async function copyLink() {
  if (!createdLink.value) return
  await navigator.clipboard.writeText(createdLink.value)
  toast.add({ title: t('app.farm.copied'), color: 'success', icon: 'i-lucide-clipboard-check' })
}

async function revoke(id: string) {
  const { response, error } = await api.DELETE('/api/farms/{farm_id}/invitations/{invitation_id}', {
    params: { path: { ...path.value, invitation_id: id } }
  })
  if (response.status !== 204) return failed(error)
  await refreshInvitations()
}

// ── Harvest Years ────────────────────────────────────────────────────────
const { entries: harvestYears, load: loadHarvestYears } = useHarvestYear()
const lockBusy = ref<number | null>(null)

async function setLock(year: number, lock: boolean) {
  lockBusy.value = year
  const params = { params: { path: { ...path.value, year } } }
  const { data, error } = lock
    ? await api.PUT('/api/farms/{farm_id}/harvest-years/{year}/lock', params)
    : await api.DELETE('/api/farms/{farm_id}/harvest-years/{year}/lock', params)
  lockBusy.value = null
  if (!data) return failed(error)
  await loadHarvestYears()
  toast.add({
    title: t(lock ? 'app.farm.harvestYears.didLock' : 'app.farm.harvestYears.didUnlock', { year }),
    color: 'success',
    icon: lock ? 'i-lucide-lock' : 'i-lucide-lock-open'
  })
}

// ── Imports ──────────────────────────────────────────────────────────────
const importOpen = ref(false)
const logImportOpen = ref(false)
const undoing = ref<string | null>(null)
const { data: batches, refresh: refreshBatches } = await useAsyncData('import-batches', async () => {
  if (!farm.value) return []
  return (await api.GET('/api/farms/{farm_id}/import-batches', { params: { path: path.value } })).data ?? []
}, { watch: [() => farm.value?.id] })

async function onImported() {
  await Promise.all([refreshBatches(), loadHarvestYears()])
}

async function undoImport(batchId: string) {
  undoing.value = batchId
  const { response, error } = await api.DELETE('/api/farms/{farm_id}/import-batches/{batch_id}', {
    params: { path: { ...path.value, batch_id: batchId } }
  })
  undoing.value = null
  if (response.status !== 204) return failed(error)
  await Promise.all([refreshBatches(), loadHarvestYears()])
  toast.add({ title: t('app.farmdokImport.undone'), color: 'neutral', icon: 'i-lucide-undo-2' })
}

// ── Danger zone ──────────────────────────────────────────────────────────
const confirmName = ref('')
async function deleteFarm() {
  const { response, error } = await api.DELETE('/api/farms/{farm_id}', {
    params: { path: path.value, query: { confirm: confirmName.value } }
  })
  if (response.status !== 204) return failed(error)
  confirmName.value = ''
  await refreshMe()
  toast.add({ title: t('app.farm.deleted'), color: 'neutral', icon: 'i-lucide-trash-2' })
  await navigateTo(localePath('/app'))
}

const reports = [
  { key: 'cropLog', to: '/app/reports/crop-log', icon: 'i-lucide-notebook-text' },
  { key: 'fieldBalance', to: '/app/reports/field-balance', icon: 'i-lucide-scale' },
  { key: 'wholeFarm', to: '/app/reports/whole-farm', icon: 'i-lucide-tractor' }
] as const
</script>

<template>
  <div class="mx-auto max-w-3xl space-y-8">
    <h1 class="text-3xl font-semibold text-highlighted">
      {{ t('app.farm.title') }}
    </h1>

    <UAlert
      v-if="!farm"
      color="neutral"
      variant="subtle"
      icon="i-lucide-tractor"
      :description="t('app.farm.noneLead')"
    />

    <template v-else-if="details">
      <UCard>
        <h2 class="text-lg font-semibold text-highlighted">
          {{ t('app.farm.masterData') }}
        </h2>
        <UForm
          :schema="masterSchema"
          :state="master"
          :disabled="!isAdmin"
          class="mt-4 space-y-4"
          @submit="saveMaster"
        >
          <UFormField
            :label="t('app.fields.farmName')"
            name="name"
          >
            <UInput
              v-model="master.name"
              class="w-full"
            />
          </UFormField>
          <fieldset
            v-if="isAdmin"
            class="space-y-4 rounded-md border border-default p-4"
            data-testid="farm-identity"
          >
            <legend class="px-1 text-sm font-medium text-highlighted">
              {{ t('app.farm.identity') }}
            </legend>
            <p class="-mt-2 text-xs text-muted">
              {{ t('app.farm.identityHelp') }}
            </p>
            <UFormField
              :label="t('app.farm.amaNumber')"
              :help="t('app.farm.amaNumberHelp')"
              name="ama_farm_number"
            >
              <UInput
                v-model="master.ama_farm_number"
                inputmode="numeric"
                class="w-full sm:w-48"
              />
            </UFormField>
            <UFormField
              :label="t('app.farm.holderName')"
              :help="t('app.farm.holderNameHelp')"
              name="holder_name"
            >
              <UInput
                v-model="master.holder_name"
                autocomplete="name"
                class="w-full"
              />
            </UFormField>
            <UFormField
              :label="t('app.farm.street')"
              name="street"
            >
              <UInput
                v-model="master.street"
                autocomplete="street-address"
                class="w-full"
              />
            </UFormField>
            <div class="grid gap-4 sm:grid-cols-[8rem_1fr]">
              <UFormField
                :label="t('app.farm.postcode')"
                name="postcode"
              >
                <UInput
                  v-model="master.postcode"
                  autocomplete="postal-code"
                  class="w-full"
                />
              </UFormField>
              <UFormField
                :label="t('app.farm.town')"
                name="town"
              >
                <UInput
                  v-model="master.town"
                  autocomplete="address-level2"
                  class="w-full"
                />
              </UFormField>
            </div>
          </fieldset>
          <UButton
            v-if="isAdmin"
            type="submit"
            :loading="savingMaster"
            :label="t('app.tasks.save')"
          />
        </UForm>
      </UCard>

      <UCard data-testid="reports">
        <h2 class="text-lg font-semibold text-highlighted">
          {{ t('app.reports.title') }}
        </h2>
        <p class="mt-1 text-sm text-muted">
          {{ t('app.reports.lead') }}
        </p>
        <ul class="mt-4 divide-y divide-default">
          <li
            v-for="report in reports"
            :key="report.key"
            class="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0"
          >
            <div class="flex min-w-0 items-start gap-3">
              <UIcon
                :name="report.icon"
                class="mt-0.5 size-5 shrink-0 text-primary"
              />
              <div>
                <p class="font-medium text-highlighted">
                  {{ t(`app.reports.${report.key}.title`) }}
                </p>
                <p class="text-sm text-muted">
                  {{ t(`app.reports.${report.key}.cardLead`) }}
                </p>
              </div>
            </div>
            <UButton
              :to="localePath(report.to)"
              color="neutral"
              variant="outline"
              icon="i-lucide-eye"
              :label="t('app.reports.open')"
              :data-testid="`open-${report.key}`"
            />
          </li>
        </ul>
      </UCard>

      <UCard>
        <h2 class="text-lg font-semibold text-highlighted">
          {{ t('app.rotations.title') }}
        </h2>
        <p class="mt-1 mb-4 text-sm text-muted">
          {{ t('app.rotations.lead') }}
        </p>
        <AppStandardRotations
          :farm-id="details.id"
          :can-edit="isAdmin"
        />
      </UCard>

      <AppFarmYearSettings
        :farm-id="details.id"
        :can-edit="isAdmin"
      />

      <AppActiveLandUses
        :farm-id="details.id"
        :can-edit="isAdmin"
      />

      <UCard>
        <h2 class="text-lg font-semibold text-highlighted">
          {{ t('app.tasks.stages.title') }}
        </h2>
        <p class="mt-1 mb-4 text-sm text-muted">
          {{ t('app.tasks.stages.lead') }}
        </p>
        <AppTaskStagesSettings
          :farm-id="details.id"
          :can-edit="isAdmin"
        />
      </UCard>

      <UCard>
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 class="text-lg font-semibold text-highlighted">
              {{ t('app.farmInputs.title') }}
            </h2>
            <p class="mt-1 text-sm text-muted">
              {{ t('app.farmInputs.cardLead') }}
            </p>
          </div>
          <UButton
            :to="localePath('/app/farm/inputs')"
            color="neutral"
            variant="outline"
            trailing-icon="i-lucide-arrow-right"
            :label="t('app.farmInputs.open')"
            data-testid="open-farm-inputs"
          />
        </div>
      </UCard>

      <UCard>
        <h2 class="text-lg font-semibold text-highlighted">
          {{ t('app.farm.members') }}
        </h2>
        <p class="mt-1 text-sm text-muted">
          {{ t('app.farm.rolesLead') }}
        </p>
        <ul class="mt-4 divide-y divide-default">
          <li
            v-for="member in members"
            :key="member.user.id"
            class="flex flex-wrap items-center gap-3 py-3"
            data-testid="member-row"
          >
            <span class="min-w-0 flex-1">
              <span class="block truncate text-sm font-medium text-highlighted">
                {{ member.user.name }}
                <span
                  v-if="member.user.id === me?.user.id"
                  class="font-normal text-muted"
                >({{ t('app.farm.you') }})</span>
              </span>
              <span class="text-xs text-muted">{{ t('app.farm.joined', { date: day(member.joined_at.slice(0, 10)) }) }}</span>
            </span>
            <USelect
              v-if="isAdmin"
              :model-value="member.role"
              :items="roleItems"
              size="sm"
              class="w-36"
              :aria-label="t('app.farm.role')"
              @update:model-value="(role: Role) => changeRole(member.user.id, role)"
            />
            <UBadge
              v-else
              color="neutral"
              variant="subtle"
              :label="t(`app.roles.${member.role}`)"
            />
            <UButton
              v-if="(isAdmin || member.user.id === me?.user.id) && (members?.length ?? 0) > 1"
              color="neutral"
              variant="ghost"
              size="sm"
              :icon="member.user.id === me?.user.id ? 'i-lucide-log-out' : 'i-lucide-user-minus'"
              :aria-label="member.user.id === me?.user.id ? t('app.farm.leave') : t('app.farm.remove')"
              @click="removing = member"
            />
          </li>
        </ul>
      </UCard>

      <UCard>
        <h2 class="text-lg font-semibold text-highlighted">
          {{ t('app.farm.harvestYears.title') }}
        </h2>
        <p class="mt-1 text-sm text-muted">
          {{ t('app.farm.harvestYears.lead') }}
        </p>
        <ul
          v-if="harvestYears.length"
          class="mt-4 divide-y divide-default"
        >
          <li
            v-for="entry in harvestYears"
            :key="entry.year"
            class="flex flex-wrap items-center gap-3 py-3"
            data-testid="harvest-year-row"
          >
            <UIcon
              :name="entry.lock ? 'i-lucide-lock' : 'i-lucide-wheat'"
              class="size-4 shrink-0"
              :class="entry.lock ? 'text-highlighted' : 'text-dimmed'"
            />
            <span class="min-w-0 flex-1">
              <span class="block text-sm font-medium text-highlighted">
                {{ t('app.harvestYear.option', { year: entry.year }) }}
              </span>
              <span class="text-xs text-muted">
                {{ entry.lock
                  ? t('app.farm.harvestYears.lockedBy', {
                    person: entry.lock.locked_by?.name ?? t('app.tasks.formerMember'),
                    date: moment(entry.lock.locked_at)
                  })
                  : t('app.farm.harvestYears.open') }}
              </span>
            </span>
            <UButton
              v-if="isAdmin"
              size="sm"
              color="neutral"
              :variant="entry.lock ? 'outline' : 'soft'"
              :icon="entry.lock ? 'i-lucide-lock-open' : 'i-lucide-lock'"
              :label="entry.lock ? t('app.farm.harvestYears.unlock') : t('app.farm.harvestYears.lock')"
              :loading="lockBusy === entry.year"
              :data-testid="entry.lock ? 'unlock-year' : 'lock-year'"
              @click="setLock(entry.year, !entry.lock)"
            />
          </li>
        </ul>
        <p
          v-else
          class="mt-4 text-sm text-muted"
        >
          {{ t('app.farm.harvestYears.empty') }}
        </p>
      </UCard>

      <UCard v-if="isAdmin">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 class="text-lg font-semibold text-highlighted">
              {{ t('app.farmdokImport.cardTitle') }}
            </h2>
            <p class="mt-1 text-sm text-muted">
              {{ t('app.farmdokImport.cardLead') }}
            </p>
          </div>
          <div class="flex flex-wrap gap-2">
            <UButton
              color="neutral"
              variant="outline"
              icon="i-lucide-file-spreadsheet"
              :label="t('app.farmdokImport.start')"
              data-testid="farmdok-import"
              @click="importOpen = true"
            />
            <UButton
              color="neutral"
              variant="outline"
              icon="i-lucide-notebook-pen"
              :label="t('app.farmdokLog.start')"
              data-testid="farmdok-log-import"
              @click="logImportOpen = true"
            />
          </div>
        </div>
        <ul
          v-if="batches?.length"
          class="mt-4 divide-y divide-default"
        >
          <li
            v-for="batch in batches"
            :key="batch.id"
            class="flex flex-wrap items-center justify-between gap-2 py-2 text-sm"
            data-testid="import-batch-row"
          >
            <span class="min-w-0">
              <span class="font-medium text-highlighted">
                {{ t(`app.farmdokImport.kinds.${batch.kind}`) }} · {{ batch.harvest_year }}
              </span>
              <span class="block text-xs text-muted">
                {{ batch.kind === 'farmdok_crop_log'
                  ? t('app.farmdokLog.batchDetail', { tasks: batch.task_count, file: batch.source_name })
                  : t('app.farmdokImport.batchDetail', { fields: batch.field_count, plots: batch.plot_count, file: batch.source_name }) }}
                · {{ batch.created_by ?? t('app.tasks.formerMember') }} · {{ moment(batch.created_at) }}
              </span>
            </span>
            <UButton
              size="xs"
              color="neutral"
              variant="ghost"
              icon="i-lucide-undo-2"
              :label="t('app.farmdokImport.undo')"
              :loading="undoing === batch.id"
              data-testid="undo-import"
              @click="undoImport(batch.id)"
            />
          </li>
        </ul>
      </UCard>

      <UCard v-if="isAdmin">
        <h2 class="text-lg font-semibold text-highlighted">
          {{ t('app.farm.invitations') }}
        </h2>
        <p class="mt-1 text-sm text-muted">
          {{ t('app.farm.invitationsLead') }}
        </p>
        <div class="mt-4 grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
          <UFormField :label="t('app.farm.role')">
            <USelect
              v-model="invite.role"
              :items="roleItems"
              class="w-full"
            />
          </UFormField>
          <UFormField :label="t('app.farm.validity')">
            <USelect
              v-model="invite.valid_days"
              :items="validityItems"
              class="w-full"
            />
          </UFormField>
          <UButton
            icon="i-lucide-link"
            :loading="creatingInvite"
            :label="t('app.farm.createInvite')"
            data-testid="create-invitation"
            @click="createInvitation"
          />
        </div>
        <UFormField
          v-if="config?.password_reset_by_email"
          class="mt-3"
          :label="t('app.farm.inviteEmail')"
          :help="t('app.farm.inviteEmailHelp')"
        >
          <UInput
            v-model="invite.email"
            type="email"
            class="w-full"
          />
        </UFormField>

        <UAlert
          v-if="createdLink"
          class="mt-4"
          color="success"
          variant="subtle"
          icon="i-lucide-link"
          :title="t('app.farm.linkTitle')"
          :description="t('app.farm.linkOnce')"
        >
          <template #actions>
            <div class="flex w-full flex-col gap-2 sm:flex-row">
              <UInput
                :model-value="createdLink"
                readonly
                class="w-full"
                data-testid="invitation-link"
                @focus="($event.target as HTMLInputElement).select()"
              />
              <UButton
                icon="i-lucide-clipboard"
                :label="t('app.farm.copy')"
                @click="copyLink"
              />
            </div>
          </template>
        </UAlert>

        <ul
          v-if="invitations?.length"
          class="mt-4 divide-y divide-default border-t border-default"
        >
          <li
            v-for="invitation in invitations"
            :key="invitation.id"
            class="flex items-center gap-3 py-2.5 text-sm"
          >
            <UBadge
              color="neutral"
              variant="subtle"
              :label="t(`app.roles.${invitation.role}`)"
            />
            <span class="min-w-0 flex-1 truncate text-muted">
              <template v-if="invitation.email">{{ invitation.email }} · </template>
              <span :class="{ 'text-error': invitation.state === 'expired' }">
                {{ invitation.state === 'expired'
                  ? t('app.farm.expired')
                  : t('app.farm.validUntil', { date: moment(invitation.expires_at) }) }}
              </span>
            </span>
            <UButton
              color="neutral"
              variant="ghost"
              size="sm"
              icon="i-lucide-x"
              :label="t('app.farm.revoke')"
              @click="revoke(invitation.id)"
            />
          </li>
        </ul>
      </UCard>

      <UCard
        v-if="isAdmin"
        class="ring-error/40"
      >
        <h2 class="text-lg font-semibold text-error">
          {{ t('app.farm.dangerZone') }}
        </h2>
        <p class="mt-1 text-sm text-muted">
          {{ t('app.farm.deleteLead') }}
        </p>
        <div class="mt-4 flex flex-col gap-2 sm:flex-row">
          <UInput
            v-model="confirmName"
            :placeholder="details.name"
            :aria-label="t('app.farm.typeName')"
            class="w-full sm:w-72"
          />
          <UButton
            color="error"
            icon="i-lucide-trash-2"
            :disabled="confirmName.trim() !== details.name"
            :label="t('app.farm.delete')"
            @click="deleteFarm"
          />
        </div>
      </UCard>
    </template>

    <UModal
      :open="removing !== null"
      :title="removing?.user.id === me?.user.id ? t('app.farm.leaveTitle') : t('app.farm.removeTitle')"
      :description="removing?.user.id === me?.user.id
        ? t('app.farm.leaveLead', { farm: details?.name ?? '' })
        : t('app.farm.removeLead', { name: removing?.user.name ?? '' })"
      @update:open="(open: boolean) => { if (!open) removing = null }"
    >
      <template #footer>
        <div class="flex w-full justify-end gap-2">
          <UButton
            color="neutral"
            variant="ghost"
            :label="t('app.tasks.cancel')"
            @click="removing = null"
          />
          <UButton
            color="error"
            :label="removing?.user.id === me?.user.id ? t('app.farm.leave') : t('app.farm.remove')"
            data-testid="confirm-remove"
            @click="removeMember"
          />
        </div>
      </template>
    </UModal>

    <AppFarmdokImportDialog
      v-model:open="importOpen"
      @imported="onImported"
    />
    <AppFarmdokLogImportDialog
      v-model:open="logImportOpen"
      @imported="onImported"
    />
  </div>
</template>
