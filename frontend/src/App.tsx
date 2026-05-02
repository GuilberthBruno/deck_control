import type { ReactNode } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth/AuthProvider'
import ShellLayout from './layout/ShellLayout'
import BaixaPage from './pages/BaixaPage'
import ComprasPage from './pages/ComprasPage'
import DashboardPage from './pages/DashboardPage'
import FornecedoresPage from './pages/FornecedoresPage'
import InsumosPage from './pages/InsumosPage'
import LancamentoPage from './pages/LancamentoPage'
import LoginPage from './pages/LoginPage'
import ProdutosPage from './pages/ProdutosPage'
import RelatoriosPage from './pages/RelatoriosPage'
import UsuariosPage from './pages/UsuariosPage'

function Private({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <p className="p-8 text-center text-zinc-500">Carregando…</p>
  if (!user) return <Navigate to="/login" replace />
  return <>{children}</>
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <Private>
            <ShellLayout />
          </Private>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="lancamento" element={<LancamentoPage />} />
        <Route path="baixa" element={<BaixaPage />} />
        <Route path="insumos" element={<InsumosPage />} />
        <Route path="produtos" element={<ProdutosPage />} />
        <Route path="fornecedores" element={<FornecedoresPage />} />
        <Route path="compras" element={<ComprasPage />} />
        <Route path="relatorios" element={<RelatoriosPage />} />
        <Route path="usuarios" element={<UsuariosPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
