"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Cpu, Upload, Clock, Home, BarChart2 } from "lucide-react";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/",          label: "Home",     icon: Home },
  { href: "/upload",    label: "Upload",   icon: Upload },
  { href: "/dashboard", label: "Analysis", icon: BarChart2 },
  { href: "/pathway",   label: "Pathway",  icon: Cpu },
  { href: "/history",   label: "History",  icon: Clock },
];

export function Navbar() {
  const pathname = usePathname();

  return (
    <nav className="fixed top-4 left-1/2 -translate-x-1/2 z-50 glass-panel px-4 py-2 rounded-full flex items-center space-x-1">
      {NAV.map(({ href, label, icon: Icon }) => {
        const active = pathname === href;
        return (
          <Link
            key={href}
            href={href}
            className={cn(
              "flex items-center space-x-1.5 px-4 py-2 rounded-full font-sans text-xs font-medium transition-all duration-200",
              active
                ? "bg-accent/20 text-accent"
                : "text-text-muted hover:text-white hover:bg-white/5"
            )}
          >
            <Icon className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">{label}</span>
          </Link>
        );
      })}
    </nav>
  );
}
