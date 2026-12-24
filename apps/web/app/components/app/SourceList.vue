<script setup lang="ts">
import { citedSources, type SourceRef } from '~/utils/sources'

// The full citations behind the short names of a page's tooltips.
const props = defineProps<{ sources: SourceRef[] }>()

const { t } = useI18n()

const cited = computed(() => citedSources(props.sources))
</script>

<template>
  <section
    v-if="cited.length"
    class="border-t border-default/60 py-3 text-xs text-muted"
    data-testid="source-list"
  >
    <h2 class="font-medium">
      {{ t('app.sources') }}
    </h2>
    <ul class="mt-1 space-y-0.5">
      <li
        v-for="source in cited"
        :key="source.citation"
      >
        <span class="font-medium text-toned">{{ source.short }}</span>
        ·
        <a
          v-if="source.url"
          :href="source.url"
          target="_blank"
          rel="noopener"
          class="hover:underline"
        >{{ source.citation }}</a>
        <span v-else>{{ source.citation }}</span>
      </li>
    </ul>
  </section>
</template>
