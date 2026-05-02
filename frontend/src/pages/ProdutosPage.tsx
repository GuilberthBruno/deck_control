import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import type { FormEvent } from 'react'
import api from '../api/client'
import { useAuth } from '../auth/AuthProvider'

type Produto = { id: number; nome: string; preco_venda: number }
type Insumo = { id: number; nome: string }

export default function ProdutosPage() {
  const { user } = useAuth()
  const qc = useQueryClient()
  const [nome, setNome] = useState('')
  const [preco, setPreco] = useState('0')
  const [selProd, setSelProd] = useState<number | null>(null)
  const [fichaLines, setFichaLines] = useState<{ insumo_id: number; qtd: string }[]>([
    { insumo_id: 0, qtd: '' },
  ])

  const produtos = useQuery({
    queryKey: ['produtos'],
    queryFn: async () => (await api.get<Produto[]>('/produtos')).data,
    enabled: user?.role === 'admin' || user?.role === 'gerente',
  })
  const insumos = useQuery({
    queryKey: ['insumos'],
    queryFn: async () => (await api.get<Insumo[]>('/insumos')).data,
    enabled: user?.role === 'admin' || user?.role === 'gerente',
  })

  const createProd = useMutation({
    mutationFn: () => api.post('/produtos', { nome, preco_venda: Number(preco.replace(',', '.')) }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['produtos'] })
      setNome('')
    },
  })

  const saveFicha = useMutation({
    mutationFn: () => {
      if (!selProd) return Promise.reject()
      const linhas = fichaLines
        .filter((l) => l.insumo_id > 0 && l.qtd)
        .map((l) => ({ insumo_id: l.insumo_id, qtd_consumida: Number(l.qtd.replace(',', '.')) }))
      return api.post(`/produtos/${selProd}/ficha`, linhas)
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['produtos'] }),
  })

  if (user?.role !== 'admin' && user?.role !== 'gerente') {
    return <p className="text-zinc-500">Apenas gerente ou admin.</p>
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Produtos e ficha técnica</h1>
      <form
        onSubmit={(e: FormEvent) => {
          e.preventDefault()
          createProd.mutate()
        }}
        className="flex flex-wrap gap-2"
      >
        <input
          className="rounded border border-zinc-700 bg-zinc-900 px-2 py-1"
          placeholder="Nome produto"
          value={nome}
          onChange={(e) => setNome(e.target.value)}
        />
        <input
          className="w-28 rounded border border-zinc-700 bg-zinc-900 px-2 py-1"
          placeholder="Preço"
          value={preco}
          onChange={(e) => setPreco(e.target.value)}
        />
        <button type="submit" className="rounded bg-violet-600 px-3 py-1">
          Criar
        </button>
      </form>

      <div className="rounded border border-zinc-800 bg-zinc-900 p-4">
        <h2 className="mb-2 font-medium">Ficha técnica</h2>
        <select
          className="mb-3 w-full max-w-md rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
          value={selProd ?? ''}
          onChange={(e) => setSelProd(Number(e.target.value) || null)}
        >
          <option value="">Selecione produto</option>
          {(produtos.data ?? []).map((p) => (
            <option key={p.id} value={p.id}>
              {p.nome}
            </option>
          ))}
        </select>
        {fichaLines.map((line, idx) => (
          <div key={idx} className="mb-2 flex flex-wrap gap-2">
            <select
              className="rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
              value={line.insumo_id || ''}
              onChange={(e) => {
                const v = Number(e.target.value)
                setFichaLines((rows) =>
                  rows.map((r, i) => (i === idx ? { ...r, insumo_id: v } : r)),
                )
              }}
            >
              <option value={0}>Insumo</option>
              {(insumos.data ?? []).map((i) => (
                <option key={i.id} value={i.id}>
                  {i.nome}
                </option>
              ))}
            </select>
            <input
              className="w-24 rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
              placeholder="qtd"
              value={line.qtd}
              onChange={(e) => {
                const v = e.target.value
                setFichaLines((rows) => rows.map((r, i) => (i === idx ? { ...r, qtd: v } : r)))
              }}
            />
          </div>
        ))}
        <button
          type="button"
          className="mr-2 text-sm text-violet-400"
          onClick={() => setFichaLines((r) => [...r, { insumo_id: 0, qtd: '' }])}
        >
          + linha
        </button>
        <button
          type="button"
          disabled={!selProd || saveFicha.isPending}
          className="rounded bg-violet-600 px-3 py-1 disabled:opacity-50"
          onClick={() => saveFicha.mutate()}
        >
          Salvar ficha
        </button>
      </div>
    </div>
  )
}
