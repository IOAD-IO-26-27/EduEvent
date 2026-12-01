import { Suspense } from "react";
import { AuthForm } from "@/components/AuthForm";
export default function Register() {
  return (
    <div className="auth-wrap">
      <Suspense fallback={<p>Ładowanie…</p>}>
        <AuthForm mode="register" />
      </Suspense>
    </div>
  );
}
