<script setup lang="ts">
import type { CommandPaletteGroup, CommandPaletteItem } from '@nuxt/ui'
import type { GridPick } from '~/utils/planning-grid'

// A searchable list at a grid cell, for cells whose values are chosen, not typed.
const props = defineProps<{
  pick: GridPick
  groups: CommandPaletteGroup[]
  placeholder: string
  /** For free text: the entry that takes what was typed, offered after the matching ones. */
  freeText?: (text: string) => CommandPaletteItem
  /** How many entries show at once; for a list to read through, all of them. */
  limit?: number
}>()

const emit = defineEmits<{ close: [] }>()

const search = ref('')
const panel = ref<HTMLElement | null>(null)

const shown = computed<CommandPaletteGroup[]>(() => {
  const text = search.value.trim()
  const known = props.groups.some(g => g.items?.some(i => i.label === text))
  if (!props.freeText || !text || known) return props.groups
  return [...props.groups, { id: 'free', ignoreFilter: true, items: [props.freeText(text)] }]
})

// Keys typed before the search field had the focus are entered into it as input: text set
// from outside leaves no entry highlighted, so Enter would miss.
async function enter(text: string) {
  await nextTick()
  const input = panel.value?.querySelector('input')
  if (!input) return
  input.value = text
  input.dispatchEvent(new Event('input'))
}
watch(() => props.pick.search, enter)
onMounted(() => {
  if (props.pick.search) enter(props.pick.search)
})

// Below the cell, or above it when there is no room.
const style = computed(() => {
  const height = 360
  const below = props.pick.rect.bottom + height < window.innerHeight
  return {
    left: `${Math.min(props.pick.rect.left, window.innerWidth - 340)}px`,
    top: below ? `${props.pick.rect.bottom + 4}px` : `${Math.max(8, props.pick.rect.top - height - 4)}px`
  }
})

function onPointerDown(event: PointerEvent) {
  if (panel.value && !panel.value.contains(event.target as Node)) emit('close')
}
onMounted(() => document.addEventListener('pointerdown', onPointerDown, true))
onBeforeUnmount(() => document.removeEventListener('pointerdown', onPointerDown, true))
</script>

<template>
  <Teleport to="body">
    <!-- The grid listens on the whole document; what is typed or pasted here is not for it. -->
    <div
      ref="panel"
      class="fixed z-50 w-80 overflow-hidden rounded-lg border border-default bg-default shadow-lg"
      :style="style"
      data-testid="grid-picker"
      @keydown.stop
      @keydown.esc="emit('close')"
      @copy.stop
      @cut.stop
      @paste.stop
    >
      <UCommandPalette
        v-model:search-term="search"
        :groups="shown"
        :fuse="limit ? { resultLimit: limit } : undefined"
        :placeholder="placeholder"
        autofocus
        class="h-90"
        :ui="{ input: '[&>input]:h-10 [&>input]:text-sm' }"
      />
    </div>
  </Teleport>
</template>
