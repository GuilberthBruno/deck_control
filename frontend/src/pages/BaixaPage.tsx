import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import api from '../api/client'

type Produto = { id: number; nome: string }

export default function BaixaPage() {
  const qc = useQueryClient()
  const [data, setData] = useState(() => new Date().toISOString().slice(0, 10))
  const [qtyById, setQtyById] = useState<Record<number, string>>({})

  const produtos = useQuery({
    queryKey: ['produtos'],
    queryFn: async () => {
      const { data: d } = await api.get<Produto[]>('/produtos')
      return d
    },
  })

  const mut = useMutation({
    mutationFn: async () => {
      const linhas = Object.entries(qtyById)
        .map(([id, s]) => ({ produto_id: Number(id), qtd: Number(s.replace(',', '.')) || 0 }))
        .filter((l) => l.qtd > 0)
      await api.post('/baixas', { data, linhas })
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['produtos'] })
      setQtyById({})
    },
  })

  const onSubmit = (e: FormEvent) => {
    e.preventDefault()
    mut.mutate()
  }

  const rows = useMemo(() => produtos.data ?? [], [produtos.data])

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Baixa de venda (por produto)</h1>
      <form onSubmit={onSubmit} className="space-y-4">
        <label className="text-sm">
          Data
          <input
            type="date"
            className="ml-2 rounded border border-zinc-700 bg-zinc-900 px-2 py-1"
            value={data}
            onChange={(e) => setData(e.target.value)}
          />
        </label>
        <div className="overflow-x-auto rounded border border-zinc-800">
          <table className="w-full text-left text-sm">
            <thead className="bg-zinc-900">
              <tr>
                <th className="p-2">Produto</th>
                <th className="p-2">Qtd</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((p) => (
                <tr key={p.id} className="border-t border-zinc-800">
                  <td className="p-2">{p.nome}</td>
                  <td className="p-2">
                    <input
                      className="w-24 rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
                      value={qtyById[p.id] ?? ''}
                      onChange={(e) => setQtyById((m) => ({ ...m, [p.id]: e.target.value }))}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <button
          type="submit"
          disabled={mut.isPending}
          className="rounded-lg bg-violet-600 px-4 py-2 disabled:opacity-50"
        >
          {mut.isPending ? 'Registrando…' : 'Confirmar baixa'}
        </button>
        {mut.isError && <p className="text-red-400">Erro (verifique fichas e estoque).</p>}
        {mut.isSuccess && <p className="text-emerald-400">Baixa registrada.</p>}
      </form>
    </div>
  )
}
