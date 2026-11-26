import { Link } from "react-router-dom";

export function NotFoundPage() {
  return (
    <section className="not-found">
      <h1>Herramienta no encontrada</h1>
      <Link className="primary-button" to="/">
        Ver herramientas
      </Link>
    </section>
  );
}
