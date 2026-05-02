import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import type { FormEvent } from 'react'
import api from '../api/client'
import { useAuth } from '../auth/AuthProvider'

type Insumo = { id: number; nome: string; qtd_atual: number; qtd_minima: number; custo_medio: number; ativo: boolean }

export default function InsumosPage() {
  const { user } = useAuth()
  const qc = useQueryClient()
  const [nome, setNome] = useState('')
  const q = useQuery({
    queryKey: ['insumos'],
    queryFn: async () => (await api.get<Insumo[]>('/insumos')).data,
    enabled: user?.role === 'admin' || user?.role === 'gerente',
  })

  const create = useMutation({
    mutationFn: () => api.post('/insumos', { nome, qtd_minima: 0 }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['insumos'] })
      setNome('')
    },
  })

  if (user?.role !== 'admin' && user?.role !== 'gerente') {
    return <p className="text-zinc-500">Apenas gerente ou admin.</p>
  }

  function onCreate(e: FormEvent) {
    e.preventDefault()
    create.mutate()
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Insumos</h1>
      <form onSubmit={onCreate} className="flex flex-wrap gap-2">
        <input
          className="rounded border border-zinc-700 bg-zinc-900 px-2 py-1"
          placeholder="Nome do insumo"
          value={nome}
          onChange={(e) => setNome(e.target.value)}
          required
        />
        <button type="submit" className="rounded bg-violet-600 px-3 py-1">
          Adicionar
        </button>
      </form>
      <ul className="space-y-2">
        {(q.data ?? []).map((i) => (
          <li key={i.id} className="rounded border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm">
            <span className="font-medium">{i.nome}</span>
            <span className="ml-3 text-zinc-400">
              estoque: {i.qtd_atual.toFixed(2)} | mín: {i.qtd_minima} | CM: R${' '}
              {i.custo_medio.toFixed(2)}
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}
