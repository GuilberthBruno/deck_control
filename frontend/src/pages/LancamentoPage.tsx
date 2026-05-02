import { useState } from 'react'
import type { FormEvent } from 'react'
import api from '../api/client'

export default function LancamentoPage() {
  const [data, setData] = useState(() => new Date().toISOString().slice(0, 10))
  const [forma, setForma] = useState<'pix' | 'ifood' | 'cartao' | 'especie'>('pix')
  const [modo, setModo] = useState<'increment' | 'set_final'>('increment')
  const [valor, setValor] = useState('')
  const [msg, setMsg] = useState('')

  async function onSubmit(e: FormEvent) {
    e.preventDefault()
    setMsg('')
    try {
      const v = Number(valor.replace(',', '.'))
      await api.post('/vendas/lancamento', { data, forma, modo, valor: v })
      setMsg('Lançado com sucesso.')
      setValor('')
    } catch (ex: unknown) {
      setMsg('Erro ao lançar.')
    }
  }

  return (
    <div className="max-w-md space-y-4">
      <h1 className="text-2xl font-semibold">Lançamento rápido</h1>
      <form onSubmit={onSubmit} className="space-y-3 rounded-xl border border-zinc-800 bg-zinc-900 p-4">
        <label className="block text-sm">
          Data
          <input
            type="date"
            className="mt-1 w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
            value={data}
            onChange={(e) => setData(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm">
          Forma
          <select
            className="mt-1 w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
            value={forma}
            onChange={(e) => setForma(e.target.value as typeof forma)}
          >
            <option value="pix">Pix</option>
            <option value="ifood">iFood</option>
            <option value="cartao">Cartão</option>
            <option value="especie">Espécie</option>
          </select>
        </label>
        <label className="block text-sm">
          Modo
          <select
            className="mt-1 w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
            value={modo}
            onChange={(e) => setModo(e.target.value as typeof modo)}
          >
            <option value="increment">Somar ao atual</option>
            <option value="set_final">Definir valor final</option>
          </select>
        </label>
        <label className="block text-sm">
          Valor (R$)
          <input
            className="mt-1 w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
            value={valor}
            onChange={(e) => setValor(e.target.value)}
            placeholder="19,90"
            required
          />
        </label>
        <button type="submit" className="w-full rounded-lg bg-violet-600 py-2 font-medium">
          Lançar
        </button>
      </form>
      {msg && <p className="text-sm text-zinc-400">{msg}</p>}
    </div>
  )
}
