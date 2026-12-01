import { Suspense } from "react";
import { AuthForm } from "@/components/AuthForm";
export default function Login() {
  return (
    <div className="auth-wrap">
      <Suspense fallback={<p>Ładowanie…</p>}>
        <AuthForm mode="login" />
      </Suspense>
    </div>
  );
}
