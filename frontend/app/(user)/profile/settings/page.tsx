import {
  EmailSettingsToggle,
  IntegrationSettings,
  WebPushSettings,
} from "@/components/IntegrationSettings";
// M2 §6 — ustawienia e-mail, Web Push i zewnętrznych kalendarzy.
export default function Settings() {
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">twoje konto</span>
        <h1>Ustawienia</h1>
      </div>
      <EmailSettingsToggle />
      <WebPushSettings />
      <IntegrationSettings />
    </>
  );
}
