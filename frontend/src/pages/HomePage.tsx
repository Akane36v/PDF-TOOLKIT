import { FileText, Search, ShieldCheck, X } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { categories, toolList, type Category } from "../tools";

function normalize(value: string) {
  return value
    .toLowerCase()
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "");
}

export function HomePage() {
  const [category, setCategory] = useState<Category | "all">("all");
  const [query, setQuery] = useState("");
  const filter = normalize(query.trim());
  const visible = toolList.filter(
    (tool) =>
      (category === "all" || tool.category === category) &&
      normalize(`${tool.name} ${tool.description}`).includes(filter),
  );

  return (
    <div className="home">
      <section className="hero">
        <div className="hero-copy">
          <h1>
            Todo para tus <span>PDF</span>
          </h1>
          <p>Une, convierte y edita documentos desde tu equipo.</p>
          <div className="hero-privacy">
            <ShieldCheck size={17} aria-hidden="true" /> Procesamiento local de
            archivos
          </div>
        </div>
        <div className="hero-visual" aria-hidden="true">
          <div className="paper paper-back">
            <span />
            <span />
            <span />
          </div>
          <div className="paper paper-middle">
            <span />
            <span />
            <span />
          </div>
          <div className="paper paper-front">
            <div className="paper-icon">
              <FileText size={25} strokeWidth={1.7} />
            </div>
            <span />
            <span />
            <span />
          </div>
        </div>
      </section>
      <section
        id="herramientas"
        className="catalog"
        aria-labelledby="catalog-title"
      >
        <div className="catalog-heading">
          <h2 id="catalog-title">Herramientas PDF</h2>
          <div className="search-box">
            <Search size={18} aria-hidden="true" />
            <input
              type="search"
              aria-label="Buscar herramientas"
              placeholder="Buscar herramienta…"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
            {query && (
              <button
                type="button"
                className="icon-button"
                aria-label="Limpiar búsqueda"
                onClick={() => setQuery("")}
              >
                <X size={16} aria-hidden="true" />
              </button>
            )}
          </div>
        </div>
        <div
          className="category-row"
          role="group"
          aria-label="Filtrar por categoría"
        >
          {categories.map(({ id, label }) => (
            <button
              key={id}
              type="button"
              className="filter-button"
              aria-pressed={id === category}
              onClick={() => setCategory(id)}
            >
              {label}
            </button>
          ))}
        </div>
        {visible.length ? (
          <div className="tool-grid">
            {visible.map((tool) => {
              const Icon = tool.icon;
              return (
                <Link
                  key={tool.slug}
                  to={`/herramientas/${tool.slug}`}
                  className="tool-card"
                >
                  <span className={`tool-icon tone-${tool.tone}`}>
                    <Icon size={22} strokeWidth={1.8} aria-hidden="true" />
                  </span>
                  <h3>{tool.name}</h3>
                  <p>{tool.description}</p>
                </Link>
              );
            })}
          </div>
        ) : (
          <p className="empty-search" role="status">
            No hay herramientas que coincidan con tu búsqueda.
          </p>
        )}
      </section>
    </div>
  );
}
