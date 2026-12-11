import { Link, NavLink, useNavigate } from 'react-router-dom';
import { ScanLine, History, GitCompareArrows, LogOut, UserCircle } from 'lucide-react';
import { useAuth } from '../api/AuthContext';

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  async function handleLogout() {
    await logout();
    navigate('/auth');
  }

  const linkClass = ({ isActive }) =>
    `inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition ${
      isActive
        ? 'bg-emerald-50 text-emerald-700'
        : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
    }`;

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
        <Link to="/" className="flex items-center gap-2 font-bold text-slate-900">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-600 text-white">
            <ScanLine className="h-4 w-4" aria-hidden="true" />
          </span>
          <span>LabelLens</span>
        </Link>

        {user ? (
          <nav aria-label="Primary navigation" className="flex items-center gap-1 sm:gap-2">
            <NavLink to="/" end className={linkClass}>
              <ScanLine className="h-4 w-4" aria-hidden="true" />
              <span className="hidden sm:inline">Scan</span>
            </NavLink>
            <NavLink to="/history" className={linkClass}>
              <History className="h-4 w-4" aria-hidden="true" />
              <span className="hidden sm:inline">History</span>
            </NavLink>
            <NavLink to="/compare" className={linkClass}>
              <GitCompareArrows className="h-4 w-4" aria-hidden="true" />
              <span className="hidden sm:inline">Compare</span>
            </NavLink>
            <NavLink to="/profile" className={linkClass}>
              <UserCircle className="h-4 w-4" aria-hidden="true" />
              <span className="hidden sm:inline">{user.username || 'Profile'}</span>
            </NavLink>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs sm:text-sm font-medium text-slate-700 hover:bg-slate-100"
              aria-label="Sign out"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
              <span className="hidden sm:inline">Sign out</span>
            </button>
          </nav>
        ) : (
          <Link
            to="/auth"
            className="rounded-lg bg-emerald-600 px-3.5 py-1.5 text-sm font-medium text-white hover:bg-emerald-700"
          >
            Sign in
          </Link>
        )}
      </div>
    </header>
  );
}
