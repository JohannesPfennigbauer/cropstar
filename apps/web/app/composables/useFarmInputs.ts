/** The Farm's seed and fertilisers, loaded once and shared by every picker. */
export function useFarmInputs() {
  const api = useApi()
  const { farm } = useAuth()
  return useAsyncData(
    () => `farm-inputs-picker-${farm.value?.id}`,
    async () => {
      if (!farm.value) return []
      return (await api.GET('/api/farms/{farm_id}/farm-inputs', {
        params: { path: { farm_id: farm.value.id } }
      })).data ?? []
    },
    { watch: [() => farm.value?.id] }
  )
}
