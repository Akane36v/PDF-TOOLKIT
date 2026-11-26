const numberFormat = new Intl.NumberFormat("es-MX", {
  maximumFractionDigits: 1,
});

export function formatBytes(bytes: number) {
  if (bytes < 1_000) return `${bytes} B`;
  if (bytes < 1_000_000) return `${numberFormat.format(bytes / 1_000)} KB`;
  return `${numberFormat.format(bytes / 1_000_000)} MB`;
}
