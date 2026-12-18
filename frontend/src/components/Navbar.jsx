import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  ScanLine,
  History,
  GitCompareArrows,
  LogOut,
  UserCircle,
  ClipboardList,
} from 'lucide-react';
import { useAuth } from '../api/AuthContext';

const NAV_ITEMS = [
  { to: '/', label: 'Scan', icon: ScanLine, end: true },
  { to: '/log', label: 'Daily Log', shortLabel: 'Log', icon: ClipboardList },
  { to: '/history', label: 'History', icon: History },
  { to: '/compare', label: 'Compare', icon: GitCompareArrows },
  { to: '/profile', label: 'Profile', icon: UserCircle },
];

export default function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  async function handleLogout() {
    await logout();
    navigate('/auth');
  }

  const desktopLink = ({ isActive }) =>
    `inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-sm font-semibold transition ${
      isActive
        ? 'bg-[#E8F5EF] text-[#0F7657]'
        : 'text-[#5A655D] hover:text-[#151B16] hover:bg-[#EEF1EB]'
    }`;

  const mobileLink = ({ isActive }) =>
    `flex flex-col items-center justify-center gap-0.5 py-2 min-h-[52px] flex-1 text-[11px] font-semibold transition ${
      isActive ? 'text-[#0F7657]' : 'text-[#5A655D]'
    }`;

  return (
    <>
      <header className="sticky top-0 z-30 border-b border-[#E2E6DE] bg-[#F6F7F4]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <Link to="/" className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#0F7657] text-white shadow-xs">
              <ScanLine className="h-4.5 w-4.5" aria-hidden="true" />
            </span>
            <div className="leading-tight">
              <span className="block text-[15px] font-extrabold tracking-tight text-[#151B16]">
                LabelLens
              </span>
              <span className="hidden sm:block text-[10px] font-medium uppercase tracking-wider text-[#5A655D]">
                Nutrition Lab
              </span>
            </div>
          </Link>

          {user ? (
            <div className="flex items-center gap-2">
              <nav aria-label="Primary navigation" className="hidden md:flex items-center gap-1">
                {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
                  <NavLink key={to} to={to} end={end} className={desktopLink}>
                    <Icon className="h-4 w-4" aria-hidden="true" />
                    <span>{to === '/profile' && user.username ? user.username : label}</span>
                  </NavLink>
                ))}
              </nav>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 rounded-xl border border-[#D5DBD0] bg-white px-3 py-2 text-xs font-semibold text-[#151B16] hover:bg-[#EEF1EB] min-h-[38px]"
                aria-label="Sign out"
              >
                <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
                <span className="hidden sm:inline">Sign out</span>
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <span className="hidden sm:inline-flex items-center rounded-full bg-[#EEF1EB] border border-[#E2E6DE] px-2.5 py-1 text-[11px] font-semibold text-[#5A655D]">
                Guest Quick Scan
              </span>
              <Link
                to="/auth"
                className="btn-primary inline-flex items-center px-4 text-sm min-h-[38px]"
              >
                Sign in
              </Link>
            </div>
          )}
        </div>
      </header>

      {/* Fixed mobile bottom tab bar for one-handed grocery aisle use */}
      {user && (
        <nav
          aria-label="Mobile navigation"
          className="fixed inset-x-0 bottom-0 z-40 flex md:hidden border-t border-[#E2E6DE] bg-white/95 backdrop-blur-md px-1"
          style={{ paddingBottom: 'env(safe-area-inset-bottom, 0px)' }}
        >
          {NAV_ITEMS.map(({ to, label, shortLabel, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={mobileLink}>
              {({ isActive }) => (
                <>
                  <span
                    className={`flex h-7 w-10 items-center justify-center rounded-full transition ${
                      isActive ? 'bg-[#E8F5EF] text-[#0F7657]' : ''
                    }`}
                  >
                    <Icon className="h-4.5 w-4.5" aria-hidden="true" />
                  </span>
                  <span>{shortLabel || label}</span>
                </>
              )}
            </NavLink>
          ))}
        </nav>
      )}
    </>
  );
}
