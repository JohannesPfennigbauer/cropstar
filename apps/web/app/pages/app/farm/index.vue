<script setup lang="ts">
import { z } from 'zod'
import type { FormSubmitEvent } from '@nuxt/ui'
import type { Schemas } from '@cropstar/api-client'

definePageMeta({ layout: 'app', wide: true })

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
const inviting = ref(false)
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

// ── Imports ──────────────────────────────────────────────────────────────
const { load: loadHarvestYears } = useHarvestYear()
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

const columnTitle = 'text-xs font-semibold tracking-wide text-muted uppercase'
</script>

<template>
  <div class="space-y-4">
    <h1 class="text-2xl font-semibold text-highlighted">
      {{ t('app.farm.title') }}
    </h1>

    <UAlert
      v-if="!farm"
      color="neutral"
      variant="subtle"
      icon="i-lucide-tractor"
      :description="t('app.farm.noneLead')"
    />

    <div
      v-else-if="details"
      class="grid items-start gap-4 lg:grid-cols-[1fr_1.15fr_1fr]"
    >
      <!-- Documents and data -->
      <div class="space-y-3">
        <h2 :class="columnTitle">
          {{ t('app.farm.columns.documents') }}
        </h2>

        <UCard data-testid="reports">
          <AppCardHeader :title="t('app.reports.title')" />
          <ul class="divide-y divide-default">
            <li
              v-for="report in reports"
              :key="report.key"
              class="flex items-center gap-2 py-1.5 first:pt-0 last:pb-0"
            >
              <UIcon
                :name="report.icon"
                class="size-4 shrink-0 text-primary"
              />
              <span class="min-w-0 flex-1 text-sm text-highlighted">
                <UTooltip
                  :text="t(`app.reports.${report.key}.cardLead`)"
                  :ui="{ content: 'max-w-xs h-auto py-1.5', text: 'whitespace-normal' }"
                >
                  <span class="block truncate">{{ t(`app.reports.${report.key}.title`) }}</span>
                </UTooltip>
              </span>
              <UButton
                :to="localePath(report.to)"
                size="sm"
                color="neutral"
                variant="ghost"
                icon="i-lucide-eye"
                :aria-label="`${t('app.reports.open')}: ${t(`app.reports.${report.key}.title`)}`"
                :title="t('app.reports.open')"
                :data-testid="`open-${report.key}`"
              />
            </li>
          </ul>
        </UCard>

        <UCard>
          <AppCardHeader :title="t('app.farmInputs.title')">
            <UButton
              :to="localePath('/app/farm/inputs')"
              size="sm"
              color="neutral"
              variant="outline"
              trailing-icon="i-lucide-arrow-right"
              :label="t('app.farmInputs.open')"
              data-testid="open-farm-inputs"
            />
          </AppCardHeader>
        </UCard>

        <UCard v-if="isAdmin">
          <AppCardHeader :title="t('app.farmdokImport.cardTitle')" />
          <div class="flex flex-wrap gap-2">
            <UButton
              size="sm"
              color="neutral"
              variant="outline"
              icon="i-lucide-file-spreadsheet"
              :label="t('app.farmdokImport.start')"
              data-testid="farmdok-import"
              @click="importOpen = true"
            />
            <UButton
              size="sm"
              color="neutral"
              variant="outline"
              icon="i-lucide-notebook-pen"
              :label="t('app.farmdokLog.start')"
              data-testid="farmdok-log-import"
              @click="logImportOpen = true"
            />
          </div>
          <ul
            v-if="batches?.length"
            class="mt-3 divide-y divide-default"
          >
            <li
              v-for="batch in batches"
              :key="batch.id"
              class="flex items-center justify-between gap-2 py-1.5 text-sm"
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
                :aria-label="t('app.farmdokImport.undo')"
                :title="t('app.farmdokImport.undo')"
                :loading="undoing === batch.id"
                data-testid="undo-import"
                @click="undoImport(batch.id)"
              />
            </li>
          </ul>
        </UCard>
      </div>

      <!-- Planning basics -->
      <div class="space-y-3">
        <h2 :class="columnTitle">
          {{ t('app.farm.columns.planning') }}
        </h2>

        <AppFarmYearSettings
          :farm-id="details.id"
          :can-edit="isAdmin"
        />

        <UCard>
          <AppCardHeader
            :title="t('app.rotations.title')"
            :hint="t('app.rotations.lead')"
          />
          <AppStandardRotations
            :farm-id="details.id"
            :can-edit="isAdmin"
          />
        </UCard>

        <AppActiveLandUses
          :farm-id="details.id"
          :can-edit="isAdmin"
        />

        <UCard>
          <details class="group">
            <summary class="flex cursor-pointer list-none items-center gap-1 font-semibold text-highlighted">
              <UIcon
                name="i-lucide-chevron-right"
                class="size-4 transition-transform group-open:rotate-90"
              />
              {{ t('app.tasks.stages.title') }}
              <AppInfoHint :text="t('app.tasks.stages.lead')" />
            </summary>
            <AppTaskStagesSettings
              class="mt-3"
              :farm-id="details.id"
              :can-edit="isAdmin"
            />
          </details>
        </UCard>
      </div>

      <!-- Farm and team -->
      <div class="space-y-3">
        <h2 :class="columnTitle">
          {{ t('app.farm.columns.team') }}
        </h2>

        <UCard>
          <AppCardHeader :title="t('app.farm.masterData')" />
          <UForm
            :schema="masterSchema"
            :state="master"
            :disabled="!isAdmin"
            class="space-y-3"
            @submit="saveMaster"
          >
            <UFormField
              :label="t('app.fields.farmName')"
              name="name"
              size="sm"
            >
              <UInput
                v-model="master.name"
                class="w-full"
              />
            </UFormField>
            <fieldset
              v-if="isAdmin"
              class="space-y-3"
              data-testid="farm-identity"
            >
              <legend class="mb-2 flex items-center gap-1 text-sm font-medium text-highlighted">
                {{ t('app.farm.identity') }}
                <AppInfoHint :text="t('app.farm.identityHelp')" />
              </legend>
              <UFormField
                :label="t('app.farm.amaNumber')"
                name="ama_farm_number"
                size="sm"
              >
                <template #hint>
                  <AppInfoHint :text="t('app.farm.amaNumberHelp')" />
                </template>
                <UInput
                  v-model="master.ama_farm_number"
                  inputmode="numeric"
                  class="w-full"
                />
              </UFormField>
              <UFormField
                :label="t('app.farm.holderName')"
                name="holder_name"
                size="sm"
              >
                <template #hint>
                  <AppInfoHint :text="t('app.farm.holderNameHelp')" />
                </template>
                <UInput
                  v-model="master.holder_name"
                  autocomplete="name"
                  class="w-full"
                />
              </UFormField>
              <UFormField
                :label="t('app.farm.street')"
                name="street"
                size="sm"
              >
                <UInput
                  v-model="master.street"
                  autocomplete="street-address"
                  class="w-full"
                />
              </UFormField>
              <div class="grid grid-cols-[6rem_1fr] gap-3">
                <UFormField
                  :label="t('app.farm.postcode')"
                  name="postcode"
                  size="sm"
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
                  size="sm"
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
              size="sm"
              :loading="savingMaster"
              :label="t('app.tasks.save')"
            />
          </UForm>
        </UCard>

        <UCard data-testid="members">
          <AppCardHeader
            :title="t('app.farm.members')"
            :hint="t('app.farm.rolesLead')"
          >
            <UButton
              v-if="isAdmin"
              size="sm"
              color="neutral"
              :variant="inviting ? 'soft' : 'outline'"
              icon="i-lucide-user-plus"
              :label="t('app.farm.invite')"
              :aria-expanded="inviting"
              data-testid="invite-member"
              @click="inviting = !inviting"
            />
          </AppCardHeader>

          <div
            v-if="inviting && isAdmin"
            class="mb-3 space-y-2 rounded-md border border-default bg-elevated/40 p-3"
            data-testid="invite-form"
          >
            <p class="text-xs text-muted">
              {{ t('app.farm.invitationsLead') }}
            </p>
            <div class="grid grid-cols-2 gap-2">
              <UFormField
                :label="t('app.farm.role')"
                size="sm"
              >
                <USelect
                  v-model="invite.role"
                  :items="roleItems"
                  class="w-full"
                />
              </UFormField>
              <UFormField
                :label="t('app.farm.validity')"
                size="sm"
              >
                <USelect
                  v-model="invite.valid_days"
                  :items="validityItems"
                  class="w-full"
                />
              </UFormField>
            </div>
            <UFormField
              v-if="config?.password_reset_by_email"
              :label="t('app.farm.inviteEmail')"
              size="sm"
            >
              <template #hint>
                <AppInfoHint :text="t('app.farm.inviteEmailHelp')" />
              </template>
              <UInput
                v-model="invite.email"
                type="email"
                class="w-full"
              />
            </UFormField>
            <UButton
              size="sm"
              icon="i-lucide-link"
              :loading="creatingInvite"
              :label="t('app.farm.createInvite')"
              data-testid="create-invitation"
              @click="createInvitation"
            />
          </div>

          <UAlert
            v-if="createdLink"
            class="mb-3"
            color="success"
            variant="subtle"
            icon="i-lucide-link"
            :title="t('app.farm.linkTitle')"
            :description="t('app.farm.linkOnce')"
          >
            <template #actions>
              <div class="flex w-full gap-2">
                <UInput
                  :model-value="createdLink"
                  readonly
                  size="sm"
                  class="w-full"
                  data-testid="invitation-link"
                  @focus="($event.target as HTMLInputElement).select()"
                />
                <UButton
                  size="sm"
                  icon="i-lucide-clipboard"
                  :aria-label="t('app.farm.copy')"
                  :title="t('app.farm.copy')"
                  @click="copyLink"
                />
              </div>
            </template>
          </UAlert>

          <ul class="divide-y divide-default">
            <li
              v-for="member in members"
              :key="member.user.id"
              class="flex items-center gap-2 py-1.5"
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
                class="w-32"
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
            <li
              v-for="invitation in isAdmin ? invitations : []"
              :key="invitation.id"
              class="flex items-center gap-2 py-1.5"
              data-testid="invitation-row"
            >
              <span class="min-w-0 flex-1">
                <span class="block truncate text-sm text-muted">
                  {{ invitation.email || t('app.farm.invitationFor', { role: t(`app.roles.${invitation.role}`) }) }}
                </span>
                <span
                  class="text-xs"
                  :class="invitation.state === 'expired' ? 'text-error' : 'text-muted'"
                >
                  {{ invitation.state === 'expired'
                    ? t('app.farm.expired')
                    : t('app.farm.validUntil', { date: moment(invitation.expires_at) }) }}
                </span>
              </span>
              <UBadge
                color="neutral"
                variant="outline"
                size="sm"
                :label="t('app.farm.invited')"
              />
              <UButton
                color="neutral"
                variant="ghost"
                size="sm"
                icon="i-lucide-x"
                :aria-label="t('app.farm.revoke')"
                :title="t('app.farm.revoke')"
                @click="revoke(invitation.id)"
              />
            </li>
          </ul>
        </UCard>

        <UCard
          v-if="isAdmin"
          class="ring-error/40"
        >
          <details class="group">
            <summary class="flex cursor-pointer list-none items-center gap-1 font-semibold text-error">
              <UIcon
                name="i-lucide-chevron-right"
                class="size-4 transition-transform group-open:rotate-90"
              />
              {{ t('app.farm.dangerZone') }}
            </summary>
            <p class="mt-2 text-sm text-muted">
              {{ t('app.farm.deleteLead') }}
            </p>
            <div class="mt-3 flex flex-col gap-2">
              <UInput
                v-model="confirmName"
                :placeholder="details.name"
                :aria-label="t('app.farm.typeName')"
                class="w-full"
              />
              <UButton
                color="error"
                icon="i-lucide-trash-2"
                class="self-start"
                :disabled="confirmName.trim() !== details.name"
                :label="t('app.farm.delete')"
                @click="deleteFarm"
              />
            </div>
          </details>
        </UCard>
      </div>
    </div>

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
