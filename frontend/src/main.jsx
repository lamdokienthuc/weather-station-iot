import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import './index.css'
import Dashboard from './pages/Dashboard'
import History from './pages/History'

function NavBar() {
  const linkClass = ({ isActive }) =>
    `px-4 py-2 rounded-lg font-medium transition-colors ${
      isActive ? 'bg-blue-600 text-white' : 'text-gray-300 hover:bg-gray-700'
    }`
  return (
    <nav className="bg-gray-900 border-b border-gray-700 px-6 py-3 flex items-center gap-4">
      <span className="text-white font-bold text-lg mr-4">Trạm Quan Trắc</span>
      <NavLink to="/" className={linkClass} end>Dashboard</NavLink>
      <NavLink to="/history" className={linkClass}>Lịch sử</NavLink>
    </nav>
  )
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <BrowserRouter>
    <div className="min-h-screen bg-gray-950 text-white">
      <NavBar />
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/history" element={<History />} />
      </Routes>
    </div>
  </BrowserRouter>
)
