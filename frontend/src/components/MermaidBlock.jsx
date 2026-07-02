import { useEffect, useId, useState } from "react";
import mermaid from "mermaid";

mermaid.initialize({
  startOnLoad: false,
  theme: "dark",
  themeVariables: {
    primaryColor: "#1a1a2e",
    primaryTextColor: "#e0e0e0",
    primaryBorderColor: "#BAFF39",
    lineColor: "#BAFF39",
    secondaryColor: "#2a2a3e",
    tertiaryColor: "#1a1a2e",
  },
});

export default function MermaidBlock({ chart }) {
  const id = useId();
  const [svg, setSvg] = useState("");

  useEffect(() => {
    mermaid
      .render(`mermaid-${id.replace(/:/g, "")}`, chart)
      .then(({ svg }) => setSvg(svg))
      .catch((err) => {
        console.warn("Mermaid render failed:", err);
        setSvg("");
      });
  }, [chart, id]);

  if (!svg) return null;

  return (
    <div
      className="my-4 flex justify-center overflow-auto"
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}
