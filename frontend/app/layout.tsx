import type { Metadata } from "next";
import "./styles.css";

export const metadata: Metadata = {
  title: "EduEvent",
  description: "System wydarzeń edukacyjnych",
};

// Główny układ jest neutralny, aby M1 mógł dodać app/admin bez nawigacji użytkownika z M2.
export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="pl">
      <body>{children}</body>
    </html>
  );
}
