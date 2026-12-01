"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/components/AuthProvider";
// M2 — wspólna nawigacja dopasowuje się do stanu logowania i roli użytkownika.
export function Shell({ children }: { children: React.ReactNode }) {
  const { user, logout, ready } = useAuth();
  const path = usePathname();
  const links = [
    ["Katalog", "/"],
    ["Szukaj", "/search"],
    ["Kalendarz", "/calendar"],
  ];
  return (
    <>
      <header className="topbar">
        <Link className="brand" href="/">
          Edu<span>Event</span>
        </Link>
        <nav>
          {links.map(([label, href]) => (
            <Link
              className={path === href ? "active" : ""}
              href={href}
              key={href}
            >
              {label}
            </Link>
          ))}
        </nav>
        <div className="account">
          {ready && user ? (
            <>
              <Link href="/profile">
                {[user.name, user.surname].filter(Boolean).join(" ") ||
                  user.username}
              </Link>
              <Link href="/profile/events">Moje wydarzenia</Link>
              {(user.role === "organizer" || user.role === "administrator") && (
                <Link className="button small" href="/event/new">
                  + Utwórz wydarzenie
                </Link>
              )}
              <button className="text-button" onClick={() => void logout()}>
                Wyloguj
              </button>
            </>
          ) : (
            <>
              <Link href="/login">Zaloguj</Link>
              <Link className="button small" href="/register">
                Utwórz konto
              </Link>
            </>
          )}
        </div>
      </header>
      <main className="container">{children}</main>
      <footer>
        EduEvent <span>•</span> Wydarzenia, które łączą ludzi
      </footer>
    </>
  );
}
