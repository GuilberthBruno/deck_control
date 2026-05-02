import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import type { FormEvent } from 'react'
import api from '../api/client'
import { useAuth } from '../auth/AuthProvider'

type F = { id: number; nome: string }

export default function FornecedoresPage() {
  const { user } = useAuth()
  const qc = useQueryClient()
  const [nome, setNome] = useState('')
  const q = useQuery({
    queryKey: ['forn'],
    queryFn: async () => (await api.get<F[]>('/fornecedores')).data,
    enabled: user?.role === 'admin' || user?.role === 'gerente',
  })
  const add = useMutation({
    mutationFn: () => api.post('/fornecedores', { nome }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['forn'] })
      setNome('')
    },
  })

  if (user?.role !== 'admin' && user?.role !== 'gerente') {
    return <p className="text-zinc-500">Apenas gerente ou admin.</p>
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Fornecedores</h1>
      <form
        onSubmit={(e: FormEvent) => {
          e.preventDefault()
          add.mutate()
        }}
        className="flex gap-2"
      >
        <input
          className="rounded border border-zinc-700 bg-zinc-900 px-2 py-1"
          value={nome}
          onChange={(e) => setNome(e.target.value)}
          placeholder="Nome"
          required
        />
        <button type="submit" className="rounded bg-violet-600 px-3 py-1">
          Adicionar
        </button>
      </form>
      <ul className="space-y-1">
        {(q.data ?? []).map((f) => (
          <li key={f.id} className="text-sm text-zinc-300">
            {f.nome}
          </li>
        ))}
      </ul>
    </div>
  )
}
