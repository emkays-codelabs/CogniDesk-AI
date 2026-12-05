"use client";

import { Home } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

const BUTTON = {
  display: "grid",
  placeItems: "center",
  width: 40,
  height: 40,
  borderRadius: 10,
  border: "1px solid #d9d3c4",
  background: "#fff",
  color: "#14281f",
  fontSize: 13,
  fontWeight: 600,
  cursor: "pointer",
  boxShadow: "0 4px 14px rgba(20,40,31,.12)",
} as const;

/** Three plain buttons on the right edge: back to the top, down to the bottom, and home. */
export function ScrollToTop() {
  const [scrolled, setScrolled] = useState(false);
  const [atBottom, setAtBottom] = useState(false);

  useEffect(() => {
    const onScroll = () => {
      setScrolled(window.scrollY > 300);
      setAtBottom(window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 8);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <div style={{ position: "fixed", right: 16, bottom: 16, zIndex: 200, display: "flex", flexDirection: "column", gap: 8 }}>
      {scrolled && (
        <button type="button" aria-label="Scroll to top" title="Top" style={BUTTON} onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}>
          ↑
        </button>
      )}
      {!atBottom && (
        <button
          type="button"
          aria-label="Scroll to bottom"
          title="Bottom"
          style={BUTTON}
          onClick={() => window.scrollTo({ top: document.documentElement.scrollHeight, behavior: "smooth" })}
        >
          ↓
        </button>
      )}
      <Link href="/" aria-label="Home" title="Home" style={BUTTON}>
        <Home size={18} aria-hidden="true" />
      </Link>
    </div>
  );
}
