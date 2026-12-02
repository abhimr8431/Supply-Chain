import { NavLink, Outlet } from 'react-router-dom'
import { useTheme } from '../contexts/ThemeContext'

const NAV_ITEMS = [
  { to: '/', label: 'Home' },
  { to: '/dashboard', label: 'Dashboard' },
  { to: '/map3d', label: '3D India Map' },
  { to: '/graph3d', label: '3D Graph' },
  { to: '/forecast', label: 'Forecast Studio' },
  { to: '/disruption', label: 'Disruption Lab' },
  { to: '/future', label: 'Future Analysis' },
  { to: '/training', label: 'Model Training' },
  { to: '/data', label: 'Data Setup' },
  { to: '/about', label: 'About' },
]

export default function Layout() {
  const { theme, toggleTheme } = useTheme()

  return (
    <div className="min-h-screen flex flex-col bg-dark-950 text-dark-100">
      <header className="sticky top-0 z-40 glass-dark border-b border-dark-800 px-4 py-3">
        <div className="max-w-7xl mx-auto flex items-center justify-between gap-4">
          <NavLink to="/" className="font-bold text-primary-400 tracking-tight whitespace-nowrap">
            India Supply Chain GNN
          </NavLink>
          <nav className="flex items-center gap-1 overflow-x-auto text-sm">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded-lg whitespace-nowrap transition-colors ${
                    isActive
                      ? 'bg-primary-500/20 text-primary-300 font-medium'
                      : 'text-dark-300 hover:text-white hover:bg-dark-800/60'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
          <button
            onClick={toggleTheme}
            className="px-3 py-1.5 rounded-lg text-xs border border-dark-700 text-dark-300 hover:text-white whitespace-nowrap"
            type="button"
          >
            {theme === 'dark' ? 'Light' : 'Dark'}
          </button>
        </div>
      </header>
      <main className="flex-1">
        <Outlet />
      </main>
    </div>
  )
}

