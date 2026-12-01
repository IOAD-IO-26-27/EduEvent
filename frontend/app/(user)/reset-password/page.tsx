import { Suspense } from "react";
import { AuthForm } from "@/components/AuthForm";
export default function Reset() {
  return (
    <div className="auth-wrap">
      <Suspense fallback={<p>Ładowanie…</p>}>
        <AuthForm mode="request-reset" />
      </Suspense>
    </div>
  );
}
