import { AuthProvider } from "@/components/AuthProvider";
import { Shell } from "@/components/Shell";

// M2 — wspólny układ stron użytkownika. Grupa nie zmienia adresów i pozostawia /admin dla M1.
export default function UserLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <AuthProvider>
      <Shell>{children}</Shell>
    </AuthProvider>
  );
}
