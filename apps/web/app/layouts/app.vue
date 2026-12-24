<script setup lang="ts">
import type { DropdownMenuItem } from '@nuxt/ui'

const { t } = useI18n()
const localePath = useLocalePath()
const route = useRoute()
const { me, farm, selectFarm, signOut } = useAuth()
const { years, selected: harvestYear, load: loadHarvestYears, lockOf } = useHarvestYear()

await loadHarvestYears()
watch(() => farm.value?.id, () => loadHarvestYears())

const navigation = computed(() => [
  { label: t('app.nav.home'), to: localePath('/app'), exact: true, desktopOnly: false },
  { label: t('app.nav.tasks'), to: localePath('/app/tasks'), exact: false, desktopOnly: false },
  { label: t('app.nav.planning'), to: localePath('/app/planning'), exact: false, desktopOnly: true },
  // Reports open from the Farm page and belong to it.
  { label: t('app.nav.farm'), to: localePath('/app/farm'), exact: false, desktopOnly: false, also: `${localePath('/app')}/reports` }
])

function isActive(item: { to: string, exact: boolean, also?: string }) {
  if (item.exact) return route.path === item.to
  return route.path.startsWith(item.to) || (item.also !== undefined && route.path.startsWith(item.also))
}

// USelect speaks undefined for "nothing selected"; the shared state uses null.
const harvestYearModel = computed({
  get: () => harvestYear.value ?? undefined,
  set: (year: number | undefined) => { harvestYear.value = year ?? null }
})

const yearItems = computed(() => years.value.map(year => ({
  label: String(year),
  value: year,
  icon: lockOf(year) ? 'i-lucide-lock' : undefined
})))
const selectedLocked = computed(() => lockOf(harvestYear.value) !== null)

// `years` runs from the latest backwards; the arrows step to existing years only.
const yearIndex = computed(() => harvestYear.value === null ? -1 : years.value.indexOf(harvestYear.value))
const earlierYear = computed(() => yearIndex.value < 0 ? undefined : years.value[yearIndex.value + 1])
const laterYear = computed(() => years.value[yearIndex.value - 1])

useSeoMeta({ robots: 'noindex, nofollow' })

async function onSignOut() {
  await signOut()
  await navigateTo(localePath('/app/sign-in'))
}

const userMenu = computed<DropdownMenuItem[][]>(() => [
  [
    { label: me.value?.user.name ?? '', type: 'label' }
  ],
  // On phones the header has no farm switcher; switching lives here instead.
  (me.value?.memberships ?? []).map(m => ({
    label: m.farm.name,
    icon: m.farm.id === farm.value?.id ? 'i-lucide-check' : 'i-lucide-tractor',
    class: 'sm:hidden',
    onSelect: () => selectFarm(m.farm.id)
  })),
  navigation.value.filter(item => !item.desktopOnly).map(item => ({ label: item.label, to: item.to, class: 'md:hidden' })),
  [{ label: t('app.nav.account'), icon: 'i-lucide-user-cog', to: localePath('/app/account') }],
  [{ label: t('app.nav.signOut'), icon: 'i-lucide-log-out', onSelect: onSignOut }]
])
</script>

<template>
  <div class="flex min-h-screen flex-col bg-default text-default">
    <header class="sticky top-0 z-50 border-b border-default bg-default/90 backdrop-blur-md print:hidden">
      <div class="container-page container-wide flex h-16 items-center justify-between gap-4">
        <div class="flex min-w-0 items-center gap-4">
          <NuxtLink
            :to="localePath('/app')"
            class="shrink-0"
          >
            <CropstarLogo compact />
          </NuxtLink>
          <AppFarmSwitcher />
        </div>

        <nav class="hidden items-center gap-1 md:flex">
          <UButton
            v-for="item in navigation"
            :key="item.to"
            :to="item.to"
            color="neutral"
            :variant="isActive(item) ? 'soft' : 'ghost'"
            size="sm"
            :label="item.label"
          />
        </nav>

        <div class="flex shrink-0 items-center gap-2">
          <div
            v-if="years.length"
            class="flex items-center"
          >
            <UButton
              color="neutral"
              variant="ghost"
              size="xs"
              icon="i-lucide-chevron-left"
              :disabled="earlierYear === undefined"
              :aria-label="t('app.harvestYear.earlier')"
              :title="t('app.harvestYear.earlier')"
              data-testid="harvest-year-earlier"
              @click="harvestYearModel = earlierYear"
            />
            <USelect
              v-model="harvestYearModel"
              :items="yearItems"
              :icon="selectedLocked ? 'i-lucide-lock' : 'i-lucide-wheat'"
              size="sm"
              class="w-28"
              :aria-label="t('app.harvestYear.label')"
              :title="selectedLocked ? t('app.harvestYear.lockedTitle') : t('app.harvestYear.label')"
              data-testid="harvest-year"
            />
            <UButton
              color="neutral"
              variant="ghost"
              size="xs"
              icon="i-lucide-chevron-right"
              :disabled="laterYear === undefined"
              :aria-label="t('app.harvestYear.later')"
              :title="t('app.harvestYear.later')"
              data-testid="harvest-year-later"
              @click="harvestYearModel = laterYear"
            />
          </div>
          <LocaleSwitch />
          <UDropdownMenu
            :items="userMenu"
            :content="{ align: 'end' }"
          >
            <UButton
              color="neutral"
              variant="ghost"
              icon="i-lucide-circle-user-round"
              :aria-label="t('app.nav.userMenu')"
              data-testid="user-menu"
            />
          </UDropdownMenu>
        </div>
      </div>
    </header>

    <main
      class="container-page flex-1 print:py-0"
      :class="[route.meta.wide && 'container-wide', route.meta.dense ? 'pt-3 pb-1' : 'py-10']"
    >
      <slot />
    </main>
  </div>
</template>
