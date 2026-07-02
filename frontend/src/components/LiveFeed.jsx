import { useEffect, useRef } from "react";

export default function LiveFeed({ events = [] }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [events.length]);

  if (events.length === 0) return null;

  return (
    <div className="glass p-4 max-h-64 overflow-y-auto">
      <h3 className="text-sm font-semibold mb-2 text-dim">Live Feed</h3>
      {events.map((ev, i) => {
        const highlight = ev.event === "agent_status" && ev.status === "working";
        return (
          <div key={i} className={`feed-entry ${highlight ? "highlight" : ""}`}>
            <span className="text-dim mr-2">[{ev.event}]</span>
            {ev.agent && <span className="text-accent mr-1">{ev.agent}</span>}
            {ev.detail && <span>{ev.detail}</span>}
            {ev.verdict && <span>{ev.verdict} {ev.issues !== undefined && `(${ev.issues} issues)`}</span>}
          </div>
        );
      })}
      <div ref={bottomRef} />
    </div>
  );
}
