import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/AuthProvider'

const links = [
  { to: '/', label: 'Dashboard' },
  { to: '/lancamento', label: 'Lançamento' },
  { to: '/baixa', label: 'Baixa venda' },
  { to: '/insumos', label: 'Insumos' },
  { to: '/produtos', label: 'Produtos / Ficha' },
  { to: '/fornecedores', label: 'Fornecedores' },
  { to: '/compras', label: 'Compras' },
  { to: '/relatorios', label: 'Relatórios' },
  { to: '/usuarios', label: 'Usuários' },
]

export default function ShellLayout() {
  const { user, logout } = useAuth()
  const isAdmin = user?.role === 'admin'

  return (
    <div className="flex min-h-screen flex-col bg-zinc-950 text-zinc-100">
      <header className="border-b border-zinc-800 bg-zinc-900 px-4 py-3">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-2">
          <span className="font-semibold text-violet-400">Deck</span>
          <nav className="flex flex-wrap gap-2 text-sm">
            {links
              .filter((l) => l.to !== '/usuarios' || isAdmin)
              .map((l) => (
                <NavLink
                  key={l.to}
                  to={l.to}
                  end={l.to === '/'}
                  className={({ isActive }) =>
                    `rounded px-2 py-1 ${isActive ? 'bg-violet-600 text-white' : 'text-zinc-400 hover:text-white'}`
                  }
                >
                  {l.label}
                </NavLink>
              ))}
          </nav>
          <div className="flex items-center gap-2 text-sm text-zinc-400">
            <span>{user?.nome}</span>
            <button
              type="button"
              className="rounded border border-zinc-600 px-2 py-1 hover:bg-zinc-800"
              onClick={logout}
            >
              Sair
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl flex-1 p-4">
        <Outlet />
      </main>
    </div>
  )
}
