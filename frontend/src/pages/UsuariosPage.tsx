import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import type { FormEvent } from 'react'
import api from '../api/client'
import { useAuth } from '../auth/AuthProvider'

type U = { id: number; email: string; nome: string; role: string }

export default function UsuariosPage() {
  const { user } = useAuth()
  const qc = useQueryClient()
  const [email, setEmail] = useState('')
  const [nome, setNome] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState('garcom')

  const q = useQuery({
    queryKey: ['users'],
    queryFn: async () => (await api.get<U[]>('/usuarios')).data,
    enabled: user?.role === 'admin',
  })

  const mut = useMutation({
    mutationFn: () => api.post('/usuarios', { email, nome, password, role }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['users'] })
      setEmail('')
      setNome('')
      setPassword('')
    },
  })

  if (user?.role !== 'admin') {
    return <p className="text-zinc-500">Apenas administrador.</p>
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Usuários</h1>
      <form
        onSubmit={(e: FormEvent) => {
          e.preventDefault()
          mut.mutate()
        }}
        className="max-w-md space-y-2 rounded border border-zinc-800 bg-zinc-900 p-4"
      >
        <input
          className="w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
          placeholder="email"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
        <input
          className="w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
          placeholder="nome"
          value={nome}
          onChange={(e) => setNome(e.target.value)}
          required
        />
        <input
          className="w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
          placeholder="senha (min 6)"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
        <select
          className="w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1"
          value={role}
          onChange={(e) => setRole(e.target.value)}
        >
          <option value="garcom">garçom</option>
          <option value="gerente">gerente</option>
          <option value="admin">admin</option>
        </select>
        <button type="submit" className="w-full rounded bg-violet-600 py-2">
          Criar usuário
        </button>
      </form>
      <ul className="text-sm">
        {(q.data ?? []).map((u) => (
          <li key={u.id} className="border-b border-zinc-800 py-1">
            {u.nome} — {u.email} ({u.role})
          </li>
        ))}
      </ul>
    </div>
  )
}
