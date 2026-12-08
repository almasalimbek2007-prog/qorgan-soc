import { api } from '../api/client'
import type { UserBrief } from '../api/types'
import { useApi } from './useApi'

export function useAssignees() {
  const { data } = useApi(() => api.get<UserBrief[]>('/users/assignable'), [])
  const users = data ?? []
  const nameOf = (id: number | null) => (id ? users.find((u) => u.id === id)?.username ?? `#${id}` : '—')
  return { users, nameOf }
}
