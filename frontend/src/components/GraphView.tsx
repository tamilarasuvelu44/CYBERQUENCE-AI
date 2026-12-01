import { GraphData } from "../types";

const COLORS: Record<string, string> = {
  event: "#22d3ee", phone: "#a78bfa", upi: "#f472b6", email: "#fbbf24", domain: "#fb7185", org: "#34d399", person: "#94a3b8",
};
const VERDICT: Record<string, string> = { high_risk: "#ef4444", suspicious: "#f59e0b", low_risk: "#10b981", unable_to_determine: "#94a3b8" };

/** Two-column layout: events on the left, identifiers and claims on the right. Pure SVG, no library. */
export default function GraphView({ data }: { data: GraphData }) {
  const events = data.nodes.filter((n) => n.type === "event");
  const others = data.nodes.filter((n) => n.type !== "event");
  if (data.nodes.length === 0) return <p className="text-sm text-slate-500">Nothing to draw yet.</p>;
  const H = Math.max(events.length, others.length) * 34 + 30;
  const pos: Record<string, { x: number; y: number }> = {};
  events.forEach((n, i) => (pos[n.id] = { x: 150, y: 24 + i * 34 }));
  others.forEach((n, i) => (pos[n.id] = { x: 520, y: 24 + i * 34 }));
  return (
    <div className="overflow-x-auto">
      <svg viewBox={`0 0 700 ${H}`} className="min-w-[640px]" role="img" aria-label="Relationship graph">
        {data.edges.map((e, i) => {
          const a = pos[e.source], b = pos[e.target];
          if (!a || !b) return null;
          const claim = e.relation === "claims_contact";
          const bad = e.status === "conflicts_with_user_trusted_record";
          return (
            <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} strokeWidth={claim ? 2 : 1} strokeDasharray={claim ? "4 3" : undefined}
              stroke={bad ? "#ef4444" : claim ? "#34d399" : "#475569"}><title>{e.status ?? e.relation}{e.basis ? `: ${e.basis}` : ""}</title></line>
          );
        })}
        {events.map((n) => (
          <g key={n.id}><circle cx={pos[n.id].x + 10} cy={pos[n.id].y} r={7} fill={VERDICT[n.verdict ?? ""] ?? COLORS.event} />
            <text x={pos[n.id].x - 6} y={pos[n.id].y + 4} textAnchor="end" fontSize="11" fill="#cbd5e1">{n.label.slice(0, 28)}</text><title>{n.label} ({n.verdict})</title></g>
        ))}
        {others.map((n) => (
          <g key={n.id}><rect x={pos[n.id].x - 7} y={pos[n.id].y - 7} width={14} height={14} rx={3} fill={COLORS[n.type] ?? "#94a3b8"} />
            <text x={pos[n.id].x + 14} y={pos[n.id].y + 4} fontSize="11" fill="#cbd5e1">{n.type}: {n.label.slice(0, 30)}</text></g>
        ))}
      </svg>
      <p className="mt-2 text-xs text-slate-500">Dots = your scans (colour = result). Squares = identifiers and claims. Solid grey line = "mentions". Dashed green/red line = organisation ↔ contact check (hover for the basis).</p>
    </div>
  );
}
