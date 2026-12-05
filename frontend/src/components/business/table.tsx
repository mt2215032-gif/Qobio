import type { ReactNode } from "react";

/** `numeric` cells use the tabular number font; `end` only aligns (for dates or mixed text). */
export type Column<T> = { key: string; label: string; cell: (row: T) => ReactNode; numeric?: boolean; end?: boolean };

/** Plain, scrollable data table used by the analysis views. Numbers align to the end. */
export function DataTable<T>({ columns, rows, rowKey, caption, rowClass }: { columns: Column<T>[]; rows: T[]; rowKey: (row: T) => string; caption?: string; rowClass?: (row: T) => string }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        {caption && <caption className="sr-only">{caption}</caption>}
        <thead className="text-ink-muted">
          <tr className="border-b border-line">
            {columns.map((c) => (
              <th key={c.key} scope="col" className={`whitespace-nowrap px-2 py-2 font-medium first:ps-0 last:pe-0 ${c.numeric || c.end ? "text-end" : "text-start"}`}>
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={rowKey(row)} className={`border-b border-line last:border-0 ${rowClass?.(row) ?? "text-ink-soft"}`}>
              {columns.map((c) => (
                <td key={c.key} className={`px-2 py-2 first:ps-0 last:pe-0 ${c.numeric ? "num whitespace-nowrap text-end" : c.end ? "whitespace-nowrap text-end" : ""}`} dir={c.numeric ? undefined : "auto"}>
                  {c.cell(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
