import { useQuery } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import api from '../api/client'
import { useAuth } from '../auth/AuthProvider'

function todayISO() {
  return new Date().toISOString().slice(0, 10)
}

function monthStart() {
  const d = new Date()
  return new Date(d.getFullYear(), d.getMonth(), 1).toISOString().slice(0, 10)
}

export default function DashboardPage() {
  const { user } = useAuth()
  const [inicio, setInicio] = useState(monthStart)
  const [fim, setFim] = useState(todayISO)
  const can = user?.role === 'admin' || user?.role === 'gerente'

  const q = useQuery({
    queryKey: ['dash', inicio, fim],
    queryFn: async () => {
      const { data } = await api.get('/relatorios/dashboard', { params: { inicio, fim } })
      return data as {
        faturamento_periodo: number
        cmv_periodo: number
        margem_bruta_pct: number
        insumos_abaixo_minimo: number
      }
    },
    enabled: can,
  })

  const greeting = useMemo(() => `Olá, ${user?.nome}`, [user])

  if (!can) {
    return (
      <div>
        <h1 className="text-2xl font-semibold">{greeting}</h1>
        <p className="mt-2 text-zinc-400">Use o menu para lançamentos e baixa de venda.</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">{greeting}</h1>
      <div className="flex flex-wrap gap-4">
        <label className="text-sm">
          Início
          <input
            type="date"
            className="ml-2 rounded border border-zinc-700 bg-zinc-900 px-2 py-1"
            value={inicio}
            onChange={(e) => setInicio(e.target.value)}
          />
        </label>
        <label className="text-sm">
          Fim
          <input
            type="date"
            className="ml-2 rounded border border-zinc-700 bg-zinc-900 px-2 py-1"
            value={fim}
            onChange={(e) => setFim(e.target.value)}
          />
        </label>
      </div>
      {q.isLoading && <p className="text-zinc-500">Carregando KPIs…</p>}
      {q.data && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Kpi title="Faturamento" value={`R$ ${q.data.faturamento_periodo.toFixed(2)}`} />
          <Kpi title="CMV" value={`R$ ${q.data.cmv_periodo.toFixed(2)}`} />
          <Kpi title="Margem bruta" value={`${q.data.margem_bruta_pct.toFixed(1)} %`} />
          <Kpi title="Insumos &lt; mínimo" value={String(q.data.insumos_abaixo_minimo)} />
        </div>
      )}
    </div>
  )
}

function Kpi({ title, value }: { title: string; value: string }) {
  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-4">
      <p className="text-sm text-zinc-500">{title}</p>
      <p className="mt-1 text-xl font-semibold text-violet-300">{value}</p>
    </div>
  )
}
