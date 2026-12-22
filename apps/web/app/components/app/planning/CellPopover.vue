<script setup lang="ts">
// A small panel at a grid cell, closed by Escape or a click elsewhere. Below the cell, or
// above it in the lower half of the window.
const props = withDefaults(defineProps<{
  rect: { left: number, top: number, bottom: number }
  width?: number
}>(), { width: 320 })

const emit = defineEmits<{ close: [] }>()

const panel = ref<HTMLElement | null>(null)

const style = computed(() => {
  const below = props.rect.top < window.innerHeight / 2
  return {
    width: `${props.width}px`,
    left: `${Math.max(8, Math.min(props.rect.left, window.innerWidth - props.width - 8))}px`,
    ...(below
      ? { top: `${props.rect.bottom + 4}px`, maxHeight: `${window.innerHeight - props.rect.bottom - 12}px` }
      : { bottom: `${window.innerHeight - props.rect.top + 4}px`, maxHeight: `${props.rect.top - 12}px` })
  }
})

function onPointerDown(event: PointerEvent) {
  const target = event.target as HTMLElement
  // Select menus open outside the panel but belong to it.
  if (target.closest('[data-reka-popper-content-wrapper], [role="listbox"]')) return
  if (panel.value && !panel.value.contains(target)) emit('close')
}
function onKeydown(event: KeyboardEvent) {
  // An open select menu takes Escape first.
  if (event.key !== 'Escape' || document.querySelector('[role="listbox"]')) return
  event.stopPropagation()
  emit('close')
}
onMounted(() => {
  document.addEventListener('pointerdown', onPointerDown, true)
  document.addEventListener('keydown', onKeydown, true)
})
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', onPointerDown, true)
  document.removeEventListener('keydown', onKeydown, true)
})
</script>

<template>
  <Teleport to="body">
    <div
      ref="panel"
      class="fixed z-50 overflow-y-auto rounded-lg border border-default bg-default p-3 shadow-lg"
      :style="style"
      data-testid="cell-popover"
    >
      <slot />
    </div>
  </Teleport>
</template>
