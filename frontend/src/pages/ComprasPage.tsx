import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import type { FormEvent } from 'react'
import api from '../api/client'
import { useAuth } from '../auth/AuthProvider'

type Insumo = { id: number; nome: string }
type F = { id: number; nome: string }

export default function ComprasPage() {
  const { user } = useAuth()
  const qc = useQueryClient()
  const [data, setData] = useState(() => new Date().toISOString().slice(0, 10))
  const [forn, setForn] = useState<number | ''>('')
  const [insumo, setInsumo] = useState<number | ''>('')
  const [qtd, setQtd] = useState('')
  const [preco, setPreco] = useState('')

  const insumos = useQuery({
    queryKey: ['insumos'],
    queryFn: async () => (await api.get<Insumo[]>('/insumos')).data,
    enabled: user?.role === 'admin' || user?.role === 'gerente',
  })
  const forns = useQuery({
    queryKey: ['forn'],
    queryFn: async () => (await api.get<F[]>('/fornecedores')).data,
    enabled: user?.role === 'admin' || user?.role === 'gerente',
  })

  const mut = useMutation({
    mutationFn: () =>
      api.post('/compras', {
        data,
        fornecedor_id: forn === '' ? null : forn,
        itens: [
          {
            insumo_id: insumo,
            qtd: Number(qtd.replace(',', '.')),
            preco_unitario: Number(preco.replace(',', '.')),
          },
        ],
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['insumos'] }),
  })

  if (user?.role !== 'admin' && user?.role !== 'gerente') {
    return <p className="text-zinc-500">Apenas gerente ou admin.</p>
  }

  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-2xl font-semibold">Nova compra</h1>
      <form
        onSubmit={(e: FormEvent) => {
          e.preventDefault()
          mut.mutate()
        }}
        className="space-y-3 rounded border border-zinc-800 bg-zinc-900 p-4"
      >
        <label className="block text-sm">
          Data
          <input
            type="date"
            className="mt-1 w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
            value={data}
            onChange={(e) => setData(e.target.value)}
          />
        </label>
        <label className="block text-sm">
          Fornecedor (opcional)
          <select
            className="mt-1 w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
            value={forn}
            onChange={(e) => setForn(e.target.value ? Number(e.target.value) : '')}
          >
            <option value="">—</option>
            {(forns.data ?? []).map((f) => (
              <option key={f.id} value={f.id}>
                {f.nome}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm">
          Insumo
          <select
            className="mt-1 w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
            value={insumo}
            onChange={(e) => setInsumo(Number(e.target.value))}
            required
          >
            <option value="">Selecione</option>
            {(insumos.data ?? []).map((i) => (
              <option key={i.id} value={i.id}>
                {i.nome}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm">
          Quantidade
          <input
            className="mt-1 w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
            value={qtd}
            onChange={(e) => setQtd(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          Preço unitário
          <input
            className="mt-1 w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
            value={preco}
            onChange={(e) => setPreco(e.target.value)}
            required
          />
        </label>
        <button type="submit" className="w-full rounded bg-violet-600 py-2">
          Registrar compra
        </button>
      </form>
      {mut.isSuccess && <p className="text-emerald-400">Compra registrada.</p>}
    </div>
  )
}
