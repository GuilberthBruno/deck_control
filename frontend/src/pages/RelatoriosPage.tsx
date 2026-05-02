import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import api from '../api/client'
import { useAuth } from '../auth/AuthProvider'

function monthStart() {
  const d = new Date()
  return new Date(d.getFullYear(), d.getMonth(), 1).toISOString().slice(0, 10)
}

function todayISO() {
  return new Date().toISOString().slice(0, 10)
}

export default function RelatoriosPage() {
  const { user } = useAuth()
  const [inicio, setInicio] = useState(monthStart)
  const [fim, setFim] = useState(todayISO)
  const can = user?.role === 'admin' || user?.role === 'gerente'

  const top = useQuery({
    queryKey: ['top', inicio, fim],
    queryFn: async () => (await api.get('/relatorios/top-produtos', { params: { inicio, fim } })).data,
    enabled: can,
  })

  if (!can) return <p className="text-zinc-500">Apenas gerente ou admin.</p>

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Relatórios</h1>
      <div className="flex gap-4 text-sm">
        <label>
          Início
          <input
            type="date"
            className="ml-2 rounded border border-zinc-700 bg-zinc-900 px-2 py-1"
            value={inicio}
            onChange={(e) => setInicio(e.target.value)}
          />
        </label>
        <label>
          Fim
          <input
            type="date"
            className="ml-2 rounded border border-zinc-700 bg-zinc-900 px-2 py-1"
            value={fim}
            onChange={(e) => setFim(e.target.value)}
          />
        </label>
      </div>
      <h2 className="font-medium">Top produtos (baixas)</h2>
      <ul className="text-sm text-zinc-300">
        {(top.data as { produto_id: number; qtd: number }[] | undefined)?.map((r) => (
          <li key={r.produto_id}>
            Produto #{r.produto_id}: {r.qtd}
          </li>
        ))}
      </ul>
    </div>
  )
}
