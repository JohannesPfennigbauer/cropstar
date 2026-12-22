<script setup lang="ts">
import type { CommandPaletteGroup } from '@nuxt/ui'
import type { GridPick } from '~/utils/planning-grid'

// A searchable list at a grid cell, for cells whose values are chosen, not typed.
const props = defineProps<{
  pick: GridPick
  groups: CommandPaletteGroup[]
  placeholder: string
}>()

const emit = defineEmits<{ close: [] }>()

const search = ref(props.pick.search)
const panel = ref<HTMLElement | null>(null)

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
    <div
      ref="panel"
      class="fixed z-50 w-80 overflow-hidden rounded-lg border border-default bg-default shadow-lg"
      :style="style"
      data-testid="grid-picker"
      @keydown.esc.stop="emit('close')"
    >
      <UCommandPalette
        v-model:search-term="search"
        :groups="groups"
        :placeholder="placeholder"
        autofocus
        class="h-90"
        :ui="{ input: '[&>input]:h-10 [&>input]:text-sm' }"
      />
    </div>
  </Teleport>
</template>
