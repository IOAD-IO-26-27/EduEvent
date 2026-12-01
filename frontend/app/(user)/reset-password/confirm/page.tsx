import { Suspense } from "react";
import { AuthForm } from "@/components/AuthForm";
export default function ConfirmReset() {
  return (
    <div className="auth-wrap">
      <Suspense fallback={<p>Ładowanie…</p>}>
        <AuthForm mode="confirm-reset" />
      </Suspense>
    </div>
  );
}
