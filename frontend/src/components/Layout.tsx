import { Files, LayoutGrid, Moon, Sun } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, Outlet, useLocation } from "react-router-dom";

export function Layout() {
  const { pathname, hash } = useLocation();
  const [dark, setDark] = useState(
    document.documentElement.dataset.theme === "dark",
  );

  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView();
    else window.scrollTo(0, 0);
  }, [pathname, hash]);

  function toggleTheme() {
    const next = dark ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("pdf-toolkit-theme", next);
    } catch {
      // The current page still honors the theme in private browser contexts.
    }
    setDark(!dark);
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="container flex items-center justify-between gap-4">
          <Link to="/" className="brand">
            <span className="brand-mark">
              <Files size={21} strokeWidth={2} aria-hidden="true" />
            </span>
            <span>PDF Toolkit</span>
          </Link>
          <nav
            className="flex items-center gap-2 sm:gap-4"
            aria-label="Menú principal"
          >
            <Link to="/#herramientas" className="nav-link">
              <LayoutGrid size={16} aria-hidden="true" />
              <span>Herramientas</span>
            </Link>
            <button
              type="button"
              className="icon-button theme-button"
              onClick={toggleTheme}
              aria-label={dark ? "Activar modo claro" : "Activar modo oscuro"}
              title={dark ? "Modo claro" : "Modo oscuro"}
            >
              {dark ? (
                <Sun size={19} aria-hidden="true" />
              ) : (
                <Moon size={19} aria-hidden="true" />
              )}
            </button>
          </nav>
        </div>
      </header>
      <main className="container app-main">
        <Outlet />
      </main>
      <footer className="app-footer">
        <div className="container flex flex-wrap items-center justify-between gap-2">
          <span>PDF Toolkit</span>
          <span>
            Los resultados caducan en una hora de forma predeterminada.
          </span>
        </div>
      </footer>
    </div>
  );
}
